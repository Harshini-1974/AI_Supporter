from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatMessage, ChatResponse
from app.core.database import get_db
from app.services.vector_store import query_documents
from app.services.ollama_service import generate_response
from bson import ObjectId

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse)
async def chat(payload: ChatMessage):
    db = get_db()

    # Validate business exists
    try:
        business = await db.businesses.find_one({"_id": ObjectId(payload.business_id)})
    except Exception:
        raise HTTPException(status_code=404, detail="Business not found")

    if not business:
        raise HTTPException(status_code=404, detail="Business not found")

    if not business.get("trained", False):
        raise HTTPException(status_code=400, detail="This chatbot has not been trained yet")

    company_name = business["company_name"]

    # Retrieve relevant context from vector store
    relevant_chunks = await query_documents(payload.business_id, payload.message)

    if not relevant_chunks:
        return ChatResponse(
            response="I'm sorry, I don't have that information. Please contact the business directly."
        )

    context = "\n\n".join(relevant_chunks)

    # Generate response using LLM
    try:
        response = await generate_response(payload.message, context, company_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate response: {str(e)}")

    return ChatResponse(response=response)
