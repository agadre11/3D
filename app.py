from flask import Flask, render_template, request, Response, send_file
import requests
import tempfile
import os
import io
from mesh import geotiff_to_stl

app = Flask(__name__)

# Replace this with your actual OpenTopography API key
OPENTOPOGRAPHY_API_KEY = "bbd3be56a4b85e429acf4a028a6549eb"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate_stl')
def generate_stl():
    if OPENTOPOGRAPHY_API_KEY == "YOUR_API_KEY_HERE" or not OPENTOPOGRAPHY_API_KEY:
        return "Please set your OpenTopography API Key in app.py", 400

    south = request.args.get('south')
    north = request.args.get('north')
    west = request.args.get('west')
    east = request.args.get('east')

    if not all([south, north, west, east]):
        return "Missing bounding box parameters", 400

    url = "https://portal.opentopography.org/API/globaldem"
    params = {
        'demtype': 'SRTMGL1',
        'south': south,
        'north': north,
        'west': west,
        'east': east,
        'outputFormat': 'GTiff',
        'API_Key': OPENTOPOGRAPHY_API_KEY
    }

    try:
        # Fetch the DEM from OpenTopography
        r = requests.get(url, params=params, stream=True)
        r.raise_for_status()

        # Create a temporary directory to process files
        temp_dir = tempfile.mkdtemp()
        tif_path = os.path.join(temp_dir, "temp_dem.tif")
        stl_path = os.path.join(temp_dir, "terrain.stl")

        # Save the .tif file
        with open(tif_path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

        # Convert to STL
        geotiff_to_stl(tif_path, stl_path, downsample_factor=None, max_points=500000, max_size=200.0, max_height=100.0)

        # Read the generated STL into memory
        with open(stl_path, 'rb') as f:
            stl_data = f.read()

        # Cleanup temp files
        os.remove(tif_path)
        os.remove(stl_path)
        os.rmdir(temp_dir)

        # Send the file to the user
        model_name = request.args.get('name', 'terrain')
        # Sanitize model_name to prevent directory traversal or weird characters
        safe_name = "".join(c for c in model_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        if not safe_name:
            safe_name = "terrain"
            
        return send_file(io.BytesIO(stl_data), as_attachment=True, download_name=f"{safe_name}.stl", mimetype='model/stl')

    except requests.exceptions.RequestException as e:
        return f"Error fetching DEM: {str(e)}", 500
    except Exception as e:
        return f"Error processing mesh: {str(e)}", 500

if __name__ == '__main__':
    app.run(debug=True)
