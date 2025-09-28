from flask import Blueprint, render_template
import json
import os
from flask import Blueprint, jsonify
from .events import scrape_facebook_events  # Import the scraping function
from .events import load_scrape_facebook_events  # Import the scraping function
from flask import jsonify
import pandas as pd

main = Blueprint('main', __name__)

@main.route('/')
def index():
    # Load DS-level GeoJSON file
    geojson_file_path = os.path.join('data', 'ds_level_geojson.json')
    with open(geojson_file_path) as f:
        ds_geojson = json.load(f)

    # Prepare event data and geojson data as JSON to pass to the template
    # event_data = df.to_dict(orient='list')  # Convert event data to a dictionary
    event_data = []
    geojson_data = ds_geojson  # Pass the GeoJSON data as-is

    return render_template('index.html',
                           geojson_data=json.dumps(geojson_data),
                           event_data=json.dumps(event_data))


@main.route('/fetch-events', methods=['POST'])
def fetch_events():
    # Trigger the scraping function to get events
    # event_data = scrape_facebook_events()
    event_data = load_scrape_facebook_events()

    # Convert DataFrame to a list of dictionaries (which is JSON serializable)
    event_data_serializable = event_data.to_dict(orient='records')

    result = jsonify(event_data_serializable)

    # Return the JSON response
    return result
