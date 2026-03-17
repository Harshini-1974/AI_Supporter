from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from app.models.schemas import BusinessCreate, BusinessOut
from app.core.database import get_db
from app.core.security import get_current_user
from app.services.document_service import process_file
from app.services.vector_store import add_documents
from bson import ObjectId
from typing import List

router = APIRouter(prefix="/api/business", tags=["business"])


@router.post("/", response_model=BusinessOut)
async def create_business(data: BusinessCreate, current_user: dict = Depends(get_current_user)):
    db = get_db()
    owner_id = str(current_user["_id"])

    # Check if business already exists for this user
    existing = await db.businesses.find_one({"owner_id": owner_id})
    if existing:
        return BusinessOut(
            id=str(existing["_id"]),
            company_name=existing["company_name"],
            owner_id=owner_id,
            trained=existing.get("trained", False),
        )

    business = {
        "company_name": data.company_name,
        "owner_id": owner_id,
        "trained": False,
    }
    result = await db.businesses.insert_one(business)
    return BusinessOut(
        id=str(result.inserted_id),
        company_name=data.company_name,
        owner_id=owner_id,
        trained=False,
    )


@router.get("/me", response_model=BusinessOut)
async def get_my_business(current_user: dict = Depends(get_current_user)):
    db = get_db()
    owner_id = str(current_user["_id"])
    business = await db.businesses.find_one({"owner_id": owner_id})
    if not business:
        raise HTTPException(status_code=404, detail="No business found")
    return BusinessOut(
        id=str(business["_id"]),
        company_name=business["company_name"],
        owner_id=owner_id,
        trained=business.get("trained", False),
    )


@router.post("/train")
async def train_chatbot(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    db = get_db()
    owner_id = str(current_user["_id"])

    # Get the business
    business = await db.businesses.find_one({"owner_id": owner_id})
    if not business:
        raise HTTPException(status_code=404, detail="Create a business profile first")

    business_id = str(business["_id"])

    # Validate file type
    if not (file.filename.endswith(".pdf") or file.filename.endswith(".txt")):
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported")

    # Read and process file
    content = await file.read()
    try:
        chunks = process_file(file.filename, content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not chunks:
        raise HTTPException(status_code=400, detail="No text could be extracted from the file")

    # Store in vector DB
    try:
        num_chunks = await add_documents(business_id, chunks)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to index documents: {str(e)}")

    # Mark as trained
    await db.businesses.update_one({"_id": business["_id"]}, {"$set": {"trained": True}})

    return {
        "message": f"Successfully indexed {num_chunks} chunks",
        "business_id": business_id,
        "chunks_indexed": num_chunks,
    }


@router.get("/{business_id}/public")
async def get_business_public(business_id: str):
    """Public endpoint to get business info for chat page."""
    db = get_db()
    try:
        business = await db.businesses.find_one({"_id": ObjectId(business_id)})
    except Exception:
        raise HTTPException(status_code=404, detail="Business not found")

    if not business:
        raise HTTPException(status_code=404, detail="Business not found")

    return {
        "id": str(business["_id"]),
        "company_name": business["company_name"],
        "trained": business.get("trained", False),
    }
