from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from typing import List, Dict, Any

import time
import os
import pandas as pd
from dotenv import load_dotenv
from tabulate import tabulate
from email_utils import send_email  # Import our email utility

def check_asins(driver, asin_list: List[str]):
    """Check if ASINs in the table match with the provided list and generate detailed report"""
    try:
        # Wait for grid cells to be present
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '.MuiDataGrid-cell'))
        )
        
        print(f"\nChecking rankings for ASINs: {', '.join(asin_list)}")
        print("="*50)
        print("Found", len(asin_list), "keywords to check\n")
        
        # Dictionary to store all keyword and ASIN data
        keyword_data = {}
        found_keywords = set()
        page = 1
        headers = []
        
        # Define SP Ad Rank and Organic Rank selectors
        position_selectors = {
            'SP Ad Rank 1': 'div[data-field="SponsoredAd Position1"]',
            'SP Ad Rank 2': 'div[data-field="SponsoredAd Position2"]',
            'Organic Rank 1': 'div[data-field="OrganicRank Position1"]',
            'Organic Rank 2': 'div[data-field="OrganicRank Position2"]',
            'Organic Rank 3': 'div[data-field="OrganicRank Position3"]'
        }
        
        # Dictionary to track ASIN appearances
        asin_appearances = {asin: {'keywords': [], 'ranks': [], 'total_appearances': 0} for asin in asin_list}
        
        while True:
            # Get column headers if we haven't already
            if not headers:
                header_elements = driver.find_elements(By.CSS_SELECTOR, '.MuiDataGrid-columnHeaderTitle.css-rw8nxc')
                headers = [header.text.strip() for header in header_elements]
            
            # Check elements on the current page
            typography_elements = driver.find_elements(By.CSS_SELECTOR, '.MuiTypography-root.MuiTypography-subtitle2.css-en72ms')
            
            for element in typography_elements:
                try:
                    # Get the text content (keyword) and find the corresponding h6 element
                    keyword = element.text.strip()
                    parent_row = element.find_element(By.XPATH, "ancestor::div[contains(@class, 'MuiDataGrid-row')]")
                    row_index = parent_row.get_attribute("data-rowindex")
                    
                    # Use the row's data to find ASIN
                    asin = "No ASIN found"
                    
                    # First try direct attribute approach
                    try:
                        # Look for the ASIN in the sponsored ad positions
                        sponsored_position_selectors = [
                            'div[data-field="SponsoredAd Position1"]',
                            'div[data-field="SponsoredAd Position2"]',
                            'div[data-field="SponsoredAd Position3"]',
                            'div[data-field="SponsoredAd Position4"]'
                        ]
                        
                        for selector in sponsored_position_selectors:
                            try:
                                cell = parent_row.find_element(By.CSS_SELECTOR, selector)
                                h6_elements = cell.find_elements(By.CSS_SELECTOR, 'h6')
                                for h6 in h6_elements:
                                    text = h6.text.strip()
                                    # Validate that this matches ASIN pattern (10 characters, alphanumeric)
                                    if len(text) == 10 and text.isalnum():
                                        asin = text
                                        break
                                if asin != "No ASIN found":
                                    break
                            except:
                                continue
                    except Exception as e:
                        print(f"Error finding ASIN: {str(e)}")
                    
                    # Get both SP Ad and Organic Ranks for this row
                    sp_ranks = []
                    organic_ranks = []
                    rank_values = {'sp_ad': {}, 'organic': {}}
                    
                    # Check all ranking positions
                    for rank_name, selector in position_selectors.items():
                        try:
                            cell = parent_row.find_element(By.CSS_SELECTOR, selector)
                            h6_elements = cell.find_elements(By.CSS_SELECTOR, 'h6')
                            for h6 in h6_elements:
                                # Check for text content matching ASIN pattern
                                text = h6.text.strip()
                                if len(text) == 10 and text.isalnum():  # Any ASIN, not just target list
                                    position_num = rank_name.split()[-1]
                                    rank_type = 'SP Ad' if 'SP Ad' in rank_name else 'Organic'
                                    
                                    # Store rank information based on type
                                    if rank_type == 'SP Ad':
                                        sp_ranks.append(position_num)
                                        rank_values['sp_ad'][position_num] = text  # Store ASIN
                                    else:
                                        organic_ranks.append(position_num)
                                        rank_values['organic'][position_num] = text  # Store ASIN
                        except Exception as e:
                            continue
                    
                    # Record all positions found
                    if not sp_ranks:
                        sp_ranks = ["N/A"]
                        rank_values['sp_ad']['N/A'] = "N/A"
                    
                    if not organic_ranks:
                        organic_ranks = ["N/A"]
                        rank_values['organic']['N/A'] = "N/A"
                            
                    # Process keyword data (both SP Ad and Organic Rankings)
                    if keyword not in keyword_data:
                        keyword_data[keyword] = {
                            'asins': {asin: {
                                'sp_ad_positions': [], 
                                'organic_positions': [],
                                'status': '✗ Not Ranking'
                            } for asin in asin_list},
                            'rank_values': rank_values  # Store the actual ASINs in each position
                        }
                    
                    # Check if this ASIN is in our target list
                    if asin in asin_list:
                        sp_ad_positions = []
                        organic_positions = []
                        
                        # Process SP Ad Rankings
                        for pos_value in rank_values['sp_ad'].values():
                            if pos_value != "N/A":
                                sp_ad_positions.append(f"SP Ad #{pos_value}")
                        
                        # Process Organic Rankings
                        for pos_value in rank_values['organic'].values():
                            if pos_value != "N/A":
                                organic_positions.append(f"Organic #{pos_value}")
                        
                        status = '✓ Ranking' if sp_ad_positions or organic_positions else '✗ Not Ranking'
                        
                        keyword_data[keyword]['asins'][asin] = {
                            'sp_ad_positions': sp_ad_positions,
                            'organic_positions': organic_positions,
                            'status': status
                        }
                except Exception as e:
                    print(f"Error processing element: {str(e)}")
                    continue
            
            # Try to go to next page
            try:
                next_button = driver.find_element(By.CSS_SELECTOR, 'button[aria-label="Go to next page"]')
                if 'Mui-disabled' in next_button.get_attribute('class'):
                    print("\nReached last page")
                    break
                    
                print("\nMoving to next page...")
                next_button.click()
                time.sleep(3)  # Wait for page to load
                page += 1
                
            except Exception as e:
                print("\nNo more pages or error navigating:", str(e))
                break
                
        print("\nASIN verification completed")
        
        # Generate Comprehensive SP Ad Ranking Report
        print("\nComprehensive SP Ad Ranking Report:")
        print("="*100)
        
        # Create the header
        header = "+-----------------+------------+------------+------------------+------------------+------------------+------------------+"
        row_format = "| {:<15} | {:<10} | {:<10} | {:<16} | {:<16} | {:<16} | {:<16} |"
        
        # Print the header
        print(header)
        print(row_format.format("Keywords", "SP AD RANK 1", "SP AD RANK 2", "Organic Ranking 1", "Organic Ranking 2", "Organic Ranking 3", "MISSING ASIN"))
        print("+==================+============+================================+================================+======================+")
        
        # Sort keywords and ASINs for consistent output
        sorted_keywords = sorted(keyword_data.keys())
        
        # Show all keywords and ASINs with their ranking status
        for keyword in sorted_keywords:
            for asin in asin_list:
                asin_data = keyword_data[keyword]['asins'][asin]
                
                # Get rankings from stored values
                sp_rank1 = keyword_data[keyword].get('rank_values', {}).get('sp_ad', {}).get('1', "---")
                sp_rank2 = keyword_data[keyword].get('rank_values', {}).get('sp_ad', {}).get('2', "---")
                org_rank1 = keyword_data[keyword].get('rank_values', {}).get('organic', {}).get('1', "---")
                org_rank2 = keyword_data[keyword].get('rank_values', {}).get('organic', {}).get('2', "---")
                org_rank3 = keyword_data[keyword].get('rank_values', {}).get('organic', {}).get('3', "---")
                
                # Determine status - a keyword is ranking if its ASIN appears in any position
                status = "Not Ranking"
                all_positions = [sp_rank1, sp_rank2, org_rank1, org_rank2, org_rank3]
                if asin in all_positions:
                    status = "Ranking"
                
                # Get organic rankings from rank_values
                org_rank1 = rank_values['organic'].get("1", "---")
                org_rank2 = rank_values['organic'].get("2", "---")
                org_rank3 = rank_values['organic'].get("3", "---")
                
                # Get SP Ad rankings from rank_values
                sp_rank1 = rank_values['sp_ad'].get("1", "---")
                sp_rank2 = rank_values['sp_ad'].get("2", "---")
                
                # Format and print the row
                print(row_format.format(
                    keyword,
                    sp_rank1,
                    sp_rank2,
                    org_rank1,
                    org_rank2,
                    org_rank3,
                    "N/A" if status == "Ranking" else asin
                ))
                print(header)
        
        # Prepare data for tabular report
        report_data = []
        headers = ["Keyword", "SP Ad Rank 1", "SP Ad Rank 2", "Organic Rank 1", 
                  "Organic Rank 2", "Organic Rank 3", "Missing ASINs"]
        
        for keyword, data in keyword_data.items():
            row = {
                "Keyword": keyword,
                "SP Ad Rank 1": [],
                "SP Ad Rank 2": [],
                "Organic Rank 1": [],
                "Organic Rank 2": [],
                "Organic Rank 3": [],
                "Missing ASINs": []
            }
            
            # Track which ASINs are found in any position
            found_asins = set()
            
            # Get all ranking ASINs for this keyword from rank_values
            current_rankings = data.get('rank_values', {})
            
            # Process SP Ad positions
            if 'sp_ad' in current_rankings:
                for pos, asin in current_rankings['sp_ad'].items():
                    if pos == "1":
                        row["SP Ad Rank 1"].append(asin)
                        if asin in asin_list:
                            found_asins.add(asin)
                    elif pos == "2":
                        row["SP Ad Rank 2"].append(asin)
                        if asin in asin_list:
                            found_asins.add(asin)
            
            # Process Organic positions
            if 'organic' in current_rankings:
                for pos, asin in current_rankings['organic'].items():
                    if pos == "1":
                        row["Organic Rank 1"].append(asin)
                        if asin in asin_list:
                            found_asins.add(asin)
                    elif pos == "2":
                        row["Organic Rank 2"].append(asin)
                        if asin in asin_list:
                            found_asins.add(asin)
                    elif pos == "3":
                        row["Organic Rank 3"].append(asin)
                        if asin in asin_list:
                            found_asins.add(asin)
            
            # Add missing ASINs
            row["Missing ASINs"] = [asin for asin in asin_list if asin not in found_asins]
            
            # Convert ASIN lists to strings with hyperlinks
            for col in headers[1:]:  # Skip Keyword column
                if col != "Missing ASINs":  # Handle ranking columns
                    if row[col]:
                        # Convert ASINs to hyperlinks
                        linked_asins = []
                        for asin in row[col]:
                            if asin in asin_list:
                                linked_asins.append(asin)  # Just store the ASIN
                            else:
                                linked_asins.append(f"(Competitor:  ) {asin}")  # Add competitor prefix
                        row[col] = "\n".join(linked_asins)
                    else:
                        row[col] = "No ASIN Ranking"  # Show more informative message
                else:  # Handle Missing ASINs column
                    if row[col]:
                        linked_asins = []
                        for asin in row[col]:
                            linked_asins.append(asin)  # Just store the ASIN
                        row[col] = "\n".join(linked_asins)
                    else:
                        row[col] = "All ASINs Ranking"  # Show more informative message
            
            report_data.append(row)
        
        # Sort report data by keywords
        report_data.sort(key=lambda x: x["Keyword"])
        
        # Generate report for keywords where no ASINs are ranking
        #print("\nKeywords with No Ranking ASINs Report:")
        #print("="*100)





        
        # Create the header for non-ranking report
        non_ranking_header = "+-----------------+------------+------------+------------------+------------------+------------------+------------------+"
        non_ranking_row_format = "| {:<15} | {:<10} | {:<10} | {:<16} | {:<16} | {:<16} | {:<16} |"
        
        # Print the header for non-ranking report
        print(non_ranking_header)
        print(non_ranking_row_format.format(
            "Keywords", "SP AD RANK 1", "SP AD RANK 2", "Organic Rank 1", 
            "Organic Rank 2", "Organic Rank 3", "MISSING ASIN"
        ))
        print("+==================+============+================================+================================+======================+")
        
        # Group data by keyword to check if all ASINs are not ranking
        keyword_groups = {}
        for row in report_data:
            keyword = row["Keyword"]
            if keyword not in keyword_groups:
                keyword_groups[keyword] = {
                    "keyword": keyword,
                    "sp_ad_1": "---",
                    "sp_ad_2": "---",
                    "organic_1": "---",
                    "organic_2": "---",
                    "organic_3": "---",
                    "missing_asins": []
                }
            
            # Check if any ASINs are ranking
            has_ranking = False
            for col in ["SP Ad Rank 1", "SP Ad Rank 2", "Organic Rank 1", "Organic Rank 2", "Organic Rank 3"]:
                if row[col] != "---":
                    has_ranking = True
                    break
            
            if not has_ranking:
                keyword_groups[keyword]["missing_asins"].extend([asin.split()[0] for asin in row["Missing ASINs"].split("\n") if asin != "---"])
        
        # Print keywords where no ASINs are ranking
        for keyword_data in keyword_groups.values():
            if len(keyword_data["missing_asins"]) == len(asin_list):  # All ASINs are missing/not ranking
                print(non_ranking_row_format.format(
                    keyword_data["keyword"],
                    keyword_data["sp_ad_1"],
                    keyword_data["sp_ad_2"],
                    keyword_data["organic_1"],
                    keyword_data["organic_2"],
                    keyword_data["organic_3"],
                    ", ".join(keyword_data["missing_asins"])
                ))
                print(non_ranking_header)
        
        # Create email content
        if report_data:
            # Convert dictionary rows to lists in the order of headers
            table_rows = [[row[col] for col in headers] for row in report_data]
            
            # Create HTML formatted email
            email_body = """
            <html>
            <head>
                <style>
                    body { font-family: Arial, sans-serif; }
                    h1 { color: #2c3e50; margin-bottom: 20px; }
                    .report-table {
                        border-collapse: collapse;
                        width: 100%;
                        margin-bottom: 20px;
                        box-shadow: 0 1px 3px rgba(0,0,0,0.2);
                    }
                    .report-table th {
                        background-color: #34495e;
                        color: white;
                        padding: 12px;
                        text-align: left;
                        font-weight: bold;
                    }
                    .report-table td {
                        padding: 10px;
                        border-bottom: 1px solid #ddd;
                    }
                    .report-table tr:nth-child(even) {
                        background-color: #f9f9f9;
                    }
                    .report-table tr:hover {
                        background-color: #f5f5f5;
                    }
                    .summary-box {
                        background-color: #f8f9fa;
                        border: 1px solid #dee2e6;
                        border-radius: 4px;
                        padding: 15px;
                        margin-top: 20px;
                    }
                    .stats-container {
                        display: grid;
                        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                        gap: 15px;
                        margin-top: 15px;
                    }
                    .stat-box {
                        background-color: white;
                        padding: 10px;
                        border-radius: 4px;
                        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    }
                    .missing {
                        color: #e74c3c;
                    }
                    .ranking, .ranking .asin-link {
                        color: #27ae60;  /* Green for listed ASINs */
                        text-decoration: none;
                    }
                    .competitor, .competitor .asin-link {
                        color: #e74c3c;  /* Red for competitor ASINs */
                        text-decoration: none;
                    }
                    .ranking .asin-link:hover,
                    .competitor .asin-link:hover {
                        text-decoration: underline;
                    }
                </style>
            </head>
            <body>
                <h1>ASIN Ranking Report</h1>
                <table class="report-table">
                    <thead>
                        <tr>
                            <th>Keywords</th>
                            <th>SP AD RANK 1</th>
                            <th>SP AD RANK 2</th>
                            <th>Organic Ranking 1</th>
                            <th>Organic Ranking 2</th>
                            <th>Organic Ranking 3</th>
                            <th>MISSING ASIN</th>
                        </tr>
                    </thead>
                    <tbody>
            """
            
            # Add table rows with formatted data
            for row in table_rows:
                email_body += "<tr>"
                for idx, cell in enumerate(row):
                    cell_content = cell
                    if idx > 0:  # All columns except Keyword
                        if cell in ["No ASIN Ranking", "All ASINs Ranking"]:
                            cell_content = f'<span class="missing">{cell}</span>'
                        else:
                            asins = cell.split("\n")
                            asin_links = []
                            for asin in asins:
                                if asin != "No ASIN Ranking" and asin != "All ASINs Ranking":
                                    if asin.startswith("(Competitor"):
                                        # Extract ASIN from competitor format
                                        asin_code = asin.split()[-1]  # Get ASIN after prefix
                                        amazon_url = f"https://amazon.in/dp/{asin_code}"
                                        asin_links.append(
                                            f'<span class="competitor" style="color: #e74c3c;">'
                                            f'<a class="asin-link" href="{amazon_url}" target="_blank" style="color: inherit; text-decoration: none;">{asin_code}</a>'
                                            f'</span>'
                                        )
                                    else:
                                        # Your ASIN
                                        amazon_url = f"https://amazon.in/dp/{asin}"
                                        asin_links.append(
                                            f'<span class="ranking" style="color: #27ae60;">'
                                            f'<a class="asin-link" href="{amazon_url}" target="_blank" style="color: inherit; text-decoration: none;">{asin}</a>'
                                            f'</span>'
                                        )
                            cell_content = "<br>".join(asin_links)
                    email_body += f"<td>{cell_content}</td>"
                email_body += "</tr>"
            
            # Add summary section with improved formatting
            email_body += """
                    </tbody>
                </table>
                <div class="summary-box">
                    <h2>Summary</h2>
                    <div class="stats-container">
            """
            
            # Add statistics in individual boxes
            email_body += f"""
                        <div class="stat-box">
                            <strong>Total Keywords Analyzed:</strong><br>
                            {len(report_data)}
                        </div>
                        <div class="stat-box">
                            <strong>Keywords with Missing ASINs:</strong><br>
                            {sum(1 for row in report_data if row["Missing ASINs"] != "---")}
                        </div>
            """
            
            # Add statistics for each position
            for pos in ["SP Ad Rank 1", "SP Ad Rank 2", "Organic Rank 1", "Organic Rank 2", "Organic Rank 3"]:
                keywords_with_pos = sum(1 for row in report_data if row[pos] != "---")
                email_body += f"""
                        <div class="stat-box">
                            <strong>Keywords with {pos}:</strong><br>
                            {keywords_with_pos}
                        </div>
                """
            
            email_body += """
                    </div>
                </div>
            </body>
            </html>
            """
            
            try:
                subject = f"AMAZON ASIN Ranking Report - {len(report_data)} Keywords Analyzed"
                # Set content_type parameter to "html" in send_email function
                if not send_email(subject, email_body, content_type="html"):
                    print("Warning: Failed to send ranking report email")
            except Exception as e:
                print(f"Error sending ranking report email: {str(e)}")
        
    except Exception as e:
        print(f"Error during ASIN checking: {str(e)}")
        

# Load environment variables
load_dotenv()

# Get configuration from environment variables
SIGNIN_URL = os.getenv('SIGNIN_URL') 
WEBSITE_URL = "https://app.sellermate.ai/liveads?wid=667147051a73f60d1f5787b2&aid=6671474f6b8eb6ed27529c98&sm=live-ads-main"
SELLERMATE_EMAIL = os.getenv('SELLERMATE_EMAIL')
SELLERMATE_PASSWORD = os.getenv('SELLERMATE_PASSWORD')

# Verify required environment variables
if not all([SIGNIN_URL, WEBSITE_URL, SELLERMATE_EMAIL, SELLERMATE_PASSWORD]):
    raise ValueError("Missing required environment variables. Please check your .env file.")
CHROME_PROFILE_PATH = os.getenv('CHROME_PROFILE_PATH', 'Default')
HEADLESS_MODE = os.getenv('HEADLESS_MODE', 'False').lower() == 'true'
WAIT_TIME = int(os.getenv('WAIT_TIME', 10))
MAX_RETRIES = int(os.getenv('MAX_RETRIES', 3))

def setup_driver():
    # Set up Chrome options
    chrome_options = Options()
    
    # Basic Chrome options for stability
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument('--disable-software-rasterizer')
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    # Try without user profile first
    try:
        # Create ChromeService with ChromeDriverManager
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.maximize_window()
        print("Chrome driver created successfully")
        return driver
    except Exception as initial_error:
        print(f"Initial Chrome driver creation failed: {initial_error}")
        
        try:
            # If first attempt failed, try with minimal options
            chrome_options = Options()
            chrome_options.add_argument('--no-sandbox')
            service = ChromeService(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            driver.maximize_window()
            print("Chrome driver created with minimal options")
            return driver
        except Exception as e:
            print(f"Error creating Chrome driver with minimal options: {e}")
            raise

def login_with_credentials(driver):
    try:
        if not SELLERMATE_EMAIL or not SELLERMATE_PASSWORD:
            raise ValueError("Sellermate credentials not found in .env file")
        
        print("Waiting for login form...")
        
        time.sleep(5)
        
        try:
            # First attempt: Try to find and fill email field
            print("Attempting to fill email...")
            email_script = f"""
                let emailInput = document.querySelector('input[type="email"]') || 
                               document.querySelector('input[name="email"]') ||
                               document.querySelector('#email') ||
                               Array.from(document.querySelectorAll('input')).find(el => el.placeholder && el.placeholder.toLowerCase().includes('email'));
                if (emailInput) {{
                    emailInput.value = '{SELLERMATE_EMAIL}';
                    emailInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    return true;
                }}
                return false;
            """
            email_filled = driver.execute_script(email_script)
            if not email_filled:
                raise Exception("Could not find email input field")
            
            time.sleep(2)
            
            
            print("Attempting to fill password...")
            password_script = f"""
                let passwordInput = document.querySelector('input[type="password"]') || 
                                  document.querySelector('input[name="password"]') ||
                                  document.querySelector('#password');
                if (passwordInput) {{
                    passwordInput.value = '{SELLERMATE_PASSWORD}';
                    passwordInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    return true;
                }}
                return false;
            """
            password_filled = driver.execute_script(password_script)
            if not password_filled:
                raise Exception("Could not find password input field")
            
            time.sleep(2)
            
            # Try to find and click submit button
            print("Attempting to find and click submit button...")
            submit_script = """
                let submitButton = document.querySelector('button[type="submit"]') ||
                                 Array.from(document.querySelectorAll('button')).find(el => 
                                     el.textContent.toLowerCase().includes('sign in') || 
                                     el.textContent.toLowerCase().includes('login')
                                 );
                if (submitButton) {
                    submitButton.click();
                    return true;
                }
                return false;
            """
            button_clicked = driver.execute_script(submit_script)
            if not button_clicked:
                raise Exception("Could not find submit button")
            
        except Exception as e:
            print(f"JavaScript injection failed: {str(e)}")
            # Fallback to traditional Selenium approach
            print("Trying fallback method...")
            
            # Fallback for email
            email_input = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type="email"], input[name="email"]'))
            )
            email_input.clear()
            email_input.send_keys(SELLERMATE_EMAIL)
            
            # Fallback for password
            password_input = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type="password"]'))
            )
            password_input.clear()
            password_input.send_keys(SELLERMATE_PASSWORD)
            
            # Fallback for submit button
            submit_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]'))
            )
            submit_button.click()
        
        # Wait for the login process to complete
        print("Waiting for login to complete...")
        time.sleep(5)  # Wait for login submission
        
        # Wait for any of several possible elements that indicate successful login
        max_wait = 30
        start_time = time.time()
        login_successful = False
        
        while time.time() - start_time < max_wait:
            try:
                # Check if we're redirected to dashboard or main page
                current_url = driver.current_url
                print(f"Current URL: {current_url}")
                
                if "/signin" not in current_url.lower():
                    login_successful = True
                    break
                
                time.sleep(2)
            except:
                time.sleep(2)
                continue
        
        if not login_successful:
            raise Exception("Login verification failed - still on login page")
            
        print("Successfully logged in with credentials")
        
    except Exception as e:
        print(f"Error during login: {e}")
        raise

def scrape_website(signin_url, target_url, search_button_selector):
    driver = None
    try:
        driver = setup_driver()
        # First navigate to the signin page
        print("Navigating to signin page...")
        driver.get(signin_url)
        print(f"Current URL before login: {driver.current_url}")
        
        # Perform direct login with credentials
        print("Attempting to login with credentials...")
        login_with_credentials(driver)
        
        # After successful login, navigate to target URL
        print(f"Navigating to target URL: {target_url}")
        driver.get(target_url)
        time.sleep(5)  # Initial wait for page load
        
        # Wait for the SaveAltIcon button and click it
        print("Looking for SaveAltIcon button...")
        try:
            # Wait for the button with SaveAltIcon to be present and clickable
            save_alt_button = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[aria-label="list"]'))
            )
            
            # Verify it's the right button by checking for the SaveAltIcon
            if save_alt_button.find_element(By.CSS_SELECTOR, 'svg[data-testid="SaveAltIcon"]'):
                print("Found SaveAltIcon button, attempting to click...")
                
                # Scroll the button into view
                driver.execute_script("arguments[0].scrollIntoView(true);", save_alt_button)
                time.sleep(2)
                
                # Try to click the button
                try:
                    save_alt_button.click()
                except:
                    driver.execute_script("arguments[0].click();", save_alt_button)
                
                print("Successfully clicked SaveAltIcon button")
                time.sleep(5)  # Wait for any actions after click
                
                # Now look for and click the list item button
                print("Looking for list item button...")
                try:
                    # Wait for any loading overlays to disappear
                    time.sleep(5)  # Give time for any animations to complete
                    
                    # Try multiple selectors to find the list item
                    selectors = [
                        '.MuiListItem-root.MuiListItem-button',
                        '.MuiListItem-button',
                        '[role="button"].MuiListItem-root',
                        '.css-bpwq77',  # The specific class
                        '//div[contains(@class, "MuiListItem-root") and contains(@class, "MuiListItem-button")]'  # XPath
                    ]
                    
                    list_item = None
                    for selector in selectors:
                        try:
                            if selector.startswith('//'):
                                # XPath selector
                                list_item = WebDriverWait(driver, 10).until(
                                    EC.presence_of_element_located((By.XPATH, selector))
                                )
                            else:
                                # CSS selector
                                list_item = WebDriverWait(driver, 10).until(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                                )
                            if list_item:
                                print(f"Found list item with selector: {selector}")
                                break
                        except:
                            continue
                    
                    if not list_item:
                        raise Exception("Could not find list item with any selector")
                    
                    # Ensure element is clickable
                    time.sleep(2)  # Small pause to ensure element is fully loaded
                    
                    # Scroll the list item into view with offset
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", list_item)
                    time.sleep(2)
                    
                    # Try to click using multiple methods
                    print("Attempting to click list item...")
                    click_success = False
                    
                    # Method 1: Direct click
                    try:
                        list_item.click()
                        click_success = True
                        print("Direct click successful")
                    except Exception as e:
                        print(f"Direct click failed: {str(e)}")
                    
                    # Method 2: JavaScript click
                    if not click_success:
                        try:
                            driver.execute_script("arguments[0].click();", list_item)
                            click_success = True
                            print("JavaScript click successful")
                        except Exception as e:
                            print(f"JavaScript click failed: {str(e)}")
                    
                    # Method 3: Action chains
                    if not click_success:
                        try:
                            from selenium.webdriver.common.action_chains import ActionChains
                            actions = ActionChains(driver)
                            actions.move_to_element(list_item).click().perform()
                            click_success = True
                            print("Action chains click successful")
                        except Exception as e:
                            print(f"Action chains click failed: {str(e)}")
                    
                    if not click_success:
                        raise Exception("All click methods failed")
                    print("Successfully clicked list item button")
                    time.sleep(5)  # Wait for any actions after click
                    
                    # Now look for and click the select all checkbox
                    print("Looking for select all checkbox...")
                    try:
                        # Wait for the checkbox to be present and clickable
                        select_all_checkbox = WebDriverWait(driver, 20).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, 
                                'input.PrivateSwitchBase-input.css-1m9pwf3[aria-label="Select all rows"]'))
                        )
                        
                        # Since the input might be hidden, find its parent label/wrapper
                        checkbox_wrapper = select_all_checkbox.find_element(By.XPATH, "./..")
                        
                        # Scroll the checkbox into view
                        driver.execute_script("arguments[0].scrollIntoView(true);", checkbox_wrapper)
                        time.sleep(2)
                        
                        # Try to click using multiple methods
                        print("Attempting to click select all checkbox...")
                        
                        def try_click_methods():
                            # Try clicking the wrapper first
                            try:
                                checkbox_wrapper.click()
                                return True
                            except:
                                print("Direct click failed, trying JavaScript...")
                            
                            # Try JavaScript click on wrapper
                            try:
                                driver.execute_script("arguments[0].click();", checkbox_wrapper)
                                return True
                            except:
                                print("JavaScript click failed, trying checkbox state change...")
                            
                            # As a last resort, try to set the checkbox checked state directly
                            try:
                                driver.execute_script("""
                                    arguments[0].checked = true;
                                    arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
                                """, select_all_checkbox)
                                return True
                            except:
                                print("All click methods failed")
                                return False
                        
                        if not try_click_methods():
                            raise Exception("Could not click checkbox with any method")
                        
                        print("Successfully clicked select all checkbox")
                        time.sleep(3)  # Wait for any actions after click
                        
                        # Now look for and click the secondary button
                        print("Looking for search button...")
                        try:
                            # Wait for the button to be present and clickable
                            secondary_button = WebDriverWait(driver, 20).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, 
                                    'button.MuiButton-containedSecondary.css-110n6hv'))
                            )
                            
                            # Scroll the button into view
                            driver.execute_script("arguments[0].scrollIntoView(true);", secondary_button)
                            time.sleep(2)
                            
                            # Try to click using multiple methods
                            print("Attempting to click search button...")
                            try:
                                secondary_button.click()
                            except:
                                print("Direct click failed, trying JavaScript...")
                                try:
                                    driver.execute_script("arguments[0].click();", secondary_button)
                                except:
                                    print("JavaScript click failed")
                                    raise
                            
                            print("Successfully clicked search button")
                            print("Waiting for search operation to complete...")
                            
                            # First wait for any loading indicators to appear and disappear
                            try:
                                # Wait for potential loading indicators
                                loading_selectors = [
                                    '.MuiCircularProgress-root',  # Common Material-UI loading spinner
                                    '[role="progressbar"]',      # Generic progress indicator
                                    '.MuiLinearProgress-root'    # Material-UI linear progress
                                ]
                                
                                # Wait up to 30 seconds for loading to start
                                for selector in loading_selectors:
                                    try:
                                        WebDriverWait(driver, 30).until(
                                            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                                        )
                                        print(f"Loading indicator found: {selector}")
                                        # If found, wait for it to disappear
                                        WebDriverWait(driver, 300).until(
                                            EC.invisibility_of_element_located((By.CSS_SELECTOR, selector))
                                        )
                                        print("Loading completed")
                                        break
                                    except:
                                        continue
                                
                                # Additional wait for data to stabilize
                                time.sleep(5)
                                
                                # Wait for data grid to be present and contain rows
                                print("Checking for data grid...")
                                WebDriverWait(driver, 30).until(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, '.MuiDataGrid-root'))
                                )
                                
                                # Wait for at least one row to appear
                                WebDriverWait(driver, 30).until(
                                    lambda d: len(d.find_elements(By.CSS_SELECTOR, '.MuiDataGrid-row')) > 0
                                )
                                
                                print("Data loaded successfully")
                                
                            except Exception as e:
                                print(f"Warning: Issue while waiting for data to load: {str(e)}")
                                print("Continuing with available data...")

                            # After search button click, set the rows per page
                            try:
                                print("Attempting to set rows per page...")
                                # Wait for the native input element
                                native_input = WebDriverWait(driver, 20).until(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, '.MuiSelect-nativeInput'))
                                )
                                
                                # Use JavaScript to directly set the value and trigger change events
                                set_value_script = """
                                    // Get the native input and its parent select element
                                    const input = arguments[0];
                                    const select = input.closest('.MuiTablePagination-input');
                                    
                                    // Set the value on the native input
                                    input.value = '100';
                                    
                                    // Create and dispatch events
                                    const inputEvent = new Event('input', { bubbles: true });
                                    const changeEvent = new Event('change', { bubbles: true });
                                    
                                    // Dispatch events
                                    input.dispatchEvent(inputEvent);
                                    input.dispatchEvent(changeEvent);
                                    
                                    // Update the select display value
                                    if (select) {
                                        const display = select.querySelector('.MuiSelect-select');
                                        if (display) {
                                            display.textContent = '100';
                                        }
                                    }
                                    
                                    return true;
                                """
                                
                                success = driver.execute_script(set_value_script, native_input)
                                if success:
                                    print("Successfully updated rows per page value")
                                    
                                # Additional click to ensure the change is registered
                                try:
                                    display_element = driver.find_element(By.CSS_SELECTOR, '.MuiSelect-select')
                                    driver.execute_script("arguments[0].click();", display_element)
                                    time.sleep(1)
                                    driver.execute_script("arguments[0].click();", display_element)  # Click again to close
                                except Exception as e:
                                    print(f"Warning: Could not perform confirmation clicks: {str(e)}")
                                
                                # Wait for potential page refresh
                                time.sleep(5)
                                
                                # Verify the change
                                try:
                                    # Check both the native input and display value
                                    native_value = native_input.get_attribute('value')
                                    display_element = driver.find_element(By.CSS_SELECTOR, '.MuiSelect-select')
                                    display_value = display_element.text.strip()
                                    
                                    print(f"Native input value: {native_value}")
                                    print(f"Display value: {display_value}")
                                    
                                    if native_value != "100" or display_value != "100":
                                        print("Warning: Rows per page value did not update as expected")
                                        # Try one more time with a different approach if needed
                                        driver.execute_script("""
                                            const select = document.querySelector('.MuiTablePagination-select');
                                            if (select) {
                                                select.innerText = '100';
                                                select.dispatchEvent(new Event('change', { bubbles: true }));
                                            }
                                        """)
                                except Exception as e:
                                    print(f"Could not verify rows per page value: {str(e)}")
                                
                            except Exception as e:
                                print(f"Warning: Could not set rows per page: {str(e)}")
                            
                            print("Checking if page is fully loaded...")
                            try:
                                WebDriverWait(driver, 20).until(
                                    EC.presence_of_element_located((By.CSS_SELECTOR, '.MuiDataGrid-root'))
                                )
                                print("Grid is loaded, proceeding with ASIN verification...")
                            except Exception as e:
                                print("Warning: Grid loading check timed out, but proceeding anyway...")
                            
                           
                            print("Starting ASIN verification...")
                            
                            
                            asin_list = [
                                "B0FDLB7BQZ",  
                                "B0FFM8M9B5",
                                "B0FFMQB3KL",
                                
                            ]
                            
                            # Perform the ASIN check
                            check_asins(driver, asin_list)
                            print("ASIN verification completed")
                            
                            print("Process completed successfully")
                            return  
                            
                        except Exception as e:
                            print(f"Error clicking secondary button: {str(e)}")
                            with open("secondary_button_page_source.html", "w", encoding="utf-8") as f:
                                f.write(driver.page_source)
                            raise Exception(f"Failed to click secondary button: {str(e)}")
                        
                    except Exception as e:
                        print(f"Error with select all checkbox: {str(e)}")
                        
                        with open("checkbox_page_source.html", "w", encoding="utf-8") as f:
                            f.write(driver.page_source)
                        raise Exception(f"Failed to handle checkbox: {str(e)}")
                    
                except Exception as e:
                    print(f"Error clicking list item: {str(e)}")
                    
                    with open("list_item_page_source.html", "w", encoding="utf-8") as f:
                        f.write(driver.page_source)
                    raise Exception(f"Failed to click list item: {str(e)}")
                
            else:
                raise Exception("Found button but it doesn't contain SaveAltIcon")
                
        except Exception as e:
            print(f"Error clicking SaveAltIcon: {str(e)}")
            with open("page_source.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            raise
        
        
    except Exception as e:
        print(f"An error occurred: {e}")
    
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    if not WEBSITE_URL:
        print("Error: Please set the WEBSITE_URL in the .env file")
        exit(1)
    
    
        
    search_button_selector = ".MuiButton-containedSecondary.css-110n6hv"  
    
    
    for attempt in range(MAX_RETRIES):
        try:
            scrape_website(SIGNIN_URL, WEBSITE_URL, search_button_selector)
            break
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                print(f"Attempt {attempt + 1} failed: {e}")
                print(f"Retrying in {WAIT_TIME} seconds...")
                time.sleep(WAIT_TIME)
            else:
                print(f"All {MAX_RETRIES} attempts failed. Please check your configuration and try again.")
                raise
