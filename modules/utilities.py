import re
import os
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def extract_flare_info(discussion_text):
    flare_pattern = r"([CMX])([0-9]+\.?[0-9]*)"
    matches = re.findall(flare_pattern, discussion_text.upper())
    
    if not matches:
        return 0, "None"
    
    flare_count = len(matches)
    
    # Convert flares to comparable values
    flare_values = []
    for class_letter, magnitude in matches:
        # X-class = 1000+, M-class = 100+, C-class = 10+
        if class_letter == 'X':
            value = 1000 + float(magnitude)
        elif class_letter == 'M':
            value = 100 + float(magnitude)
        elif class_letter == 'C':
            value = 10 + float(magnitude)
        flare_values.append((value, f"{class_letter}{magnitude}"))
    
    # Find highest flare
    highest_value, highest_class = max(flare_values, key=lambda x: x[0])
    
    return flare_count, highest_class

def write_to_obsidian(report):
    """Write the generated report to the Obsidian vault."""
    vault_path = os.getenv('OBSIDIAN_VAULT_PATH')
    if not vault_path:
        raise ValueError("OBSIDIAN_VAULT_PATH not set in environment variables")
    
    # Create filename with current date
    timestamp = datetime.now().strftime("%Y-%m-%d")
    filename = f"space-weather-{timestamp}.md"
    filepath = os.path.join(vault_path, filename)
    
    # Ensure directory exists
    os.makedirs(vault_path, exist_ok=True)
    
    # Write the report
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Report written to: {filepath}")

def notify_failure(error_message):
    """Send email notification when the script fails."""
    sender_email = os.getenv('EMAIL_SENDER')
    sender_password = os.getenv('EMAIL_PASSWORD')
    receiver_email = os.getenv('EMAIL_RECEIVER')
    smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    smtp_port = int(os.getenv('SMTP_PORT', '587'))
    
    if not all([sender_email, sender_password, receiver_email]):
        print("Email configuration not complete. Skipping email notification.")
        print(f"Error: {error_message}")
        return
    
    # Create message
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = 'Space Weather Report Script Failed'
    
    body = f"""
    The Space Weather Report script failed with the following error:
    
    {error_message}
    
    Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    """
    
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        # Send email
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        print("Failure notification sent via email")
    except Exception as e:
        print(f"Failed to send email notification: {str(e)}")
        print(f"Original error: {error_message}")