import os
import re
import ssl
import time
from datetime import datetime

import certifi
import pandas as pd
import requests
from geopy.exc import GeocoderTimedOut
from geopy.geocoders import Nominatim
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# OpenWeatherMap API Key
WEATHER_API_KEY = 'df6ee0c8a40f1c70a7691223ca2723c4'

# Create a custom SSL context that ignores SSL verification (not recommended for production)
ssl_context = ssl.create_default_context(cafile=certifi.where())
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

# Initialize Nominatim with the custom SSL context
geolocator = Nominatim(user_agent="event_scraper", ssl_context=ssl_context)

# Function to get latitude and longitude from a location name
def get_lat_lon(location):
    try:
        geocode_result = geolocator.geocode(location)
        if geocode_result:
            return geocode_result.latitude, geocode_result.longitude
        else:
            print("Error geocode_result")
            return None, None
    except GeocoderTimedOut:
        print("Error GeocoderTimedOut")
        return None, None

# Function to close the login popup
def close_popup_by_click(driver):
    try:
        close_button = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//body/div[1]/div/div[1]/div/div[5]/div/div/div[1]/div/div[2]/div/div/div/div[1]/div'))
        )
        close_button.click()
        print("Popup closed by clicking the close button")
    except Exception as e:
        print("Failed to close the popup:", e)

# Function to visit each event and extract data
def visit_each_event_and_get_data(driver):
    event_data = []

    try:
        event_links = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, 'a[href*="/events/"]'))
        )

        for event_link in event_links:
            event_url = event_link.get_attribute("href")
            driver.execute_script("window.open(arguments[0]);", event_url)
            driver.switch_to.window(driver.window_handles[-1])

            try:
                event_title = driver.find_element(By.XPATH, '//body/div[1]/div/div[1]/div/div[3]/div/div/div[1]/div[1]/div[2]/div/div/div[1]/div[1]/div[2]/div/div[2]/div/div[1]/div/div/div/div[2]/h1/span/span/span').text
                event_date = driver.find_element(By.XPATH, '//body/div[1]/div/div[1]/div/div[3]/div/div/div[1]/div[1]/div[2]/div/div/div[1]/div[1]/div[2]/div/div[2]/div/div[1]/div/div/div/div[1]/span').text
                event_location = driver.find_element(By.XPATH, '//body/div[1]/div/div[1]/div/div[3]/div/div/div[1]/div[1]/div[2]/div/div/div[1]/div[1]/div[2]/div/div[2]/div/div[1]/div/div/div/div[3]/span/span').text

                data = {
                    'title': event_title,
                    'date': event_date,
                    'location': f"{event_location}, Sri Lanka",
                    'url': event_url
                }
                event_data.append(data)
                print(data)
            except Exception as e:
                print("Error extracting data:", e)

            driver.close()
            driver.switch_to.window(driver.window_handles[0])
            time.sleep(2)

    except Exception as e:
        print("Failed to process event links:", e)

    return event_data

# Web scraping function to fetch Facebook events
def scrape_facebook_events():
    chrome_service = Service(executable_path=os.path.abspath('/Users/charithabasnayake/Desktop/DS/CIS7030 - Geospatial Analysis/Q4/PredictiveDashboardApp/resources/chromedriver'))
    driver = webdriver.Chrome(service=chrome_service)
    events_url = 'https://www.facebook.com/events/search/?q=colombo'
    driver.get(events_url)
    time.sleep(3)
    close_popup_by_click(driver)
    time.sleep(3)
    event_data = visit_each_event_and_get_data(driver)
    driver.quit()

    df = pd.DataFrame(event_data)
    df['latitude'], df['longitude'] = zip(*df['location'].apply(get_lat_lon))
    df['weather'] = df.apply(lambda row: get_weather(row['latitude'], row['longitude'], parse_event_date(row['date'])), axis=1)
    df.to_csv('events_data.csv', index=False)

    return df

# Function to load saved events data from CSV
def load_scrape_facebook_events():
    file_path = 'static/data/fb_events_data.csv'
    df = pd.read_csv(file_path)
    return df

# Weather fetching function
def get_weather(lat, lon, event_date):
    url = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric"
    try:
        response = requests.get(url)
        weather_data = response.json()
        event_date_str = event_date.strftime('%Y-%m-%d')

        for forecast in weather_data['list']:
            if event_date_str in forecast['dt_txt']:
                return {
                    'temperature': forecast['main']['temp'],
                    'description': forecast['weather'][0]['description'],
                    'icon': forecast['weather'][0]['icon']
                }
        return None
    except Exception as e:
        print(f"Error fetching weather data: {e}")
        return None

# Date parsing function
def parse_event_date(date_str):
    full_date_pattern = r'(\w+ \d{1,2} \w+ \d{4}) at (\d{2}:\d{2})'
    date_range_pattern = r'(\d{1,2} \w+) at (\d{2}:\d{2}) – (\d{1,2} \w+) at (\d{2}:\d{2})'
    full_date_time_range_pattern = r'(\w+ \d{1,2} \w+ \d{4}) from (\d{2}:\d{2})-(\d{2}:\d{2})'
    partial_date_pattern = r'(\d{1,2} \w+) at (\d{2}:\d{2})'
    date_range_timezone_pattern = r'(\d{1,2} \w+) at (\d{2}:\d{2}) – (\d{1,2} \w+) at (\d{2}:\d{2}) (\w+)'

    if re.search(full_date_pattern, date_str):
        match = re.search(full_date_pattern, date_str)
        return datetime.strptime(match.group(1), '%A %d %B %Y').date()

    elif re.search(date_range_pattern, date_str):
        match = re.search(date_range_pattern, date_str)
        return datetime.strptime(match.group(1), '%d %b').date()

    elif re.search(full_date_time_range_pattern, date_str):
        match = re.search(full_date_time_range_pattern, date_str)
        return datetime.strptime(match.group(1), '%A %d %B %Y').date()

    elif re.search(partial_date_pattern, date_str):
        match = re.search(partial_date_pattern, date_str)
        return datetime.strptime(match.group(1), '%d %b').date()

    elif re.search(date_range_timezone_pattern, date_str):
        match = re.search(date_range_timezone_pattern, date_str)
        return datetime.strptime(match.group(1), '%d %b').date()

    return None
