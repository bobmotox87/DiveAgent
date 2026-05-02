import os
import requests
import random
import smtplib
from email.message import EmailMessage
from google import genai
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY")
SENDER_EMAIL = os.getenv("EMAIL_USER") 
SENDER_PASSWORD = os.getenv("EMAIL_APP_PASSWORD") 
RECIPIENT_EMAIL = os.getenv("EMAIL_USER") 

client = genai.Client(api_key=API_KEY)

def get_pro_data():
    try:
        # 1. Swell Breakdown (Spectral - Station 46222)
        buoy_url = "https://www.ndbc.noaa.gov/data/realtime2/46222.spec"
        swells_raw = "\n".join(requests.get(buoy_url, timeout=10).text.splitlines()[:5])
        
        # 2. Tide Peaks (Newport Station 9410580)
        tide_url = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?"
                   "date=today&station=9410580&product=predictions&datum=MLLW&"
                   "time_zone=lst_ldt&units=english&interval=hilo&format=json")
        tide_json = requests.get(tide_url, timeout=10).json()
        tides = "\n".join([f"{t['t']} ({t['v']}ft {t['type']})" for t in tide_json.get('predictions', [])])
        
        return f"RAW_DATA_METERS:\n{swells_raw}\n\nTIDE_PEAKS:\n{tides}"
    except Exception as e:
        return f"Data Error: {e}"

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
        print("Email sent successfully.")
    except Exception as e:
        print(f"Email failed: {e}")

def run_automated_report():
    raw_context = get_pro_data()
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

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            config={'system_instruction': system_prompt},
            contents=f"Data:\n{raw_context}\n\nQuotes:\n{quotes}"
        )
        send_email(response.text)
        print(response.text)
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    run_automated_report()