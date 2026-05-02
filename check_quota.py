import os
from google import genai
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
try:
    response = client.models.generate_content(model="gemini-2.0-flash", contents="Is the water clear?")
    print(f"API SUCCESS: {response.text}")
except Exception as e:
    print(f"API STILL BLOCKED: {e}")