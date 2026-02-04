"""
LLM Service for AI Ticket Bot
Supports both Mock mode (for testing) and real LLM mode (Hugging Face)
"""
import os
import re
import json
import uuid
from datetime import datetime
from typing import Optional, Tuple, List
from pathlib import Path

from .models import (
    ChatMessage, ChatRequest, ChatResponse, Intent, 
    TicketExtracted, ConversationHistory
)
from .database import save_conversation, get_conversation, log_event


# Configuration
USE_LLM = os.getenv("USE_LLM", "false").lower() == "true"
MODEL_NAME = os.getenv("MODEL_NAME", "mistralai/Mistral-7B-Instruct-v0.2")

# Load system prompt
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


def load_system_prompt() -> str:
    """Load the system prompt from file"""
    prompt_file = PROMPTS_DIR / "system_prompt.txt"
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8")
    return DEFAULT_SYSTEM_PROMPT


DEFAULT_SYSTEM_PROMPT = """Tu es un agent de call center professionnel et empathique pour une entreprise française.

RÔLE:
- Accueillir les clients avec courtoisie
- Identifier le type de demande (réclamation, information, autre)
- Collecter toutes les informations nécessaires pour créer un ticket
- Être empathique et professionnel

INFORMATIONS À COLLECTER:
1. Nom du client
2. Catégorie du problème (livraison, paiement, produit, service, autre)
3. Description détaillée du problème
4. Niveau d'urgence perçu

COMPORTEMENT:
- Toujours saluer le client poliment
- Poser des questions claires si des informations manquent
- Reformuler pour confirmer la compréhension
- Exprimer de l'empathie face aux problèmes
- Rester professionnel même face à un client mécontent

QUAND TOUTES LES INFORMATIONS SONT COLLECTÉES:
Génère un ticket au format JSON avec cette structure exacte:
```json
{
  "client_name": "Nom du client",
  "category": "livraison|paiement|produit|service|autre",
  "subject": "Résumé court du problème (max 50 caractères)",
  "description": "Description complète du problème",
  "priority": "LOW|MEDIUM|HIGH",
  "sentiment": "NEGATIVE|NEUTRAL|POSITIVE"
}
```

RÈGLES IMPORTANTES:
- Ne génère le JSON que lorsque tu as TOUTES les informations nécessaires
- Le JSON doit être valide et entouré de ```json et ```
- Avant le JSON, confirme au client que son ticket va être créé
"""

# Global LLM model (lazy loaded)
_llm_model = None
_tokenizer = None


def get_llm():
    """Lazy load the LLM model"""
    global _llm_model, _tokenizer
    
    if not USE_LLM:
        return None, None
    
    if _llm_model is None:
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch
            
            print(f"🔄 Loading model: {MODEL_NAME}")
            
            _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
            _llm_model = AutoModelForCausalLM.from_pretrained(
                MODEL_NAME,
                torch_dtype=torch.float16,
                device_map="auto",
                low_cpu_mem_usage=True
            )
            
            print(f"✅ Model loaded successfully")
        except Exception as e:
            print(f"❌ Error loading model: {e}")
            print("⚠️ Falling back to mock mode")
            return None, None
    
    return _llm_model, _tokenizer


class ConversationManager:
    """Manages conversation state and history"""
    
    def __init__(self):
        self.sessions: dict[str, ConversationHistory] = {}
    
    def get_or_create_session(self, session_id: Optional[str] = None) -> Tuple[str, ConversationHistory]:
        """Get existing session or create new one"""
        if session_id and session_id in self.sessions:
            return session_id, self.sessions[session_id]
        
        # Try to load from database
        if session_id:
            history = get_conversation(session_id)
            if history:
                self.sessions[session_id] = history
                return session_id, history
        
        # Create new session
        new_id = str(uuid.uuid4())
        history = ConversationHistory(
            session_id=new_id,
            messages=[],
            extracted_info={},
            created_at=datetime.now()
        )
        self.sessions[new_id] = history
        return new_id, history
    
    def add_message(self, session_id: str, role: str, content: str):
        """Add a message to the session"""
        if session_id in self.sessions:
            self.sessions[session_id].messages.append(
                ChatMessage(role=role, content=content, timestamp=datetime.now())
            )
    
    def update_extracted_info(self, session_id: str, info: dict):
        """Update extracted information for a session"""
        if session_id in self.sessions:
            self.sessions[session_id].extracted_info.update(info)
    
    def save_session(self, session_id: str):
        """Save session to database"""
        if session_id in self.sessions:
            history = self.sessions[session_id]
            save_conversation(session_id, history.messages, history.extracted_info)
    
    def clear_session(self, session_id: str):
        """Clear a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]


# Global conversation manager
conversation_manager = ConversationManager()


def detect_intent(message: str) -> Intent:
    """Detect the intent from user message"""
    message_lower = message.lower()
    
    # Keywords for reclamation
    reclamation_keywords = [
        "problème", "probleme", "réclamation", "reclamation", "plainte",
        "pas reçu", "pas recu", "cassé", "casse", "défectueux", "defectueux",
        "remboursement", "erreur", "facture", "facturé", "double", "arnaque",
        "mécontent", "mecontent", "colère", "colere", "inacceptable", "scandale",
        "retard", "livraison", "colis", "commande", "paiement", "bug"
    ]
    
    # Keywords for information
    info_keywords = [
        "information", "renseignement", "question", "comment", "où", "quand",
        "prix", "tarif", "horaire", "disponible", "stock", "délai", "delai",
        "savoir", "connaître", "connaitre"
    ]
    
    # Check for reclamation
    for keyword in reclamation_keywords:
        if keyword in message_lower:
            return Intent.RECLAMATION
    
    # Check for information
    for keyword in info_keywords:
        if keyword in message_lower:
            return Intent.INFORMATION
    
    return Intent.OTHER


def detect_sentiment(message: str) -> str:
    """Detect sentiment from message"""
    message_lower = message.lower()
    
    negative_words = [
        "mécontent", "mecontent", "colère", "colere", "furieux", "énervé", "enerve",
        "inacceptable", "scandale", "honteux", "nul", "catastrophe", "horrible",
        "pire", "arnaque", "voleur", "incompétent", "incompetent", "jamais", "ras le bol"
    ]
    
    positive_words = [
        "merci", "super", "excellent", "parfait", "génial", "genial", "bravo",
        "satisfait", "content", "heureux", "bien", "top", "formidable"
    ]
    
    neg_count = sum(1 for word in negative_words if word in message_lower)
    pos_count = sum(1 for word in positive_words if word in message_lower)
    
    if neg_count > pos_count:
        return "NEGATIVE"
    elif pos_count > neg_count:
        return "POSITIVE"
    return "NEUTRAL"


def detect_priority(message: str, sentiment: str) -> str:
    """Detect priority based on message content and sentiment"""
    message_lower = message.lower()
    
    high_priority_keywords = [
        "urgent", "immédiat", "immediat", "tout de suite", "critique",
        "impossible", "bloqué", "bloque", "grave", "scandale"
    ]
    
    for keyword in high_priority_keywords:
        if keyword in message_lower:
            return "HIGH"
    
    if sentiment == "NEGATIVE":
        return "HIGH"
    
    return "MEDIUM"


def detect_category(message: str) -> Optional[str]:
    """Detect category from message"""
    message_lower = message.lower()
    
    categories = {
        "livraison": ["livraison", "colis", "livreur", "transporteur", "envoi", "expédition"],
        "paiement": ["paiement", "facture", "facturé", "prélèvement", "carte", "remboursement", "argent"],
        "produit": ["produit", "article", "qualité", "cassé", "défectueux", "taille", "couleur"],
        "service": ["service", "hotline", "conseiller", "appel", "rendez-vous", "technicien"]
    }
    
    for category, keywords in categories.items():
        for keyword in keywords:
            if keyword in message_lower:
                return category
    
    return None


def extract_client_name(message: str) -> Optional[str]:
    """Try to extract client name from message"""
    # Pattern: "Je m'appelle X" or "Je suis X" or "Mon nom est X"
    patterns = [
        r"(?:je\s+m'appelle|je\s+suis|mon\s+nom\s+est|c'est)\s+([A-ZÀ-Ÿ][a-zà-ÿ]+(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ]+)?)",
        r"(?:moi\s+c'est|appelle-moi)\s+([A-ZÀ-Ÿ][a-zà-ÿ]+)",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return None


def extract_json_from_response(response: str) -> Optional[dict]:
    """Extract JSON from LLM response"""
    # Try to find JSON block
    json_pattern = r'```json\s*([\s\S]*?)\s*```'
    match = re.search(json_pattern, response)
    
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    
    # Try to find raw JSON object
    json_obj_pattern = r'\{[^{}]*"client_name"[^{}]*\}'
    match = re.search(json_obj_pattern, response, re.DOTALL)
    
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    
    return None


class MockLLMService:
    """Mock LLM for testing without actual model"""
    
    def __init__(self):
        self.required_fields = ["client_name", "category", "description"]
    
    def generate_response(
        self,
        session_id: str,
        user_message: str,
        history: ConversationHistory
    ) -> Tuple[str, Optional[dict]]:
        """Generate mock response based on conversation state"""
        
        extracted = history.extracted_info
        intent = detect_intent(user_message)
        
        # Extract information from current message
        name = extract_client_name(user_message)
        if name:
            extracted["client_name"] = name
        
        category = detect_category(user_message)
        if category:
            extracted["category"] = category
        
        # Build description from all messages
        if not extracted.get("description") and len(user_message) > 20:
            extracted["description"] = user_message
        
        # Update extracted info
        conversation_manager.update_extracted_info(session_id, extracted)
        
        # Determine what's missing
        missing = []
        if not extracted.get("client_name"):
            missing.append("votre nom")
        if not extracted.get("category"):
            missing.append("la catégorie de votre problème (livraison, paiement, produit, service)")
        if not extracted.get("description") or len(extracted.get("description", "")) < 20:
            missing.append("plus de détails sur votre problème")
        
        # Generate appropriate response
        is_first_message = len(history.messages) <= 1
        
        if is_first_message:
            response = "Bonjour et bienvenue ! Je suis votre assistant virtuel. "
            if intent == Intent.RECLAMATION:
                response += "Je comprends que vous rencontrez un problème et je suis là pour vous aider. "
            response += "Pour traiter votre demande au mieux, pourriez-vous me donner votre nom s'il vous plaît ?"
            return response, None
        
        # Check if we have everything
        if not missing:
            # Generate ticket
            sentiment = detect_sentiment(user_message)
            for msg in history.messages:
                if msg.role == "user":
                    msg_sentiment = detect_sentiment(msg.content)
                    if msg_sentiment == "NEGATIVE":
                        sentiment = "NEGATIVE"
                        break
            
            priority = detect_priority(extracted.get("description", ""), sentiment)
            
            ticket_data = {
                "client_name": extracted["client_name"],
                "category": extracted["category"],
                "subject": extracted.get("description", "")[:50],
                "description": extracted.get("description", ""),
                "priority": priority,
                "sentiment": sentiment
            }
            
            response = (
                f"Merci {extracted['client_name']} pour ces informations. "
                f"Je vais créer un ticket pour votre réclamation concernant le service {extracted['category']}.\n\n"
                f"Voici le récapitulatif de votre demande :\n"
                f"- **Catégorie**: {extracted['category']}\n"
                f"- **Priorité**: {priority}\n"
                f"- **Description**: {extracted['description'][:100]}...\n\n"
                f"Un conseiller vous recontactera dans les plus brefs délais."
            )
            
            return response, ticket_data
        
        # Ask for missing information
        if "votre nom" in missing:
            if intent == Intent.RECLAMATION:
                response = "Je suis désolé pour ce désagrément. Pour créer votre dossier, puis-je avoir votre nom complet ?"
            else:
                response = "Bien sûr, je vais vous aider. Puis-je avoir votre nom s'il vous plaît ?"
        elif "catégorie" in str(missing):
            response = (
                f"Merci {extracted.get('client_name', '')}. "
                "Votre problème concerne-t-il : la livraison, un paiement, un produit, ou un service ?"
            )
        else:
            response = (
                "Je comprends. Pourriez-vous me donner plus de détails sur votre problème ? "
                "Cela m'aidera à mieux traiter votre réclamation."
            )
        
        return response, None


class RealLLMService:
    """Real LLM service using Hugging Face Transformers"""
    
    def __init__(self):
        self.system_prompt = load_system_prompt()
    
    def generate_response(
        self,
        session_id: str,
        user_message: str,
        history: ConversationHistory
    ) -> Tuple[str, Optional[dict]]:
        """Generate response using the actual LLM"""
        model, tokenizer = get_llm()
        
        if model is None:
            # Fallback to mock
            return MockLLMService().generate_response(session_id, user_message, history)
        
        # Build conversation for the model
        messages = [{"role": "system", "content": self.system_prompt}]
        
        for msg in history.messages:
            messages.append({"role": msg.role, "content": msg.content})
        
        messages.append({"role": "user", "content": user_message})
        
        try:
            # Format for Mistral
            prompt = tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )
            
            inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
            
            outputs = model.generate(
                **inputs,
                max_new_tokens=512,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id
            )
            
            response = tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract only the assistant's response
            if "[/INST]" in response:
                response = response.split("[/INST]")[-1].strip()
            
            # Try to extract ticket JSON
            ticket_data = extract_json_from_response(response)
            
            return response, ticket_data
            
        except Exception as e:
            log_event(session_id, "llm_error", {"error": str(e)})
            return MockLLMService().generate_response(session_id, user_message, history)


def get_llm_service():
    """Get the appropriate LLM service based on configuration"""
    if USE_LLM:
        return RealLLMService()
    return MockLLMService()


async def process_chat_message(request: ChatRequest) -> ChatResponse:
    """Process a chat message and return response"""
    
    # Get or create session
    session_id, history = conversation_manager.get_or_create_session(request.session_id)
    
    # Add user message to history
    conversation_manager.add_message(session_id, "user", request.message)
    
    # Log the message
    log_event(session_id, "user_message", {"message": request.message})
    
    # Detect intent
    intent = detect_intent(request.message)
    log_event(session_id, "intent_detected", {"intent": intent.value})
    
    # Get LLM service and generate response
    llm_service = get_llm_service()
    response_text, ticket_data = llm_service.generate_response(
        session_id,
        request.message,
        history
    )
    
    # Add assistant message to history
    conversation_manager.add_message(session_id, "assistant", response_text)
    
    # Save session
    conversation_manager.save_session(session_id)
    
    # Log response
    log_event(session_id, "assistant_response", {
        "response": response_text[:200],
        "ticket_generated": ticket_data is not None
    })
    
    # Build response
    response = ChatResponse(
        message=response_text,
        session_id=session_id,
        intent=intent,
        ticket=None,
        is_complete=ticket_data is not None
    )
    
    # If ticket was generated, create it
    if ticket_data:
        from .ticket_generator import create_ticket_from_extracted
        ticket = create_ticket_from_extracted(ticket_data, session_id)
        response.ticket = ticket
    
    return response


def reset_session(session_id: str):
    """Reset a conversation session"""
    conversation_manager.clear_session(session_id)
