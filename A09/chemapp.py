import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request as URLRequest, urlopen

from flask import Flask, abort, render_template_string, request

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


@app.route ('/', methods=['GET', 'POST'])
@app.route ('/search', methods=['GET', 'POST'])
def search():
    submitted = request.method == 'POST'
    smiles = request.form.get('smiles', '').strip() if submitted else ''
    error = 'Please enter a SMILES string.' if submitted and not smiles else ''
    compound = None

    if submitted and smiles:
        try:
            molecules = find_chembl_matches(smiles)
            compound = extract_first_compound(molecules)
        except HTTPError as exc:
            app.logger.exception('ChEMBL returned HTTP %s', exc.code)
            error = f'ChEMBL returned an HTTP {exc.code} error. Please try again later.'
        except (URLError, TimeoutError):
            app.logger.exception('Could not connect to ChEMBL')
            error = 'Could not connect to ChEMBL. Please try again later.'
        except ValueError:
            app.logger.exception('ChEMBL returned an invalid response')
            error = 'ChEMBL returned an unexpected response. Please try again later.'

    return render_template_string(
        """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>SMILES input</title>
<style>
  body { max-width: 760px; margin: 2rem auto; padding: 0 1rem; font-family: Arial, sans-serif; line-height: 1.5; }
  textarea { display: block; box-sizing: border-box; width: 100%; margin: 0.5rem 0 1rem; }
  .compound-card { margin-top: 1.5rem; padding: 1rem; border: 1px solid #ccc; border-radius: 0.5rem; }
  .error { color: #a00000; }
</style>
</head>
<body>
  <h1>Enter a chemical structure</h1>
  <form method="post">
    <label for="smiles">SMILES</label>
    <textarea id="smiles" name="smiles" rows="3" required>{{ smiles }}</textarea>
    <button type="submit">Submit</button>
  </form>
  {% if error %}<p class="error" role="alert">{{ error }}</p>{% endif %}
  {% if submitted and smiles and not error %}
    {% if compound %}
      <section class="compound-card" aria-labelledby="compound-name">
        <h2 id="compound-name">{{ compound.name }}</h2>
        <p><strong>ChEMBL ID:</strong> <a href="{{ compound.url }}" target="_blank" rel="noopener noreferrer">{{ compound.chembl_id }}</a></p>
        {% if compound.molecule_type %}<p><strong>Type:</strong> {{ compound.molecule_type }}</p>{% endif %}
        {% if compound.formula %}<p><strong>Molecular formula:</strong> {{ compound.formula }}</p>{% endif %}
        {% if compound.molecular_weight %}<p><strong>Molecular weight:</strong> {{ compound.molecular_weight }} g/mol</p>{% endif %}
        {% if compound.alogp is not none %}<p><strong>ALogP:</strong> {{ compound.alogp }}</p>{% endif %}
        {% if compound.max_phase is not none %}<p><strong>Maximum clinical phase:</strong> {{ compound.max_phase }}</p>{% endif %}
        {% if compound.canonical_smiles %}<p><strong>Canonical SMILES:</strong> <code>{{ compound.canonical_smiles }}</code></p>{% endif %}
        {% if compound.standard_inchi %}<p><strong>InChI:</strong> <code>{{ compound.standard_inchi }}</code></p>{% endif %}
        <p><small>First connectivity match returned by ChEMBL.</small></p>
      </section>
    {% else %}
      <p>No matching ChEMBL compounds were found.</p>
    {% endif %}
  {% endif %}
</body>
</html>""",
        compound=compound,
        error=error,
        smiles=smiles,
        submitted=submitted,
    )
    
@app.route ('/molecule/<int:id>')
def molecule(id):
    if id < 0:
        abort(400, description="Invalid molecule ID")
    return f"Molecule ID: {id}"

if __name__ == '__main__':
    app.run(debug=True)