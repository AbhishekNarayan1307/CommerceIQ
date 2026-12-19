
import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv(".env")

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL")

if not api_key or not model:
    raise ValueError("Groq configuration is missing")

client = Groq(api_key=api_key)

response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "user",
            "content": "Explain RAG in three simple points."
        }
    ]
)

print("Model:", model)
print(response.choices[0].message.content)
