from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import os
from datetime import datetime

def get_chrome_options():
    chrome_options = Options()
    
    # Create a unique user data directory based on timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    user_data_dir = f"/tmp/chrome-data-{timestamp}"
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir, exist_ok=True)
    
    # Essential options for running Chrome in a container
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--headless=new')  # Using the new headless mode
    chrome_options.add_argument(f'--user-data-dir={user_data_dir}')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--disable-software-rasterizer')
    chrome_options.add_argument('--remote-debugging-port=0')  # Use random debugging port
    
    # Additional options for stability and automation
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument('--disable-infobars')
    chrome_options.add_argument('--disable-notifications')
    chrome_options.add_argument('--disable-features=VizDisplayCompositor')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-web-security')
    chrome_options.add_argument('--allow-running-insecure-content')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--start-maximized')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    
    # Additional preferences
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    return chrome_options
