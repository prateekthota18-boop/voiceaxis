"""Quick test to diagnose Groq API connection."""
from config import GROQ_API_KEY
from groq import Groq
import traceback

print(f"API Key starts with: {GROQ_API_KEY[:10]}...")
print(f"API Key length: {len(GROQ_API_KEY)}")

try:
    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": "Say hello in one word"}],
        model="llama-3.3-70b-versatile",
        max_tokens=10,
    )
    print(f"SUCCESS: {response.choices[0].message.content}")
except Exception as e:
    print(f"FAILED: {type(e).__name__}: {e}")
    traceback.print_exc()
