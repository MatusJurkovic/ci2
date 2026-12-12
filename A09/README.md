# Useage
1. git clone https://github.com/MatusJurkovic/ci2.git   
2. wsl  
3. cd ci2/A09  
4. python3 -m venv .venv  
5. source .venv/bin/activate  
6. pip install -r requirements.txt  
7. sudo apt update  
8. sudo apt install openbabel povray  
9. obabel -V  
10. povray --version  
11. python3 chemappJavaScript.py  
12. Open <http://127.0.0.1:5000/> in a browser. Enter a valid SMILES string and press "Submit"

# Description
>chemappJavaScript.py is a Flask web application that accepts a SMILES molecular structure, finds the first matching compound in ChEMBL, and displays the compound's available properties together with a generated 3D rendering. The page submits the entered SMILES string as JSON to POST /api/search. The server URL-encodes the value and requests molecule data from the ChEMBL API. The first returned compound is extracted and its available properties are formatted for the browser. Open Babel converts the SMILES structure to a POV-Ray scene. POV-Ray renders the scene to an 800 x 600 PNG under static/molecules/. The browser displays the compound card and rendering and remains ready for another search. The PNG file is served through Flask's static-file route. A new unique file is created for each successful search. The compound can be null when ChEMBL returns no matches. Invalid JSON, invalid SMILES input, ChEMBL connection failures, missing rendering tools, and rendering failures are returned as JSON error responses.