
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = os.getenv("GEMINI_MODEL")

try:
    response = client.models.generate_content(
        model=model,
        contents="Create a simple 3-point agenda for a 30-minute software development team meeting."
    )

    print("\nGemini connection successful!")
    print("\nGenerated agenda:")
    print(response.text)

except Exception as e:
    print("Gemini API error:", e)

finally:
    client.close()
