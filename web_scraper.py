
import time
import os
import sys
import io
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, WebDriverException
import logging
from dotenv import load_dotenv
import chrome_config
from error_logger import ErrorLogger
from report_generator import create_asin_report_html
from email_utils import send_email

# Set UTF-8 encoding for output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Configure logging with UTF-8 encoding
logging.basicConfig(
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('error.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

error_logger = ErrorLogger()


def login(driver, email, password):
    """Handle login process with enhanced error handling"""
    print("\nStarting login process...")
    
    try:
        # Wait for login form with connection retry
        print("Waiting for login form...")
        max_retries = 3
        for attempt in range(max_retries):
            try:
                WebDriverWait(driver, 30).until(
                    lambda d: d.execute_script('return document.readyState') == 'complete'
                )
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"Retry {attempt + 1}: {str(e)[:80]}")
                    time.sleep(3)
                else:
                    raise Exception(f"Failed to load login page after {max_retries} attempts: {str(e)[:100]}")
        time.sleep(3)
        
        # Find and fill email with retry
        print("Looking for email input...")
        email_selectors = [
            'input[type="email"]',
            'input[name="email"]',
            '.MuiInputBase-input[type="email"]',
            'input#email',
            'input',
        ]
        
        email_input = None
        for selector in email_selectors:
            try:
                for attempt in range(2):
                    try:
                        elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        print(f"Selector '{selector}' found {len(elements)} elements")
                        for idx, element in enumerate(elements):
                            try:
                                if element.is_displayed():
                                    elem_type = element.get_attribute('type')
                                    elem_name = element.get_attribute('name')
                                    placeholder = element.get_attribute('placeholder')
                                    
                                    if elem_type == 'email' or 'email' in (elem_name or '').lower() or 'email' in (placeholder or '').lower():
                                        email_input = element
                                        print(f"Selected email input: type={elem_type}, name={elem_name}")
                                        break
                                    elif not email_input and elem_type in ['text', None, '']:
                                        email_input = element
                                        print(f"Selected fallback input: type={elem_type}")
                            except Exception as e:
                                continue
                        
                        if email_input:
                            break
                        break
                    except Exception as e:
                        if attempt < 1:
                            print(f"Retry finding elements: {str(e)[:60]}")
                            time.sleep(1)
                        else:
                            raise
                
                if email_input:
                    break
            except Exception as e:
                print(f"Selector {selector} error: {str(e)[:60]}")
                continue
        
        if not email_input:
            raise Exception("Could not find email input field")
        
        print("Entering email...")
        driver.execute_script("""
            const input = arguments[0];
            const value = arguments[1];
            input.value = value;
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
        """, email_input, email)
        time.sleep(2)
        
        # Find and fill password
        print("Looking for password input...")
        password_selectors = [
            'input[type="password"]',
            'input[name="password"]',
            'input#password'
        ]
        
        password_input = None
        for selector in password_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                print(f"Selector '{selector}' found {len(elements)} elements")
                for element in elements:
                    if element.is_displayed():
                        password_input = element
                        print(f"Found password input with selector: {selector}")
                        break
                if password_input:
                    break
            except Exception as e:
                print(f"Selector {selector} error: {str(e)[:60]}")
                continue
        
        if not password_input:
            # XPath fallback
            try:
                print("Trying XPath fallback for password input...")
                elements = driver.find_elements(By.XPATH, "//input[@type='password']")
                if elements and elements[0].is_displayed():
                    password_input = elements[0]
                    print("Found password input via XPath")
            except:
                pass
        
        if not password_input:
            raise Exception("Could not find password input field")
        
        print("Entering password...")
        driver.execute_script("""
            const input = arguments[0];
            const value = arguments[1];
            input.value = value;
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
        """, password_input, password)
        time.sleep(2)
        
        # Find and click submit button
        print("Looking for submit button...")
        submit_selectors = [
            'button[type="submit"]',
            '.MuiButton-contained',
            'button.MuiButton-containedPrimary',
            'button[type="button"]'
        ]
        
        submit_button = None
        for selector in submit_selectors:
            try:
                elements = WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))
                )
                print(f"Selector '{selector}' found {len(elements)} elements")
                for idx, element in enumerate(elements):
                    try:
                        if element.is_displayed() and element.is_enabled():
                            # Check if this looks like a submit button
                            btn_text = element.text.strip().lower()
                            btn_type = element.get_attribute('type')
                            print(f"  Button {idx}: text='{btn_text}', type='{btn_type}'")
                            
                            if btn_type == 'submit' or 'sign' in btn_text or 'login' in btn_text or 'submit' in btn_text:
                                submit_button = element
                                print(f"Selected submit button: '{element.text.strip()}'")
                                break
                            # If no specific match and this is the first button, use it as fallback
                            elif not submit_button:
                                submit_button = element
                                print(f"Selected fallback submit button: '{element.text.strip()}'")
                    except Exception as e:
                        print(f"  Error checking button {idx}: {str(e)[:60]}")
                
                if submit_button:
                    break
            except Exception as e:
                print(f"Selector {selector} error: {str(e)[:60]}")
                continue
        
        if not submit_button:
            raise Exception("Could not find submit button")
        
        print("Clicking submit button...")
        driver.execute_script("""
            const button = arguments[0];
            button.click();
            button.dispatchEvent(new MouseEvent('click', {
                bubbles: true,
                cancelable: true,
                view: window
            }));
        """, submit_button)
        
        # Wait for login to complete
        print("Waiting for login to complete...")
        max_login_wait = 60
        start_time = time.time()
        login_complete = False
        
        while time.time() - start_time < max_login_wait:
            try:
                current_url = driver.current_url.lower()
                print(f"Current URL: {current_url}")
                if "/signin" not in current_url:
                    print("[OK] Login successful! URL no longer contains /signin")
                    login_complete = True
                    break
            except Exception as url_error:
                print(f"Error checking URL: {str(url_error)[:60]}")
            
            time.sleep(2)
        
        if not login_complete:
            raise Exception("Timeout waiting for login to complete")
        
        return True
        
    except Exception as e:
        print(f"Login failed: {str(e)}")
        error_logger.save_error_context(driver, "Login Error", str(e))
        driver.save_screenshot("login_error.png")
        return False


def check_asins(driver, asin_list):
    """Check ASINs in the grid and collect ranking data"""
    if not driver or not asin_list:
        raise ValueError("Driver and ASIN list are required")
        
    try:
        # Wait for data grid to load
        print("\nWaiting for data grid to load...")
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '.MuiDataGrid-root'))
        )
        time.sleep(5)
        
        # Wait for keywords list
        print("\nWaiting for keywords list...")
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '.MuiTypography-root.MuiTypography-body2.MuiListItemText-secondary'))
            )
            print("Keywords list found")
            time.sleep(2)
        except Exception as e:
            print(f"Warning: Could not find keywords list: {str(e)}")

        # Attempt to click the first list item
        try:
            list_item = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '.MuiButtonBase-root.MuiListItem-root.MuiListItem-button'))
            )
            try:
                list_item.click()
                print("Clicked list item")
                time.sleep(1)
            except Exception:
                driver.execute_script("arguments[0].click();", list_item)
                time.sleep(1)
        except Exception:
            print("Could not find/click list item; continuing to checkbox search")

        # Find the select/unselect all checkbox
        print("\nLooking for select/unselect all checkbox...")
        checkbox_selectors = [
            'input[aria-label="Select all rows"]',
            'input[aria-label="Unselect all rows"]',
            'input[type="checkbox"]',
            ".MuiCheckbox-root input[type='checkbox']"
        ]

        checkbox = None
        checkbox_container = None

        for selector in checkbox_selectors:
            elements = []
            try:
                if selector.startswith('//'):
                    elements = driver.find_elements(By.XPATH, selector)
                else:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
            except Exception:
                elements = []

            print(f"Trying selector: {selector} (found {len(elements)})")

            for el in elements:
                try:
                    try:
                        container = el.find_element(By.XPATH, ".//ancestor::*[contains(@class,'MuiCheckbox-root') or contains(@class,'MuiButtonBase-root')][1]")
                    except Exception:
                        try:
                            container = el.find_element(By.XPATH, '..')
                        except Exception:
                            container = el

                    clickable = False
                    try:
                        clickable = container.is_displayed() and container.is_enabled()
                    except Exception:
                        clickable = False

                    if clickable:
                        checkbox = el
                        checkbox_container = container
                        print(f"Found checkbox via selector: {selector} (container tag: {container.tag_name})")
                        break
                except Exception:
                    continue

            if checkbox:
                break

        # XPath fallback
        if not checkbox:
            try:
                checkbox = driver.find_element(By.XPATH, "//input[@type='checkbox' and (@aria-label='Select all rows' or @aria-label='Unselect all rows')]")
                try:
                    checkbox_container = checkbox.find_element(By.XPATH, ".//ancestor::*[contains(@class,'MuiCheckbox-root') or contains(@class,'MuiButtonBase-root')][1]")
                except Exception:
                    checkbox_container = checkbox
                print("Found checkbox by XPath aria-label fallback")
            except Exception:
                checkbox = None
                checkbox_container = None

        if not checkbox or not checkbox_container:
            raise Exception("Could not find select all checkbox")

        # Check checkbox state
        try:
            aria = checkbox.get_attribute('aria-label') or ''
            is_checked = driver.execute_script('return arguments[0].checked;', checkbox)
        except Exception:
            aria = ''
            is_checked = False

        print(f"Checkbox aria: {aria}, checked={is_checked}")

        # Click checkbox if not checked
        if not is_checked:
            print("Clicking select all checkbox...")
            try:
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", checkbox_container)
            except Exception:
                pass
            
            click_success = False
            
            # Method 1: Try direct click on container
            try:
                print("Method 1: Direct click on container...")
                checkbox_container.click()
                time.sleep(2)
                is_checked = driver.execute_script('return arguments[0].checked;', checkbox)
                if is_checked:
                    click_success = True
                    print("[OK] Checkbox checked via direct click")
            except Exception as e:
                print(f"Direct click failed: {e}")
            
            # Method 2: JavaScript click with proper events
            if not click_success:
                try:
                    print("Method 2: JavaScript click with events...")
                    driver.execute_script("""
                        function checkCheckbox(input, container) {
                            // Focus the container
                            container.focus();
                            
                            // Simulate click events on container
                            ['mousedown', 'mouseup', 'click'].forEach(eventType => {
                                container.dispatchEvent(new MouseEvent(eventType, {
                                    view: window,
                                    bubbles: true,
                                    cancelable: true,
                                    buttons: 1
                                }));
                            });
                            
                            // Check the input if it's not already checked
                            if (!input.checked) {
                                input.checked = true;
                                input.dispatchEvent(new Event('change', { bubbles: true }));
                                input.dispatchEvent(new Event('input', { bubbles: true }));
                            }
                            
                            return input.checked;
                        }
                        return checkCheckbox(arguments[0], arguments[1]);
                    """, checkbox, checkbox_container)
                    time.sleep(2)
                    is_checked = driver.execute_script('return arguments[0].checked;', checkbox)
                    if is_checked:
                        click_success = True
                        print("[OK] Checkbox checked via JavaScript")
                except Exception as e:
                    print(f"JavaScript click failed: {e}")
            
            # Method 3: ActionChains click
            if not click_success:
                try:
                    print("Method 3: ActionChains click...")
                    actions = ActionChains(driver)
                    actions.move_to_element(checkbox_container)
                    actions.pause(1)
                    actions.click()
                    actions.perform()
                    time.sleep(2)
                    is_checked = driver.execute_script('return arguments[0].checked;', checkbox)
                    if is_checked:
                        click_success = True
                        print("[OK] Checkbox checked via ActionChains")
                except Exception as e:
                    print(f"ActionChains click failed: {e}")
            
            # Method 4: Direct property manipulation
            if not click_success:
                try:
                    print("Method 4: Direct property manipulation...")
                    driver.execute_script("""
                        const input = arguments[0];
                        input.checked = true;
                        input.disabled = false;
                        
                        // Dispatch all relevant events
                        const events = ['input', 'change', 'click', 'mousedown', 'mouseup'];
                        events.forEach(eventName => {
                            const event = new Event(eventName, { bubbles: true, cancelable: true });
                            input.dispatchEvent(event);
                        });
                        
                        return input.checked;
                    """, checkbox)
                    time.sleep(2)
                    is_checked = driver.execute_script('return arguments[0].checked;', checkbox)
                    if is_checked:
                        click_success = True
                        print("[OK] Checkbox checked via property manipulation")
                except Exception as e:
                    print(f"Property manipulation failed: {e}")
            
            if not click_success:
                raise Exception("Failed to check the select-all checkbox after trying all methods")
            else:
                print("Select all checkbox successfully checked!")
        else:
            print("Checkbox already checked")

        time.sleep(1)

        # Close any open dialogs that might be blocking the page
        print("\nClosing any open dialogs...")
        dialog_closed = False
        max_attempts = 5
        attempt = 0
        
        while attempt < max_attempts and not dialog_closed:
            attempt += 1
            print(f"Dialog close attempt {attempt}/{max_attempts}...")
            
            try:
                # Remove all visible dialogs from the DOM
                driver.execute_script("""
                    // Remove MuiDialog containers
                    const dialogs = document.querySelectorAll('.MuiDialog-container[role="presentation"]');
                    dialogs.forEach(dialog => {
                        const style = window.getComputedStyle(dialog);
                        if (style.opacity !== '0' && style.display !== 'none') {
                            // Try to find and click close button first
                            const closeBtn = dialog.querySelector('[aria-label="Close"], .MuiIconButton-root');
                            if (closeBtn && closeBtn.offsetParent !== null) {
                                closeBtn.click();
                            } else {
                                // Hide dialog by setting display none
                                dialog.style.display = 'none';
                                dialog.style.visibility = 'hidden';
                                dialog.style.opacity = '0';
                            }
                        }
                    });
                    
                    // Press Escape key
                    const escapeEvent = new KeyboardEvent('keydown', {
                        key: 'Escape',
                        keyCode: 27,
                        code: 'Escape',
                        bubbles: true,
                        cancelable: true
                    });
                    document.dispatchEvent(escapeEvent);
                    window.dispatchEvent(escapeEvent);
                """)
                time.sleep(1)
                
                # Check if dialogs are still visible
                remaining_dialogs = driver.execute_script("""
                    const dialogs = document.querySelectorAll('.MuiDialog-container[role="presentation"]');
                    let visible = 0;
                    dialogs.forEach(dialog => {
                        const style = window.getComputedStyle(dialog);
                        if (style.opacity !== '0' && style.display !== 'none' && style.visibility !== 'hidden') {
                            visible++;
                        }
                    });
                    return visible;
                """)
                
                print(f"Remaining visible dialogs: {remaining_dialogs}")
                
                if remaining_dialogs == 0:
                    print("[OK] All dialogs closed")
                    dialog_closed = True
                else:
                    time.sleep(1)
                    
            except Exception as e:
                print(f"Error in dialog detection: {e}")
            
        if not dialog_closed:
            print("Warning: Dialog may still be visible, continuing anyway...")
        
        # Wait for any animations to complete
        time.sleep(2)

        # Change pagination to 100
        print("\nChanging pagination to 100...")
        try:
            # Find the pagination select using the class from the user's HTML
            # class="MuiSelect-select MuiTablePagination-select MuiSelect-standard MuiInputBase-input css-1cccqvr"
            pagination_select = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '.MuiTablePagination-select'))
            )
            
            # Scroll into view
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", pagination_select)
            time.sleep(1)

            current_val = pagination_select.text.strip()
            print(f"Current pagination value: {current_val}")
            
            if current_val == '100':
                print("Pagination already set to 100")
            else:
                # Click to open options - Try multiple ways
                print("Clicking pagination dropdown...")
                try:
                    pagination_select.click()
                except Exception:
                    driver.execute_script("arguments[0].click();", pagination_select)
                
                time.sleep(1)
                
                # Find and click '100' option
                print("Selecting '100' option...")
                option_clicked = False
                option_selectors = [
                    "//li[@role='option' and text()='100']",
                    "//li[contains(@class, 'MuiMenuItem-root') and text()='100']",
                    "//li[@data-value='100']",
                    "//li[normalize-space()='100']"
                ]
                
                for selector in option_selectors:
                    try:
                        option = WebDriverWait(driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        option.click()
                        option_clicked = True
                        print(f"Clicked option using selector: {selector}")
                        break
                    except:
                        continue
                
                if not option_clicked:
                    # Try JS click on the first found element
                    for selector in option_selectors:
                        try:
                            option = driver.find_element(By.XPATH, selector)
                            driver.execute_script("arguments[0].click();", option)
                            option_clicked = True
                            print(f"Clicked option using JS and selector: {selector}")
                            break
                        except:
                            continue

                if option_clicked:
                    print("[OK] Pagination changed to 100")
                    time.sleep(3) # Wait for grid reload
                else:
                    print("Warning: Could not find '100' option")

        except Exception as e:
            print(f"Warning: Could not change pagination: {e}")

        # Look for search button
        print("\nLooking for search button...")
        
        # First, let's debug all available buttons
        all_buttons = driver.find_elements(By.CSS_SELECTOR, 'button')
        print(f"\n=== ALL BUTTONS DEBUG ===")
        print(f"Total buttons found: {len(all_buttons)}")
        for i, btn in enumerate(all_buttons):
            try:
                if btn.is_displayed():
                    text = btn.text.strip()
                    classes = btn.get_attribute('class')
                    print(f"Button {i}: Text='{text}' | Classes: {classes[:80]}")
            except:
                pass
        print(f"=== END DEBUG ===\n")

        search_button = None
        
        # Strategy 1: Look for containedSecondary first (most specific)
        try:
            print("Strategy 1: Looking for MuiButton-containedSecondary...")
            elements = driver.find_elements(By.CSS_SELECTOR, 'button.MuiButton-containedSecondary')
            print(f"Found {len(elements)} element(s)")
            
            for elem in elements:
                text = elem.text.strip()
                is_displayed = elem.is_displayed()
                is_enabled = elem.is_enabled()
                print(f"  Element text: '{text}', displayed={is_displayed}, enabled={is_enabled}")
                
                if 'search' in text.lower() and 'stop' not in text.lower():
                    search_button = elem
                    print(f"[FOUND] Search button via Strategy 1: {text}")
                    break
        except Exception as e:
            print(f"Strategy 1 failed: {e}")
        
        # Strategy 2: Use XPath to find button with exact "Search" text (case-insensitive)
        if not search_button:
            try:
                print("\nStrategy 2: Using XPath for 'Search' text (case-insensitive)...")
                elements = driver.find_elements(By.XPATH, "//button[translate(normalize-space(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')='search']")
                print(f"Found {len(elements)} element(s)")
                
                if elements:
                    for elem in elements:
                        text = elem.text.strip()
                        is_displayed = elem.is_displayed()
                        is_enabled = elem.is_enabled()
                        print(f"  Element text: '{text}', displayed={is_displayed}, enabled={is_enabled}")
                        
                        if is_displayed or is_enabled:  # Be lenient with display check
                            search_button = elem
                            print(f"[FOUND] Search button via XPath: {text}")
                            break
            except Exception as e:
                print(f"Strategy 2 failed: {e}")
        
        # Strategy 3: Find all contained buttons and filter by exact text
        if not search_button:
            try:
                print("\nStrategy 3: Finding all MuiButton-contained and filtering...")
                elements = driver.find_elements(By.CSS_SELECTOR, 'button.MuiButton-contained')
                print(f"Found {len(elements)} button(s) with MuiButton-contained")
                
                for element in elements:
                    text = element.text.strip()
                    is_displayed = element.is_displayed()
                    is_enabled = element.is_enabled()
                    
                    print(f"  Button: '{text}', displayed={is_displayed}, enabled={is_enabled}")
                    
                    # Check for exact "Search" match (case-insensitive)
                    if text.lower() == 'search':
                        search_button = element
                        print(f"[FOUND] Search button via Strategy 3: {text}")
                        break
            except Exception as e:
                print(f"Strategy 3 failed: {e}")
        
        # Strategy 4: Direct button index lookup (Button 7 from debug)
        if not search_button:
            try:
                print("\nStrategy 4: Direct button lookup by index...")
                all_buttons = driver.find_elements(By.CSS_SELECTOR, 'button')
                print(f"Total buttons: {len(all_buttons)}")


                
                if len(all_buttons) > 7:
                    elem = all_buttons[7]
                    text = elem.text.strip()
                    is_displayed = elem.is_displayed()
                    is_enabled = elem.is_enabled()
                    
                    print(f"  Button 7: '{text}', displayed={is_displayed}, enabled={is_enabled}")
                    
                    if text.lower() == 'search':
                        search_button = elem
                        print(f"[FOUND] Search button at index 7: {text}")
            except Exception as e:
                print(f"Strategy 4 failed: {e}")
        
        if not search_button:
            raise Exception("Could not find search button after trying all strategies")

        # Click search button
        print("Clicking search button...")
        
        # Scroll button into view
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", search_button)
        time.sleep(1)
        
        # Make absolutely sure no dialogs are blocking
        driver.execute_script("""
            document.querySelectorAll('.MuiDialog-container, .MuiBackdrop-root').forEach(el => {
                el.style.display = 'none';
                el.style.visibility = 'hidden';
                el.style.pointerEvents = 'none';
            });
        """)
        time.sleep(1)

        click_successful = False
        
        # Method 1: Direct property and click
        try:
            print("Method 1: Direct click after removing barriers...")
            driver.execute_script("arguments[0].click();", search_button)
            click_successful = True
            print("[OK] Direct click successful")
        except Exception as e:
            print(f"  Direct click failed: {str(e)[:80]}")

        # Method 2: Focus and click with events
        if not click_successful:
            try:
                print("Method 2: JavaScript click with events...")
                driver.execute_script("""
                    const btn = arguments[0];
                    btn.focus();
                    btn.disabled = false;
                    ['mousedown', 'mouseup', 'click'].forEach(eventType => {
                        btn.dispatchEvent(new MouseEvent(eventType, {
                            view: window,
                            bubbles: true,
                            cancelable: true,
                            buttons: 1
                        }));
                    });
                """, search_button)
                click_successful = True
                print("[OK] JavaScript click successful")
            except Exception as e:
                print(f"  JavaScript click failed: {str(e)[:80]}")

        # Method 3: ActionChains
        if not click_successful:
            try:
                print("Method 3: ActionChains click...")
                actions = ActionChains(driver)
                actions.move_to_element(search_button)
                actions.pause(0.5)
                actions.click()
                actions.perform()
                click_successful = True
                print("[OK] ActionChains click successful")
            except Exception as e:
                print(f"  ActionChains click failed: {str(e)[:80]}")

        # Method 4: Direct Selenium click
        if not click_successful:
            try:
                print("Method 4: Direct Selenium click...")
                search_button.click()
                click_successful = True
                print("[OK] Direct Selenium click successful")
            except Exception as e:
                print(f"  Direct Selenium click failed: {str(e)[:80]}")

        if click_successful:
            print("[OK] Search button clicked successfully")
        else:
            print("WARNING: Could not click search button")

        time.sleep(5)

        # Wait for search to start (Stop Search button appears)
        print("Waiting for search to start...")
        search_started = False
        try:
            for attempt in range(30):
                try:
                    # Check for Stop Search button specifically
                    stop_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Stop Search')]")
                    if stop_buttons:
                        print(f"[OK] Search started - Found Stop Search button")
                        search_started = True
                        break
                    
                    # Also check the secondary button state
                    secondary_btns = driver.find_elements(By.CSS_SELECTOR, 'button.MuiButton-containedSecondary')
                    if secondary_btns:
                        btn_text = secondary_btns[0].text.strip()
                        print(f"Attempt {attempt+1}: Secondary button text: '{btn_text}'")
                        
                        if "Stop" in btn_text or "stop" in btn_text.lower():
                            print("[OK] Search started (Stop button visible)")
                            search_started = True
                            break
                except Exception as e:
                    print(f"Error checking button state: {str(e)[:60]}")
                time.sleep(2)
            
            if not search_started:
                print("Warning: Search may not have started properly")
        except Exception as e:
            print(f"Error checking search start: {e}")

        # Wait for search to complete (Stop Search button disappears, Search button returns)
        print("\nWaiting for search to complete (checking every 0.5 seconds)...")
        search_completed = False
        try:
            max_attempts = 360  # 180 seconds maximum (0.5 second intervals)
            for attempt in range(max_attempts):
                try:
                    # Check for Stop Search button - if it doesn't exist, search is complete
                    stop_buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'Stop Search')]")
                    
                    if not stop_buttons:  # Stop Search button is gone = search is done
                        print(f"[OK] Search completed - Stop Search button disappeared")
                        search_completed = True
                        break
                    else:
                        # Also verify Search button is back
                        search_btns = driver.find_elements(By.XPATH, "//button[contains(text(), 'Search') and not(contains(text(), 'Stop'))]")
                        if search_btns:
                            print(f"[OK] Search completed - Search button returned")
                            search_completed = True
                            break
                        
                        if attempt % 20 == 0 and attempt > 0:  # Log every 10 seconds
                            print(f"Still searching... (attempt {attempt+1}, ~{attempt*0.5}s)")
                            
                except Exception as e:
                    if attempt % 20 == 0 and attempt > 0:
                        print(f"Checking search status... (attempt {attempt+1})")
                
                time.sleep(0.5)  # Check every 0.5 seconds for faster detection
            
            if search_completed:
                time.sleep(2)  # Wait for data grid to fully populate
                print("Data ready for collection")
            else:
                print("Warning: Timeout waiting for search to complete (180 seconds) - proceeding anyway")
        except TimeoutException as e:
            print(f"Timeout exception: {e} - proceeding anyway")
        except Exception as e:
            print(f"Error waiting for search completion: {e}")

        # Collect data
        print("\nCollecting ranking data...")
        rows = driver.find_elements(By.CSS_SELECTOR, '.MuiDataGrid-row')
        print(f"Found {len(rows)} rows")

        data = []
        asin_set = set(asin_list)
        matched_asins = set()
        all_found_asins = set()  # Track all ASINs found in grid
        
        # Extract ASIN from cell text
        def extract_asin_only(cell_text):
            """Extract only ASIN code from cell text (all ASINs, not just target ones)"""
            if not cell_text:
                return ''
            # First check if any target ASIN is in this cell
            for asin in asin_list:
                if asin in cell_text:
                    return asin
            
            # If no target ASIN, try to extract any ASIN (10 char starting with B)
            words = cell_text.split()
            for word in words:
                # Check if this looks like an ASIN (10 chars, starts with B)
                if len(word) >= 10 and word[:1] == 'B':
                    potential_asin = word[:10]
                    # Verify it's alphanumeric
                    if potential_asin[1:10].isalnum():
                        return potential_asin
            return ''
        
        # Extract ALL ASINs from cell (including non-target ones)
        def extract_all_asins_from_cell(cell_text):
            """Extract all ASIN codes from cell text (10 characters starting with 'B')"""
            if not cell_text:
                return []
            asins = []
            words = cell_text.split()
            for word in words:
                if len(word) >= 10 and word[:1] == 'B' and word[1:10].isalnum():
                    # This looks like an ASIN
                    potential_asin = word[:10]
                    if potential_asin not in asins:
                        asins.append(potential_asin)
            return asins
        
        for row in rows:
            try:
                cells = row.find_elements(By.CSS_SELECTOR, '.MuiDataGrid-cell')
                row_text = ' '.join([cell.text for cell in cells])
                
                # Skip empty rows (rows with no keyword)
                keyword_text = cells[0].text.strip() if cells else ''
                if not keyword_text:
                    print(f"[SKIP] Empty row detected, skipping...")
                    continue
                
                # Collect all ASINs found in ranking columns for every row
                for i in range(1, 6):  # Columns 1-5 are ranking columns
                    if i < len(cells):
                        asins_in_cell = extract_all_asins_from_cell(cells[i].text)
                        for asin in asins_in_cell:
                            all_found_asins.add(asin)
                
                # Create row data for ALL keywords (not just target ASINs)
                row_data = {
                    'asin': cells[0].text if cells else '',  # Use first column as keyword/identifier
                    'keyword': cells[0].text if cells else '',
                    'sp_ad_1': extract_asin_only(cells[1].text) if len(cells) > 1 else '',
                    'sp_ad_2': extract_asin_only(cells[2].text) if len(cells) > 2 else '',
                    'organic_1': extract_asin_only(cells[3].text) if len(cells) > 3 else '',
                    'organic_2': extract_asin_only(cells[4].text) if len(cells) > 4 else '',
                    'organic_3': extract_asin_only(cells[5].text) if len(cells) > 5 else ''
                }
                data.append(row_data)
                
                # Check if any target ASIN is in this row
                found_asin = None
                for potential_asin in asin_set:
                    if potential_asin in row_text:
                        found_asin = potential_asin
                        matched_asins.add(potential_asin)
                        break
                
                if found_asin:
                    print(f"[FOUND] Keyword: {cells[0].text if cells else 'N/A'} | Target ASIN: {found_asin}")
                else:
                    print(f"[KEYWORD] {cells[0].text if cells else 'N/A'}")
                    
            except Exception as e:
                print(f"Error processing row: {str(e)}")
                continue
        
        missing_asins = asin_set - matched_asins
        if missing_asins:
            print(f"\nWarning: The following ASINs were not found: {missing_asins}")
        else:
            print(f"\nSuccess: All target ASINs were found!")

        # Print all ASINs found in grid results
        print("\n" + "="*100)
        print("ALL ASINs FOUND IN GRID RESULTS:")
        print("="*100)
        if all_found_asins:
            sorted_asins = sorted(list(all_found_asins))
            print(f"Total unique ASINs found: {len(sorted_asins)}")
            print("\nASIN List with Links:")
            
            # Also save to a clickable HTML file
            html_asins = """
            <html>
            <head>
                <title>ASIN Results</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 20px; }
                    .container { max-width: 600px; }
                    .asin-item { margin: 15px 0; padding: 10px; background: #f5f5f5; border-radius: 5px; }
                    a { color: #146EB4; text-decoration: none; font-weight: bold; font-size: 16px; }
                    a:hover { text-decoration: underline; }
                    .target { color: green; font-weight: bold; }
                    .competitor { color: #FF9900; font-weight: bold; }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>Amazon ASIN Results</h1>
                    <p>Total unique ASINs found: """ + str(len(sorted_asins)) + """</p>
            """
            
            for asin in sorted_asins:
                is_target = "[TARGET]" if asin in asin_list else "[COMPETITOR]"
                target_class = "target" if asin in asin_list else "competitor"
                amazon_link = f"https://www.amazon.in/dp/{asin}"
                
                # Console output with clickable link format
                print(f"  <a href='{amazon_link}'>{asin}</a> <span class='{target_class}'>{is_target}</span>")
                
                # Add to HTML file
                html_asins += f"""
                    <div class="asin-item">
                        <a href="{amazon_link}" target="_blank">{asin}</a>
                        <span class="{target_class}"> {is_target}</span>
                    </div>
                """
            
            html_asins += """
                </div>
            </body>
            </html>
            """
            
            # Save HTML file
            try:
                with open("asin_results.html", "w", encoding="utf-8") as f:
                    f.write(html_asins)
                print(f"\n[SAVED] Clickable ASIN list saved to: asin_results.html")
            except Exception as e:
                print(f"Error saving HTML file: {e}")
        else:
            print("No ASINs found in grid results")
        print("="*100)

        # Print results
        print("\nRanking Results for Target ASINs:")
        print("="*100)
        print(f"{'ASIN':<15} {'Keyword':<40} {'SP Ad 1':<12} {'SP Ad 2':<12}")
        print("-"*100)

        for row in data:
            try:
                asin = row['asin'] if row['asin'] else 'N/A'
                keyword = row['keyword'].replace('\u2033', '"').replace('\u2032', "'") if row['keyword'] else ''
                sp_ad_1 = row['sp_ad_1'].replace('\u2033', '"').replace('\u2032', "'") if row['sp_ad_1'] else ''
                sp_ad_2 = row['sp_ad_2'].replace('\u2033', '"').replace('\u2032', "'") if row['sp_ad_2'] else ''
                
                # Safely encode output
                output_line = f"{asin:<15} {keyword:<40} {sp_ad_1:<12} {sp_ad_2:<12}"
                try:
                    print(output_line)
                except UnicodeEncodeError:
                    # If encoding fails, try encoding with errors='replace'
                    print(output_line.encode('utf-8', errors='replace').decode('utf-8'))
            except Exception as print_error:
                try:
                    print(f"Error printing row: {str(print_error)[:100]}")
                except:
                    pass
                continue

        print("="*100)
        print(f"Data collection complete! Found {len(data)} results for {len(matched_asins)} target ASIN(s)")

        # Generate and send HTML email report
        if data:
            try:
                print("\nGenerating and sending email report...")
                html_report = create_asin_report_html(data, asin_list)
                
                subject = f"Amazon ASIN Ranking Report - {len(data)} Keywords"
                
                if send_email(subject, html_report, is_html=True):
                    print("[SUCCESS] Email report sent successfully!")
                else:
                    print("[FAILED] Failed to send email report")
            except Exception as email_error:
                print(f"Error generating/sending email: {str(email_error)}")
        else:
            print("WARNING: No data to send - email report skipped")

    except Exception as e:
        try:
            error_msg = str(e)
            # Remove problematic characters
            error_msg = error_msg.encode('ascii', errors='ignore').decode('ascii')
            if error_msg:
                print(f"\nError checking ASINs: {error_msg}")
                error_logger.save_error_context(driver, "ASIN Check Error", error_msg)
            else:
                print("\nError checking ASINs: An error occurred (unable to display message)")
                error_logger.save_error_context(driver, "ASIN Check Error", "Undisplayable error")
        except:
            print("\nError checking ASINs: An error occurred")
        try:
            driver.save_screenshot("asin_check_error.png")
        except:
            pass
        raise


def main():
    """Main execution function"""
    driver = None
    try:
        load_dotenv()
        signin_url = os.getenv('SIGNIN_URL', 'https://app.sellermate.ai/signin')
        email = os.getenv('SELLERMATE_EMAIL')
        password = os.getenv('SELLERMATE_PASSWORD')
        target_url = "https://app.sellermate.ai/liveads?wid=667147051a73f60d1f5787b2&aid=6671474f6b8eb6ed27529c98&sm=live-ads-main"
        
        if not email or not password:
            raise ValueError("Missing required environment variables. Please set SELLERMATE_EMAIL and SELLERMATE_PASSWORD in .env file")
        
        asin_list = ["B0FDLB7BQZ", "B0FFM8M9B5", "B0FFMQB3KL", "B0FZC6YLKG", "B0FZJNZS65"]
        
        print(f"\nStarting web scraper for ASINs: {', '.join(asin_list)}")
        
        driver = chrome_config.setup_driver(headless_mode=False)
        if not driver:
            raise Exception("Failed to create WebDriver")
        
        print("\nStarting scraping process...")
        
        try:
            print(f"Navigating to signin page: {signin_url}")
            driver.get(signin_url)
            
            if not login(driver, email, password):
                raise Exception("Login failed")
            
            print(f"\nNavigating to target page: {target_url}")
            try:
                driver.get(target_url)
                print("Page navigation initiated, waiting for load...")
                WebDriverWait(driver, 60).until(
                    lambda d: d.execute_script('return document.readyState') == 'complete'
                )
                print("Page loaded successfully")
            except TimeoutException:
                print("Warning: Page load timeout, continuing anyway...")
            time.sleep(5)
            
            print("\nLooking for SaveAltIcon button...")
            
            save_button = None
            selectors = [
                '[data-testid="SaveAltIcon"]',
                'svg[data-testid="SaveAltIcon"]',
                'button svg[data-testid="SaveAltIcon"]',
                'button.MuiButtonBase-root:has(svg)',
                'button.MuiIconButton-root',
            ]
            
            for selector in selectors:
                try:
                    print(f"Trying selector: {selector}")
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    
                    for element in elements:
                        try:
                            if element.is_displayed():
                                if 'button' not in selector:
                                    save_button = element.find_element(By.XPATH, "ancestor::button")
                                else:
                                    save_button = element
                                    
                                if save_button and save_button.is_displayed() and save_button.is_enabled():
                                    print(f"Found clickable button with selector: {selector}")
                                    break
                        except:
                            continue
                            
                    if save_button:
                        break
                except Exception as e:
                    print(f"Selector {selector} failed: {str(e)}")
                    continue
            
            if not save_button:
                try:
                    save_button = driver.find_element(By.XPATH, "//button[.//svg[contains(@class, 'MuiSvgIcon-root')]]")
                except:
                    pass
                    
            if not save_button:
                with open("button_search_debug.html", "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                raise Exception("Could not find SaveAltIcon button after trying all selectors")

            print("Found SaveAltIcon button, attempting to click...")
            
            driver.execute_script("""
                arguments[0].scrollIntoView({
                    behavior: 'smooth',
                    block: 'center',
                    inline: 'center'
                });
            """, save_button)
            time.sleep(2)
            
            click_successful = False
            
            try:
                print("Attempting JavaScript click...")
                driver.execute_script("""
                    function clickElement(element) {
                        element.dispatchEvent(new MouseEvent('mousedown', {
                            bubbles: true,
                            cancelable: true,
                            view: window
                        }));
                        
                        element.dispatchEvent(new MouseEvent('mouseup', {
                            bubbles: true,
                            cancelable: true,
                            view: window
                        }));
                        
                        element.dispatchEvent(new MouseEvent('click', {
                            bubbles: true,
                            cancelable: true,
                            view: window
                        }));
                    }
                    clickElement(arguments[0]);
                """, save_button)
                click_successful = True
            except Exception as js_error:
                print(f"JavaScript click failed: {str(js_error)}")
            
            if not click_successful:
                try:
                    print("Attempting ActionChains click...")
                    actions = ActionChains(driver)
                    actions.move_to_element(save_button)
                    actions.pause(1)
                    actions.click()
                    actions.perform()
                    click_successful = True
                except Exception as action_error:
                    print(f"ActionChains click failed: {str(action_error)}")
            
            if not click_successful:
                try:
                    print("Attempting direct click...")
                    WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, 'button.MuiButtonBase-root'))
                    )
                    save_button.click()
                    click_successful = True
                except Exception as click_error:
                    print(f"Direct click failed: {str(click_error)}")
            
            if not click_successful:
                raise Exception("All click methods failed")
            
            print("SaveAltIcon clicked successfully")
            time.sleep(2)
            
            check_asins(driver, asin_list)
            
        except Exception as e:
            try:
                error_msg = str(e)
                # Remove problematic characters
                error_msg = error_msg.encode('ascii', errors='ignore').decode('ascii')
                if error_msg:
                    print(f"Error during scraping: {error_msg}")
                    error_logger.save_error_context(driver, "Scraping Error", error_msg)
                else:
                    print("Error during scraping: An error occurred (unable to display message)")
                    error_logger.save_error_context(driver, "Scraping Error", "Undisplayable error")
            except:
                print("Error during scraping: An error occurred")
            try:
                driver.save_screenshot("scraping_error.png")
            except:
                pass
            raise
        
    except Exception as e:
        try:
            error_msg = str(e)
            # Remove problematic characters
            error_msg = error_msg.encode('ascii', errors='ignore').decode('ascii')
            if error_msg:
                print(f"\nError during execution: {error_msg}")
            else:
                print("\nError during execution: An error occurred (unable to display message)")
            if driver:
                error_logger.save_error_context(driver, "Main Error", error_msg if error_msg else "Undisplayable error")
                try:
                    driver.save_screenshot("main_error.png")
                except:
                    pass
        except:
            print("\nError during execution: An error occurred")
    finally:
        if driver:
            try:
                driver.quit()
            except Exception as e:
                print(f"\nError during cleanup: {str(e)}")


if __name__ == "__main__":
    main()
