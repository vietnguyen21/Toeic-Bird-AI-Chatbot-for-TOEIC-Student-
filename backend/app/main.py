from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.routes import health, chat, documents, images, history, memory, quiz, auth, sessions

app = FastAPI(
    title="Toeic Bird API",
    description="Backend gateway for TOEIC learning assistant",
    version="0.1.0"
)

# --- CORS Middleware ---
# Allow Frontend (localhost:3000) to communicate with Backend (localhost:8080)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Include Routers ---
# We attach each router to a specific prefix for a clean URL structure
app.include_router(health.router) # /health
app.include_router(chat.router, prefix="/chat") # /chat/
app.include_router(documents.router, prefix="/documents") # /documents/
app.include_router(images.router, prefix="/image") # /image/
app.include_router(history.router, prefix="/history") # /history/
app.include_router(memory.router, prefix="/memory") # /memory/
app.include_router(quiz.router, prefix="/quiz") # /quiz/
app.include_router(auth.router, prefix="/auth") # /auth/login
app.include_router(sessions.router, prefix="/sessions") # /sessions/

@app.get("/", tags=["Root"])
async def root():
    return {"message": "Welcome to Toeic Bird API. Visit /docs for Swagger UI."}
