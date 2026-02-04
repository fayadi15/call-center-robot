"""
Ticket Generator for AI Ticket Bot
Handles ticket creation and validation from extracted data
"""
from datetime import datetime
from typing import Optional

from .models import (
    Ticket, TicketCreate, TicketExtracted,
    Priority, Sentiment, Category
)
from .database import create_ticket, log_event


def validate_category(category: str) -> Category:
    """Validate and convert category string to Category enum"""
    category_lower = category.lower().strip()
    
    category_map = {
        "livraison": Category.LIVRAISON,
        "paiement": Category.PAIEMENT,
        "produit": Category.PRODUIT,
        "service": Category.SERVICE,
        "autre": Category.AUTRE
    }
    
    return category_map.get(category_lower, Category.AUTRE)


def validate_priority(priority: str) -> Priority:
    """Validate and convert priority string to Priority enum"""
    priority_upper = priority.upper().strip()
    
    if priority_upper == "HIGH":
        return Priority.HIGH
    elif priority_upper == "LOW":
        return Priority.LOW
    return Priority.MEDIUM


def validate_sentiment(sentiment: str) -> Sentiment:
    """Validate and convert sentiment string to Sentiment enum"""
    sentiment_upper = sentiment.upper().strip()
    
    if sentiment_upper == "NEGATIVE":
        return Sentiment.NEGATIVE
    elif sentiment_upper == "POSITIVE":
        return Sentiment.POSITIVE
    return Sentiment.NEUTRAL


def create_ticket_from_extracted(
    extracted_data: dict,
    session_id: Optional[str] = None
) -> Optional[Ticket]:
    """
    Create a ticket from extracted data
    Validates and fills in missing fields with defaults
    """
    try:
        # Validate required fields
        client_name = extracted_data.get("client_name", "").strip()
        if not client_name:
            client_name = "Client Anonyme"
        
        category_str = extracted_data.get("category", "autre")
        category = validate_category(category_str)
        
        description = extracted_data.get("description", "").strip()
        if not description:
            description = "Aucune description fournie"
        
        subject = extracted_data.get("subject", "").strip()
        if not subject:
            # Generate subject from description
            subject = description[:50] + ("..." if len(description) > 50 else "")
        
        priority_str = extracted_data.get("priority", "MEDIUM")
        priority = validate_priority(priority_str)
        
        sentiment_str = extracted_data.get("sentiment", "NEUTRAL")
        sentiment = validate_sentiment(sentiment_str)
        
        # Create ticket model
        ticket_create = TicketCreate(
            client_name=client_name,
            channel="chat",
            category=category,
            subject=subject,
            description=description,
            priority=priority,
            sentiment=sentiment
        )
        
        # Save to database
        ticket = create_ticket(ticket_create, session_id)
        
        # Log ticket creation
        log_event(session_id, "ticket_created_from_extraction", {
            "ticket_id": ticket.id,
            "category": category.value,
            "priority": priority.value,
            "sentiment": sentiment.value
        })
        
        return ticket
        
    except Exception as e:
        log_event(session_id, "ticket_creation_error", {"error": str(e)})
        return None


def generate_ticket_summary(ticket: Ticket) -> str:
    """Generate a human-readable summary of a ticket"""
    priority_labels = {
        Priority.LOW: "Basse",
        Priority.MEDIUM: "Moyenne",
        Priority.HIGH: "Haute"
    }
    
    sentiment_labels = {
        Sentiment.NEGATIVE: "Mécontent",
        Sentiment.NEUTRAL: "Neutre",
        Sentiment.POSITIVE: "Satisfait"
    }
    
    category_labels = {
        Category.LIVRAISON: "Livraison",
        Category.PAIEMENT: "Paiement",
        Category.PRODUIT: "Produit",
        Category.SERVICE: "Service",
        Category.AUTRE: "Autre"
    }
    
    summary = f"""
📋 **Ticket #{ticket.id}**
━━━━━━━━━━━━━━━━━━━━━━━━━━━
👤 **Client**: {ticket.client_name}
📁 **Catégorie**: {category_labels.get(ticket.category, ticket.category)}
📝 **Sujet**: {ticket.subject}
🎯 **Priorité**: {priority_labels.get(ticket.priority, ticket.priority)}
😊 **Sentiment**: {sentiment_labels.get(ticket.sentiment, ticket.sentiment)}
📅 **Créé le**: {ticket.created_at.strftime('%d/%m/%Y à %H:%M')}

**Description**:
{ticket.description}
━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    return summary.strip()
