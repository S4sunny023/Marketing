import os
from datetime import datetime, timedelta
import json

class ErrorLogger:
    def __init__(self, log_dir="error_logs"):
        """
        Initialize ErrorLogger with a directory for storing error logs
        
        Args:
            log_dir: Directory path for storing error logs
        """
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
    def save_error_context(self, driver, error_type, error_message, extra_data=None):
        """
        Save error context including page source, screenshot, and error details
        
        Args:
            driver: WebDriver instance
            error_type: Type/category of the error
            error_message: Detailed error message
            extra_data: Optional dictionary of additional data to log
        """
        try:
            # Create timestamped directory for this error
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            error_dir = os.path.join(self.log_dir, f"{error_type.replace(' ', '_')}_{timestamp}")
            os.makedirs(error_dir, exist_ok=True)
            
            # Save page source
            try:
                with open(os.path.join(error_dir, "page_source.html"), "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
            except Exception as e:
                print(f"Failed to save page source: {e}")
            
            # Take screenshot
            try:
                driver.save_screenshot(os.path.join(error_dir, "error_screenshot.png"))
            except Exception as e:
                print(f"Failed to save screenshot: {e}")
            
            # Save error details
            error_info = {
                "timestamp": timestamp,
                "error_type": error_type,
                "error_message": error_message,
                "url": driver.current_url,
                "extra_data": extra_data or {}
            }
            
            with open(os.path.join(error_dir, "error_info.json"), "w") as f:
                json.dump(error_info, f, indent=2)
                
        except Exception as e:
            print(f"Error saving error context: {e}")
    
    def cleanup_old_logs(self, days=7):
        """
        Remove error logs older than specified number of days
        
        Args:
            days: Number of days to keep logs for
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            for item in os.listdir(self.log_dir):
                item_path = os.path.join(self.log_dir, item)
                if os.path.isdir(item_path):
                    try:
                        # Extract timestamp from directory name
                        timestamp_str = item.split("_")[-1]  # Format: YYYYMMDD-HHMMSS
                        item_date = datetime.strptime(timestamp_str, "%Y%m%d-%H%M%S")
                        
                        if item_date < cutoff_date:
                            # Remove old directory and its contents
                            for root, dirs, files in os.walk(item_path, topdown=False):
                                for name in files:
                                    os.remove(os.path.join(root, name))
                                for name in dirs:
                                    os.rmdir(os.path.join(root, name))
                            os.rmdir(item_path)
                            
                    except (ValueError, OSError) as e:
                        print(f"Error processing directory {item}: {e}")
                        continue
                        
        except Exception as e:
            print(f"Error during log cleanup: {e}")