import os
import sys
import time
import requests
import random
import smtplib
import logging
from email.message import EmailMessage
from google import genai
from dotenv import load_dotenv

# Set up logging to write to agent_log.txt
logging.basicConfig(
    filename='agent_log.txt',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

load_dotenv()

# Fail-Fast check for Environment Variables
required_env_vars = ["GOOGLE_API_KEY", "EMAIL_USER", "EMAIL_APP_PASSWORD"]
missing_vars = [var for var in required_env_vars if not os.getenv(var)]

if missing_vars:
    error_msg = f"Critical Error: Missing required environment variables: {', '.join(missing_vars)}"
    logging.error(error_msg)
    sys.exit(error_msg)

API_KEY = os.getenv("GOOGLE_API_KEY")
SENDER_EMAIL = os.getenv("EMAIL_USER") 
SENDER_PASSWORD = os.getenv("EMAIL_APP_PASSWORD") 
RECIPIENT_EMAIL = os.getenv("EMAIL_USER") 

client = genai.Client(api_key=API_KEY)

def fetch_with_retry(url, max_retries=3, delay=5):
    """Fetches URL with automatic retries and explicit checks for HTTP errors."""
    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=15)
            response.raise_for_status() # Raises HTTPError for bad responses (4xx or 5xx)
            return response
        except requests.exceptions.RequestException as e:
            logging.warning(f"Attempt {attempt + 1}/{max_retries} failed for {url}: {e}")
            if attempt < max_retries - 1:
                time.sleep(delay)
            else:
                logging.error(f"All {max_retries} attempts failed for {url}.")
                raise

def get_pro_data():
    try:
        # 1. Swell Breakdown (Spectral - Station 46222)
        buoy_url = "https://www.ndbc.noaa.gov/data/realtime2/46222.spec"
        buoy_response = fetch_with_retry(buoy_url)
        swells_raw = "\n".join(buoy_response.text.splitlines()[:5])
        
        # 2. Tide Peaks (Newport Station 9410580)
        tide_url = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?"
                   "date=today&station=9410580&product=predictions&datum=MLLW&"
                   "time_zone=lst_ldt&units=english&interval=hilo&format=json")
        tide_response = fetch_with_retry(tide_url)
        tide_json = tide_response.json()
        tides = "\n".join([f"{t['t']} ({t['v']}ft {t['type']})" for t in tide_json.get('predictions', [])])
        
        return f"RAW_DATA_METERS:\n{swells_raw}\n\nTIDE_PEAKS:\n{tides}"
    except Exception as e:
        logging.error(f"Failed to fetch NOAA data: {e}")
        return None

def send_email(content):
    msg = EmailMessage()
    msg.set_content(content)
    msg['Subject'] = "Your 6:00 AM Orange County Diving Report"
    msg['From'] = SENDER_EMAIL
    msg['To'] = RECIPIENT_EMAIL
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            smtp.send_message(msg)
        logging.info("Email sent successfully.")
    except Exception as e:
        logging.error(f"Email failed: {e}")

def generate_report_with_retry(system_prompt, contents, max_retries=3, delay=5):
    """Calls Gemini API with automatic retries."""
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash-lite',
                config={'system_instruction': system_prompt},
                contents=contents
            )
            return response.text
        except Exception as e:
            logging.warning(f"AI API generation attempt {attempt + 1}/{max_retries} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(delay)
            else:
                logging.error(f"All {max_retries} attempts failed for AI generation.")
                raise

def run_automated_report():
    raw_context = get_pro_data()

    if raw_context is None:
        logging.error("Could not retrieve necessary data. Exiting without generating report.")
        return

    quotes = [
        "The sea, once it casts its spell, holds one in its net of wonder forever. — Jacques Cousteau",
        "He who would search for pearls must dive below. — John Dryden",
        "The best way to observe a fish is to become a fish. — Jacques Cousteau"
    ]

    system_prompt = (
        "You are 'Bob's Dive Advisor'. Generate an Orange County diving report.\n\n"
        "CRITICAL MATH: The input data is in METERS. You MUST multiply all heights by 3.28 to get FEET.\n"
        "Example: 0.7m should be reported as 2.3ft.\n\n"
        "1. Title: **Here is your Orange County diving report.**\n"
        "2. **Wave Height**: List Primary, Secondary, and Tertiary swells in FEET. Include Period (s) and Heading (degrees).\n"
        "Include 'Total Significant Wave Height' and 'Aggregate Swell Direction'.\n"
        "3. **Wind**: Concise 1-sentence summary.\n"
        "4. **Surge**: Concise prediction (3 sentences max).\n"
        "5. **Tides**: List High and Low tide peaks for today.\n"
        "6. **Conclusion**: Best time to dive today.\n\n"
        "Sign off: Regards, Bob's Dive Advisor. One nautical quote only."
    )

    contents = f"Data:\n{raw_context}\n\nQuotes:\n{quotes}"

    try:
        report_text = generate_report_with_retry(system_prompt, contents)
        logging.info("Report successfully generated by AI.")
        send_email(report_text)
    except Exception as e:
        logging.error(f"Failed to generate report: {e}")

if __name__ == "__main__":
    run_automated_report()
