# Usage:
>1. git clone https://github.com/MatusJurkovic/ci2.git  
>2. wsl  
>3. cd ci2/A08  
>4. python3 -m venv .venv  
>5. source .venv/bin/activate  
>6. pip install -r requirements.txt
>7. python chemapp.py
>8. (in browser) insert SMILES
>9. (in browser) press 'Submit'

# Description:
>After a successful installation of requirements and running the script in command line, the first thing this script does is start a Flask app and show the form for submitting a SMILES search. When the user submits recognisable SMILES the script reads them, encodes them into an URL and requests 10 matches from CheMBL. After this the script extracts the first result and reads information about the molecule (if available). Finally, the script displays the search results in a card while keeping the search bar open for another inquiry. 

# Example:
PHTHALIC ACID

ChEMBL ID: CHEMBL1045

Type: Small molecule

Molecular formula: C8H6O4

Molecular weight: 166.13 g/mol

ALogP: 1.08

Canonical SMILES: O=C(O)c1ccccc1C(=O)O

InChI: InChI=1S/C8H6O4/c9-7(10)5-3-1-2-4-6(5)8(11)12/h1-4H,(H,9,10)(H,11,12)

First connectivity match returned by ChEMBL.