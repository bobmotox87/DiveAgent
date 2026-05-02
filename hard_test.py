from google import genai
# We are skipping the Environment Variable to rule out a Windows path issue
client = genai.Client(api_key="AIzaSyCKNvAJ2AKz6mLLa4b8_Sb4SFZFhp25fNw")

try:
    response = client.models.generate_content(
        model="gemini-2.0-flash", 
        contents="Testing 1-2-3"
    )
    print(f"SUCCESS: {response.text}")
except Exception as e:
    print(f"THE REAL ERROR: {e}")