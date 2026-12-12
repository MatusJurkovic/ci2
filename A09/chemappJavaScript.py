import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request as URLRequest, urlopen
from uuid import uuid4

from flask import Flask, jsonify, render_template_string, request, url_for

app = Flask(__name__)


def find_chembl_matches(smiles):
    query = urlencode(
        {
            'molecule_structures__canonical_smiles__connectivity': smiles,
            'limit': 10,
        }
    )
    api_request = URLRequest(
        f'https://www.ebi.ac.uk/chembl/api/data/molecule.json?{query}',
        headers={'Accept': 'application/json'},
    )
    with urlopen(api_request, timeout=15) as response:
        payload = json.load(response)

    if not isinstance(payload, dict) or not isinstance(payload.get('molecules'), list):
        raise ValueError('Unexpected response from ChEMBL')
    return payload['molecules']


def extract_first_compound(molecules):
    if not molecules:
        return None

    molecule = molecules[0]
    if not isinstance(molecule, dict):
        raise ValueError('Unexpected compound data from ChEMBL')

    properties = molecule.get('molecule_properties') or {}
    structures = molecule.get('molecule_structures') or {}
    if not isinstance(properties, dict) or not isinstance(structures, dict):
        raise ValueError('Unexpected compound data from ChEMBL')

    chembl_id = molecule.get('molecule_chembl_id')
    if not chembl_id:
        raise ValueError('ChEMBL compound is missing its ID')

    return {
        'chembl_id': chembl_id,
        'url': f'https://www.ebi.ac.uk/chembl/compound_report_card/{chembl_id}/',
        'name': molecule.get('pref_name') or 'Name not available',
        'molecule_type': molecule.get('molecule_type'),
        'formula': properties.get('full_molformula'),
        'molecular_weight': properties.get('full_mwt'),
        'alogp': properties.get('alogp'),
        'canonical_smiles': structures.get('canonical_smiles'),
        'standard_inchi': structures.get('standard_inchi'),
        'max_phase': molecule.get('max_phase'),
    }


def create_molecule_image(smiles):
    static_folder = Path(app.static_folder)
    molecule_folder = static_folder / 'molecules'
    molecule_folder.mkdir(parents=True, exist_ok=True)
    image_name = f'{uuid4().hex}.png'
    image_path = molecule_folder / image_name

    try:
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            smiles_path = temporary_path / 'molecule.smi'
            pov_path = temporary_path / 'molecule.pov'
            smiles_path.write_text(f'{smiles}\n', encoding='utf-8')

            subprocess.run(
                [
                    'obabel',
                    '-ismi',
                    str(smiles_path),
                    '-opov',
                    '-O',
                    str(pov_path),
                    '--gen3d',
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if not pov_path.is_file() or pov_path.stat().st_size == 0:
                raise RuntimeError('Open Babel did not create a POV-Ray scene')

            povray_env = None
            user_config = Path.home() / '.povray' / '3.7' / 'povray.conf'
            system_config = Path('/etc/povray/3.7/povray.conf')
            if not user_config.is_file() and system_config.is_file():
                povray_home = temporary_path / 'povray-home'
                povray_config = povray_home / '.povray' / '3.7' / 'povray.conf'
                povray_config.parent.mkdir(parents=True)
                try:
                    shutil.copyfile(system_config, povray_config)
                except OSError as exc:
                    raise RuntimeError(f'Could not prepare POV-Ray configuration: {exc}') from exc
                povray_env = os.environ.copy()
                povray_env['HOME'] = str(povray_home)
                app.logger.info('Using system POV-Ray configuration at %s', system_config)

            povray_command = [
                'povray',
                f'+I{pov_path}',
                f'+O{image_path}',
                '+W800',
                '+H600',
                '+FN',
                '-D',
            ]
            include_directories = [Path('/usr/share/povray/include')]
            openbabel_include_root = Path('/usr/share/openbabel')
            if openbabel_include_root.is_dir():
                include_directories.extend(
                    include_file.parent
                    for include_file in openbabel_include_root.glob('*/babel_povray3.inc')
                )
            for include_directory in include_directories:
                if (include_directory / 'babel_povray3.inc').is_file():
                    povray_command.append(f'+L{include_directory}')

            subprocess.run(
                povray_command,
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
                env=povray_env,
            )
    except subprocess.CalledProcessError as exc:
        command = Path(exc.cmd[0]).name if isinstance(exc.cmd, (list, tuple)) else 'render utility'
        diagnostic = '\n'.join(
            f'{name}: {stream.strip()[-1000:]}'
            for name, stream in (('stderr', exc.stderr), ('stdout', exc.stdout))
            if stream and stream.strip()
        )
        message = f'{command} exited with status {exc.returncode}'
        if diagnostic:
            message = f'{message}: {diagnostic}'
        app.logger.error('Molecule image utility failed: %s', message)
        image_path.unlink(missing_ok=True)
        raise RuntimeError(message) from None
    except subprocess.TimeoutExpired:
        app.logger.exception('Molecule image generation timed out')
        image_path.unlink(missing_ok=True)
        raise RuntimeError('Molecule image generation timed out') from None
    except FileNotFoundError as exc:
        app.logger.exception('Required molecule image utility is not installed')
        image_path.unlink(missing_ok=True)
        raise RuntimeError(f'Required utility is unavailable: {exc.filename}') from None
    except OSError:
        image_path.unlink(missing_ok=True)
        raise

    if not image_path.is_file() or image_path.stat().st_size == 0:
        image_path.unlink(missing_ok=True)
        raise RuntimeError('POV-Ray did not create the molecule image')

    return url_for('static', filename=f'molecules/{image_name}')


def api_error(message, status):
    return jsonify({'ok': False, 'error': message}), status


@app.route('/', methods=['GET'])
def home():
    return render_template_string(
        """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SMILES input</title>
  <style>
    body { max-width: 760px; margin: 2rem auto; padding: 0 1rem; font-family: Arial, sans-serif; line-height: 1.5; }
    textarea { display: block; box-sizing: border-box; width: 100%; margin: 0.5rem 0 1rem; }
    .compound-card { margin-top: 1.5rem; padding: 1rem; border: 1px solid #ccc; border-radius: 0.5rem; }
    .error { color: #a00000; }
    .molecule-image { display: block; max-width: 100%; height: auto; margin-top: 1rem; }
    code { overflow-wrap: anywhere; }
  </style>
</head>
<body>
  <main>
    <h1>Enter a chemical structure</h1>
    <form id="search-form">
      <label for="smiles">SMILES</label>
      <textarea id="smiles" name="smiles" rows="3" required></textarea>
      <button id="submit-button" type="submit">Submit</button>
    </form>
    <div id="results" aria-live="polite"></div>
  </main>
  <script>
    const form = document.getElementById('search-form');
    const results = document.getElementById('results');
    const submitButton = document.getElementById('submit-button');

    function addDetail(card, label, value, suffix = '') {
      if (value === null || value === undefined || value === '') return;
      const paragraph = document.createElement('p');
      const title = document.createElement('strong');
      title.textContent = label + ': ';
      paragraph.append(title, document.createTextNode(String(value) + suffix));
      card.append(paragraph);
    }

    function displayResponse(data) {
      results.replaceChildren();
      if (!data.compound) {
        const message = document.createElement('p');
        message.textContent = 'No matching ChEMBL compounds were found.';
        results.append(message);
      } else {
        const compound = data.compound;
        const card = document.createElement('section');
        card.className = 'compound-card';
        const heading = document.createElement('h2');
        heading.textContent = compound.name;
        card.append(heading);

        const idParagraph = document.createElement('p');
        const idLabel = document.createElement('strong');
        idLabel.textContent = 'ChEMBL ID: ';
        const link = document.createElement('a');
        link.href = compound.url;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.textContent = compound.chembl_id;
        idParagraph.append(idLabel, link);
        card.append(idParagraph);

        addDetail(card, 'Type', compound.molecule_type);
        addDetail(card, 'Molecular formula', compound.formula);
        addDetail(card, 'Molecular weight', compound.molecular_weight, ' g/mol');
        addDetail(card, 'ALogP', compound.alogp);
        addDetail(card, 'Maximum clinical phase', compound.max_phase);
        addDetail(card, 'Canonical SMILES', compound.canonical_smiles);
        addDetail(card, 'InChI', compound.standard_inchi);

        const note = document.createElement('p');
        const small = document.createElement('small');
        small.textContent = 'First connectivity match returned by ChEMBL.';
        note.append(small);
        card.append(note);
        results.append(card);
      }

      if (data.image_url) {
        const image = document.createElement('img');
        image.className = 'molecule-image';
        image.src = data.image_url;
        image.alt = '3D rendering of ' + (data.compound ? data.compound.name : 'the submitted molecule');
        results.append(image);
      }
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const smiles = document.getElementById('smiles').value.trim();
      results.replaceChildren();
      submitButton.disabled = true;
      const loading = document.createElement('p');
      loading.textContent = 'Searching ChEMBL and generating the 3D image…';
      results.append(loading);

      try {
        const response = await fetch('/api/search', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ smiles })
        });
        const data = await response.json();
        if (!response.ok || !data.ok) {
          throw new Error(data.error || 'The request could not be completed.');
        }
        displayResponse(data);
      } catch (error) {
        results.replaceChildren();
        const message = document.createElement('p');
        message.className = 'error';
        message.setAttribute('role', 'alert');
        message.textContent = error.message || 'The request could not be completed.';
        results.append(message);
      } finally {
        submitButton.disabled = false;
      }
    });
  </script>
</body>
</html>"""
    )


@app.route('/api/search', methods=['POST'])
def search_api():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return api_error('Send a JSON object containing a SMILES string.', 400)

    smiles = payload.get('smiles')
    if not isinstance(smiles, str):
        return api_error('Please enter a SMILES string.', 400)
    smiles = smiles.strip()
    if not smiles:
        return api_error('Please enter a SMILES string.', 400)
    if len(smiles) > 2000 or '\n' in smiles or '\r' in smiles or '\x00' in smiles:
        return api_error('The SMILES string is too long or contains invalid characters.', 400)

    try:
        molecules = find_chembl_matches(smiles)
        compound = extract_first_compound(molecules)
        image_url = create_molecule_image(smiles)
    except HTTPError as exc:
        app.logger.exception('ChEMBL returned HTTP %s', exc.code)
        return api_error(f'ChEMBL returned an HTTP {exc.code} error. Please try again later.', 502)
    except (URLError, TimeoutError):
        app.logger.exception('Could not connect to ChEMBL')
        return api_error('Could not connect to ChEMBL. Please try again later.', 504)
    except ValueError:
        app.logger.exception('ChEMBL returned an invalid response')
        return api_error('ChEMBL returned an unexpected response. Please try again later.', 502)
    except RuntimeError as exc:
        return api_error(str(exc), 503)
    except OSError:
        app.logger.exception('Could not save the molecule image')
        return api_error('Could not save the molecule image.', 500)

    return jsonify({'ok': True, 'compound': compound, 'image_url': image_url})


if __name__ == '__main__':
    app.run(debug=True)