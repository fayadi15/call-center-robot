"""
Pydantic models for AI Ticket Bot
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class Priority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Sentiment(str, Enum):
    NEGATIVE = "NEGATIVE"
    NEUTRAL = "NEUTRAL"
    POSITIVE = "POSITIVE"


class Intent(str, Enum):
    RECLAMATION = "reclamation"
    INFORMATION = "information"
    OTHER = "other"


class Category(str, Enum):
    LIVRAISON = "livraison"
    PAIEMENT = "paiement"
    PRODUIT = "produit"
    SERVICE = "service"
    AUTRE = "autre"


# ---------- Ticket Models ----------

class TicketBase(BaseModel):
    """Base ticket model with common fields"""
    client_name: str = Field(..., description="Nom du client")
    channel: str = Field(default="chat", description="Canal de communication")
    category: Category = Field(..., description="Catégorie de la réclamation")
    subject: str = Field(..., description="Sujet court de la réclamation")
    description: str = Field(..., description="Description détaillée")
    priority: Priority = Field(default=Priority.MEDIUM, description="Priorité du ticket")
    sentiment: Sentiment = Field(default=Sentiment.NEUTRAL, description="Sentiment détecté")


class TicketCreate(TicketBase):
    """Model for creating a new ticket"""
    pass


class Ticket(TicketBase):
    """Complete ticket model with ID and timestamps"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    status: str = Field(default="open", description="Statut du ticket")
    session_id: Optional[str] = None

    class Config:
        from_attributes = True


class TicketExtracted(BaseModel):
    """Model for LLM-extracted ticket data (partial, before validation)"""
    client_name: Optional[str] = None
    channel: str = "chat"
    category: Optional[str] = None
    subject: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    sentiment: Optional[str] = None


# ---------- Chat Models ----------

class ChatMessage(BaseModel):
    """Single chat message"""
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.now)


class ChatRequest(BaseModel):
    """Incoming chat request"""
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(default=None, description="Session ID for conversation continuity")


class ChatResponse(BaseModel):
    """Chat response from the bot"""
    message: str = Field(..., description="Bot response")
    session_id: str = Field(..., description="Session ID")
    intent: Optional[Intent] = Field(default=None, description="Detected intent")
    ticket: Optional[Ticket] = Field(default=None, description="Generated ticket if complete")
    is_complete: bool = Field(default=False, description="Whether ticket creation is complete")


class ConversationHistory(BaseModel):
    """Full conversation history for a session"""
    session_id: str
    messages: List[ChatMessage] = []
    extracted_info: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)


# ---------- API Response Models ----------

class TicketListResponse(BaseModel):
    """Response for ticket list endpoint"""
    tickets: List[Ticket]
    total: int
    page: int = 1
    per_page: int = 20


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    mode: str
    timestamp: datetime = Field(default_factory=datetime.now)
