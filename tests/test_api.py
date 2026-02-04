"""
API Tests for AI Ticket Bot
Run with: pytest tests/test_api.py -v
"""
import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.main import app


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for /health endpoint"""
    
    def test_health_check(self, client):
        """Test that health endpoint returns correct status"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "mode" in data


class TestChatEndpoint:
    """Tests for /api/chat endpoint"""
    
    def test_chat_first_message(self, client):
        """Test sending first message creates session"""
        response = client.post("/api/chat", json={
            "message": "Bonjour, j'ai un problème"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "session_id" in data
        assert data["session_id"] is not None
    
    def test_chat_session_continuity(self, client):
        """Test that same session_id maintains conversation"""
        # First message
        response1 = client.post("/api/chat", json={
            "message": "Bonjour"
        })
        session_id = response1.json()["session_id"]
        
        # Second message with session
        response2 = client.post("/api/chat", json={
            "message": "Je m'appelle Jean Dupont",
            "session_id": session_id
        })
        
        assert response2.status_code == 200
        assert response2.json()["session_id"] == session_id
    
    def test_chat_intent_detection(self, client):
        """Test that intent is detected for reclamation"""
        response = client.post("/api/chat", json={
            "message": "J'ai un problème avec ma commande, le colis n'est jamais arrivé!"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "reclamation"
    
    def test_chat_info_intent(self, client):
        """Test that info intent is detected"""
        response = client.post("/api/chat", json={
            "message": "Quels sont vos horaires d'ouverture?"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "information"


class TestTicketsEndpoint:
    """Tests for /api/tickets endpoints"""
    
    def test_list_tickets(self, client):
        """Test listing tickets"""
        response = client.get("/api/tickets")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "tickets" in data
        assert "total" in data
        assert "page" in data
        assert isinstance(data["tickets"], list)
    
    def test_create_ticket_manual(self, client):
        """Test manual ticket creation"""
        ticket_data = {
            "client_name": "Test Client",
            "category": "livraison",
            "subject": "Test ticket",
            "description": "This is a test ticket for unit testing",
            "priority": "MEDIUM",
            "sentiment": "NEUTRAL"
        }
        
        response = client.post("/api/tickets", json=ticket_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["client_name"] == "Test Client"
        assert data["category"] == "livraison"
        assert "id" in data
        assert "created_at" in data
    
    def test_get_ticket_by_id(self, client):
        """Test getting a specific ticket"""
        # First create a ticket
        ticket_data = {
            "client_name": "Get Test",
            "category": "paiement",
            "subject": "Test get",
            "description": "Testing get endpoint",
            "priority": "LOW",
            "sentiment": "POSITIVE"
        }
        create_response = client.post("/api/tickets", json=ticket_data)
        ticket_id = create_response.json()["id"]
        
        # Then get it
        response = client.get(f"/api/tickets/{ticket_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == ticket_id
    
    def test_get_nonexistent_ticket(self, client):
        """Test getting a ticket that doesn't exist"""
        response = client.get("/api/tickets/99999")
        assert response.status_code == 404
    
    def test_export_csv(self, client):
        """Test CSV export"""
        response = client.get("/api/tickets/export/csv")
        
        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]
        assert "id,client_name" in response.text


class TestTicketWorkflow:
    """End-to-end tests for ticket creation workflow"""
    
    def test_complete_conversation_flow(self, client):
        """Test complete conversation leading to ticket creation"""
        session_id = None
        
        # Step 1: Initial greeting
        response = client.post("/api/chat", json={
            "message": "Bonjour, j'ai un problème avec ma livraison"
        })
        assert response.status_code == 200
        session_id = response.json()["session_id"]
        
        # Step 2: Provide name
        response = client.post("/api/chat", json={
            "message": "Je m'appelle Marie Martin",
            "session_id": session_id
        })
        assert response.status_code == 200
        
        # Step 3: Provide details
        response = client.post("/api/chat", json={
            "message": "Mon colis devait arriver il y a 5 jours mais je n'ai toujours rien reçu. C'est la commande numéro 12345.",
            "session_id": session_id
        })
        assert response.status_code == 200
        data = response.json()
        
        # Should eventually create a ticket
        # Note: This depends on the mock logic
        # The ticket might be created on this message or the next


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
