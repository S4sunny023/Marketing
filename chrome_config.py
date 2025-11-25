import undetected_chromedriver as uc
from selenium.webdriver.chrome.options import Options

def get_chrome_options(headless_mode=False):
    """
    Configure and return Chrome options for the WebDriver
    
    Args:
        headless_mode (bool): Whether to run Chrome in headless mode
    
    Returns:
        uc.ChromeOptions: Configured Chrome options
    """
    options = uc.ChromeOptions()
    
    # Basic stability options
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    
    # Anti-detection measures
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--disable-extensions')
    
    # Additional anti-detection
    options.add_argument('--disable-web-security')
    options.add_argument('--disable-site-isolation-trials')
    
    # Disable unnecessary features
    options.add_argument('--disable-notifications')
    options.add_argument('--no-first-run')
    options.add_argument('--no-default-browser-check')
    
    # Set a custom user agent
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36')
    
    # Additional stability options
    options.add_argument('--disable-features=IsolateOrigins,site-per-process')
    options.add_argument('--window-size=1920,1080')
    
    if headless_mode:
        options.add_argument('--headless=new')
    
    return options

def setup_driver(headless_mode=False):
    """
    Set up and configure Chrome WebDriver with undetected-chromedriver
    
    Args:
        headless_mode (bool): Whether to run Chrome in headless mode
    
    Returns:
        uc.Chrome: Configured Chrome WebDriver instance
    """
    try:
        print("Initializing undetected Chrome driver...")
        options = get_chrome_options(headless_mode)
        
        # Create driver with enhanced configuration
        driver = uc.Chrome(
            options=options,
            driver_executable_path="./chromedriver.exe",
            headless=headless_mode,
            use_subprocess=True,
            version_main=141  # Explicitly set version to match Chrome 141
        )
        
        # Set timeouts
        driver.set_page_load_timeout(120)  # 2 minutes for page load
        driver.set_script_timeout(60)
        driver.implicitly_wait(15)
        
        # Get Chrome and ChromeDriver versions for diagnostics
        chrome_version = driver.capabilities['browserVersion']
        driver_version = driver.capabilities.get('chrome', {}).get('chromedriverVersion', 'unknown')
        print(f"\nDiagnostic Information:")
        print(f"Chrome Version: {chrome_version}")
        print(f"ChromeDriver Version: {driver_version}")
        
        print("Chrome driver initialized successfully")
        return driver
        
    except Exception as e:
        print(f"\nError creating Chrome driver: {e}")
        print("\nPlease ensure:")
        print("1. Chrome browser is installed and up to date")
        print("2. ChromeDriver version matches your Chrome browser version")
        print("3. ChromeDriver is in the correct location or in system PATH")
        print("4. You have necessary permissions to execute ChromeDriver")
        raise