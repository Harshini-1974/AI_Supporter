from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import connect_db, close_db
from app.core.config import settings
from app.api import auth, business, chat

app = FastAPI(title="AI Customer Support SaaS", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lifespan events
@app.on_event("startup")
async def startup():
    await connect_db()


@app.on_event("shutdown")
async def shutdown():
    await close_db()


# Routers
app.include_router(auth.router)
app.include_router(business.router)
app.include_router(chat.router)


@app.get("/")
async def root():
    return {"message": "AI Customer Support SaaS API", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
