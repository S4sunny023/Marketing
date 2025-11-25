import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import sys


if not load_dotenv():
    print("Warning: .env file not found. Will try to use system environment variables.")

def check_email_config():
    """Check and verify email configuration"""
    sender_email = os.getenv('GMAIL_EMAIL', '').strip()
    sender_password = os.getenv('GMAIL_APP_PASSWORD', '').strip()
    recipient_email = os.getenv('RECIPIENT_EMAIL', '').strip()
    
    missing_vars = []
    if not sender_email:
        missing_vars.append('GMAIL_EMAIL')
    if not sender_password:
        missing_vars.append('GMAIL_APP_PASSWORD')
    if not recipient_email:
        missing_vars.append('RECIPIENT_EMAIL')
    
    if missing_vars:
        error_msg = (
            f"Missing required email configuration variables: {', '.join(missing_vars)}\n"
            
        )
        return False, error_msg
    
    return True, (sender_email, sender_password, recipient_email)

def send_email(subject: str, body: str, content_type: str = "plain", is_html: bool = False) -> bool:
    
    config_ok, result = check_email_config()
    if not config_ok:
        print(f"Email Configuration Error: {result}", file=sys.stderr)
        return False
    
    sender_email, sender_password, recipient_email = result
    
    # Safely encode subject to handle special characters
    try:
        subject = subject.encode('utf-8', errors='replace').decode('utf-8')
    except:
        pass
    
    # Create message
    if is_html:
        message = MIMEMultipart("alternative")
        message["From"] = str(sender_email)
        message["To"] = str(recipient_email)
        message["Subject"] = str(subject)
        
        # Attach both plain text and HTML versions
        part1 = MIMEText(body, "plain", _charset='utf-8')
        part2 = MIMEText(body, "html", _charset='utf-8')
        message.attach(part1)
        message.attach(part2)
    else:
        message = MIMEMultipart("alternative")
        message["From"] = str(sender_email)
        message["To"] = str(recipient_email)
        message["Subject"] = str(subject)
        message.attach(MIMEText(body, content_type, _charset='utf-8'))
    
   
    if len(str(sender_password)) != 16:
        print("\npassword incorrect:")
    
  
    try:
        
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            try:
                server.login(sender_email, sender_password)
            except smtplib.SMTPAuthenticationError as auth_error:
                print("\nGmail authentication failed. Please verify:")
                
                return False
            server.send_message(message)
        print(f"Email sent successfully to {recipient_email}")
        return True
    except ConnectionRefusedError:
        print("Connection refused. Please check your internet connection.")
        return False
    except Exception as e:
        print(f"Failed to send email: {str(e)}")
        if "SSL: WRONG_VERSION_NUMBER" in str(e):
            print("\nSSL Error: Using direct SSL connection on port 465.")
        return False
