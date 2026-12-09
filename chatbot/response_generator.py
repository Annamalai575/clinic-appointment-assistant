import os
from dotenv import load_dotenv
load_dotenv()

class ResponseGenerator:
    """Optional LLM phrasing. Transactional facts must be supplied by Python services."""
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def generate(self, user_text, grounded_answer):
        if not self.api_key:
            return grounded_answer
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                temperature=0.2,
                messages=[
                    {"role":"system","content":
                     "You are a polite clinic administrative assistant. Rewrite the supplied answer clearly. "
                     "Use ONLY the supplied facts. Never invent availability, medical advice, or transaction results. "
                     "Do not claim any operation occurred unless the supplied answer explicitly says it did."},
                    {"role":"user","content":f"Patient message: {user_text}\nVerified information: {grounded_answer}"}
                ]
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return grounded_answer
