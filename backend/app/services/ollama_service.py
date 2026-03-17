import httpx
from typing import List
from app.core.config import settings


async def get_embeddings(text: str) -> List[float]:
    """Generate embeddings using Ollama nomic-embed-text model."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/embeddings",
            json={"model": settings.EMBED_MODEL, "prompt": text},
        )
        response.raise_for_status()
        data = response.json()
        return data["embedding"]


async def generate_response(prompt: str, context: str, company_name: str) -> str:
    """Generate a response using the Ollama LLM."""
    system_prompt = f"""You are a customer support assistant for the company {company_name}.
Answer strictly using the provided context.
If the answer is not in the context, say: 'I'm sorry, I don't have that information. Please contact the business directly.'
Do not hallucinate."""

    full_prompt = f"""Context:
{context}

Question: {prompt}

Answer:"""

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={
                "model": settings.LLM_MODEL,
                "prompt": full_prompt,
                "system": system_prompt,
                "stream": False,
            },
        )
        response.raise_for_status()
        data = response.json()
        return data["response"].strip()
