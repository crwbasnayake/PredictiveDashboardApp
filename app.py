# from app import create_app
#
# app = create_app()
#
# if __name__ == '__main__':
#     app.run(debug=True)


import base64
import csv
import os
import time

import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
import pandas as pnd
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
import geopandas as gpd
import plotly.express as px

from LocationResolver import resolve_location

# Constants for file path and event sources
DATA_FILE = 'data/fb_events_data.csv'
event_urls = [
    'https://www.facebook.com/events/2091913967870825',
    'https://www.facebook.com/events/1255235928928182',
    'https://www.facebook.com/events/806212931344120',
    'https://www.facebook.com/events/2250185822023160',
    'https://www.facebook.com/events/821865156814570',
    'https://www.facebook.com/events/1026337592303293',
    'https://www.facebook.com/events/3788001578188515',
    'https://www.facebook.com/events/545291174725013',
    'https://www.facebook.com/events/1066251298425828',
    'https://www.facebook.com/events/423955499990366'
]
events_data = []
districts = []

# Scraping function to extract event details
def scrape_event_details(driver):
    try:
        # Check for and close popup
        close_button = driver.find_element(By.CSS_SELECTOR, 'div[role="dialog"] > div[aria-label="Close"]')
        close_button.click()
        time.sleep(1)
    except Exception:
        pass

    # Extract event information
    title = driver.find_element(By.CSS_SELECTOR, 'div[role="button"] > div > div:nth-child(2) > h1 > span[dir="auto"] > span > span').text
    date_time = driver.find_element(By.CSS_SELECTOR, 'div[role="button"] > div > div:first-child > span[dir="auto"]').text
    address = driver.find_element(By.CSS_SELECTOR, 'div[role="list"] > div[role="listitem"] div:nth-child(2) > span[dir="auto"]').text
    description = driver.find_element(By.CSS_SELECTOR, 'div > div:first-child > div:first-child > div > div > div > div:last-child > div > span:first-child[dir="auto"]').text

    return {
        "title": title,
        "date_time": date_time,
        "address": address,
        "description": description
    }

# Extract events from each URL
def fetch_events():
    driver = webdriver.Chrome()

    for url in event_urls:
        driver.get(url)
        event_data = scrape_event_details(driver)

        # Additional data processing (e.g., location resolution)
        district_name, lat, lon = resolve_location(event_data['address'])
        event_data['district'] = district_name
        event_data['latitude'] = lat
        event_data['longitude'] = lon

        # Optionally encode images or other media
        icon_elements = driver.find_elements(By.CSS_SELECTOR, 'img[src]')
        if icon_elements:
            image_url = icon_elements[0].get_attribute("src")
            event_data['icon'] = base64.b64encode(requests.get(image_url).content).decode('utf-8')

        events_data.append(event_data)
        time.sleep(2)  # Wait between requests

    driver.quit()

# Write event data to CSV
def save_to_csv():
    if not os.path.isfile(DATA_FILE):
        with open(DATA_FILE, mode='w', newline='', encoding='utf-8-sig') as file:
            writer = csv.DictWriter(file, fieldnames=list(events_data[0].keys()))
            writer.writeheader()
            writer.writerows(events_data)
    else:
        print("Data file already exists. Appending new data.")

# Read data and update districts list
def read_event_data():
    if os.path.isfile(DATA_FILE):
        data = pnd.read_csv(DATA_FILE)
        unique_districts = data['district'].unique()
        districts.extend(['ALL'] + list(unique_districts) + ['Other'])
        return data
    else:
        fetch_events()
        save_to_csv()
        return pnd.DataFrame(events_data)

# Get available districts
def get_available_districts():
    if not districts:
        read_event_data()
    return districts

# Main function to initiate scraping and display results
def main():
    data = read_event_data()
    print(data.head())