import json

from dotenv import load_dotenv
from google import genai
from groq import Groq

load_dotenv()

gemini = genai.Client()

with open("configs/baseline.json") as f:
    config = json.load(f)
print("config loaded", config["run_name"])
print("llamaindex imported ok")

vector = (
    gemini.models.embed_content(model=config["embed_model"], contents="hello")
    .embeddings[0]
    .values
)
print("gemini embdedding ok length:", len(vector))

groq = Groq()

reply = groq.chat.completions.create(
    model=config["chat_model"],
    messages=[{"role": "user", "content": "say hi in 3 words"}],
    temperature=0,
)
print("groq ok", reply.choices[0].message.content)
