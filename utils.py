# utils.py
import time
import requests
from bs4 import BeautifulSoup
import json

def get_page(url, delay=2):
    """Fetch a page with proper headers and delay"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    time.sleep(delay)
    response = requests.get(url, headers=headers)
    return BeautifulSoup(response.content, 'html.parser')

def save_json(data, filename):
    """Save data to JSON file"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"✅ Saved {len(data)} books to {filename}")

def load_json(filename):
    """Load data from JSON file"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
