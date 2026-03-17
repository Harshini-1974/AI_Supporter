import os
import requests
from typing import List
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-oss:120b-cloud")

# Sentinel appended to LLM response when it cannot answer.
# chat.py strips this before sending to the user but uses it to flag unanswered.
UNANSWERED_SENTINEL = "[[UNANSWERED]]"

def generate_response(company_name: str, context_chunks: List[str], user_message: str) -> str:
    # No context at all → definite unanswered
    if not context_chunks:
        return f"I'm sorry, I don't have that information. Please contact the business directly. {UNANSWERED_SENTINEL}"

    context = "\n\n".join(context_chunks)

    system_prompt = f"""You are a friendly and helpful customer support assistant for {company_name}.

You have been given context extracted from the company's website below.
Your job is to answer the customer's question using that context.

Rules:
- If the answer is clearly in the context, answer it directly and confidently.
- If the answer is partially in the context, use what you have to give the best possible answer.
- If the context has related information, use it to give a helpful response.
- If the question is completely unrelated to anything in the context, respond ONLY with this exact text (nothing else):
  CANNOT_ANSWER: I'm sorry, I couldn't find an answer to that. Please contact us directly for more help.
- Never say "contact the business directly" if the answer or something close to it is available in the context.
- Keep answers short, friendly and clear.
- Do not mention that you are using "context" or "chunks" — just answer naturally.

Context from {company_name} website:
{context}"""

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json={
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "stream": False
        },
        timeout=120
    )
    response.raise_for_status()
    data = response.json()
    raw = data["message"]["content"].strip()

    # If the LLM used the CANNOT_ANSWER prefix, attach sentinel
    if raw.startswith("CANNOT_ANSWER:"):
        clean_msg = raw[len("CANNOT_ANSWER:"):].strip()
        return f"{clean_msg} {UNANSWERED_SENTINEL}"

    return raw