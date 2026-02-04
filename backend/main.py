"""
AI Ticket Bot - Main FastAPI Application
A call center chatbot for receiving customer complaints and generating tickets.
"""
import os
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

from .database import init_database
from .models import HealthResponse
from .routes import chat, tickets


# Load environment variables
load_dotenv()

# Configuration
APP_VERSION = "1.0.0"
USE_LLM = os.getenv("USE_LLM", "false").lower() == "true"

# Paths
BASE_DIR = Path(__file__).parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("🚀 Starting AI Ticket Bot...")
    print(f"📌 Mode: {'LLM' if USE_LLM else 'Mock (testing)'}")
    init_database()
    print("✅ Application ready!")
    print("🌐 Open http://localhost:8000 in your browser")
    yield
    # Shutdown
    print("👋 Shutting down AI Ticket Bot...")


# Create FastAPI app
app = FastAPI(
    title="AI Ticket Bot",
    description="""
    ## 🤖 AI Call Center Chatbot
    
    Un chatbot IA qui joue le rôle d'un agent de call center pour:
    - Recevoir les réclamations clients
    - Analyser les messages (intention, sentiment)
    - Extraire les informations clés
    - Créer automatiquement des tickets structurés
    
    ### Fonctionnalités
    - **Chat conversationnel**: Dialoguez avec l'agent virtuel
    - **Détection d'intention**: Réclamation, Information, Autre
    - **Génération de tickets**: JSON structuré automatique
    - **Export CSV**: Téléchargez tous les tickets
    
    ### Mode
    - **Mock** (par défaut): Tests rapides sans LLM
    - **LLM**: Utilise Hugging Face Transformers
    """,
    version=APP_VERSION,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router, prefix="/api")
app.include_router(tickets.router, prefix="/api")


# Health check endpoint
@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check():
    """
    Check the health status of the application.
    
    Returns the current status, version, and mode.
    """
    return HealthResponse(
        status="healthy",
        version=APP_VERSION,
        mode="llm" if USE_LLM else "mock"
    )


# Serve frontend
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    
    @app.get("/", tags=["frontend"])
    async def serve_frontend():
        """Serve the main frontend page"""
        index_path = FRONTEND_DIR / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path))
        return {"message": "Frontend not found. Please access the API at /docs"}


# Main entry point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
