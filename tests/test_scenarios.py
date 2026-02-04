"""
Test Scenarios for AI Ticket Bot
These scenarios test the chatbot behavior with realistic customer interactions.
Run with: pytest tests/test_scenarios.py -v
"""
import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.main import app
from backend.llm_service import detect_intent, detect_sentiment, detect_priority, detect_category


@pytest.fixture
def client():
    return TestClient(app)


class TestIntentDetection:
    """Test intent detection from messages"""
    
    def test_livraison_reclamation(self):
        """Livraison-related complaints should be detected as reclamation"""
        messages = [
            "Mon colis n'est jamais arrivé",
            "Ma livraison a 3 jours de retard",
            "Je n'ai pas reçu ma commande",
            "Le livreur n'est jamais passé"
        ]
        for msg in messages:
            assert detect_intent(msg).value == "reclamation", f"Failed for: {msg}"
    
    def test_paiement_reclamation(self):
        """Payment-related complaints should be detected as reclamation"""
        messages = [
            "J'ai été facturé deux fois",
            "Mon paiement a été prélevé en double",
            "Je veux un remboursement",
            "Il y a une erreur sur ma facture"
        ]
        for msg in messages:
            assert detect_intent(msg).value == "reclamation", f"Failed for: {msg}"
    
    def test_information_requests(self):
        """Information requests should be detected correctly"""
        messages = [
            "Quels sont vos horaires?",
            "Quel est le prix de ce produit?",
            "Comment puis-je retourner un article?",
            "Où se trouve votre magasin?"
        ]
        for msg in messages:
            assert detect_intent(msg).value == "information", f"Failed for: {msg}"


class TestSentimentDetection:
    """Test sentiment detection from messages"""
    
    def test_negative_sentiment(self):
        """Angry/negative messages should be detected"""
        messages = [
            "C'est scandaleux! Je suis furieux!",
            "Je suis très mécontent de votre service",
            "C'est inacceptable, je vais porter plainte",
            "Vous êtes des incompétents"
        ]
        for msg in messages:
            assert detect_sentiment(msg) == "NEGATIVE", f"Failed for: {msg}"
    
    def test_positive_sentiment(self):
        """Happy/positive messages should be detected"""
        messages = [
            "Merci beaucoup pour votre aide",
            "Super, c'est parfait!",
            "Je suis très satisfait",
            "Excellent service!"
        ]
        for msg in messages:
            assert detect_sentiment(msg) == "POSITIVE", f"Failed for: {msg}"
    
    def test_neutral_sentiment(self):
        """Neutral messages should be detected"""
        messages = [
            "J'ai une question",
            "Bonjour, je vous contacte pour...",
            "Je souhaite obtenir des informations"
        ]
        for msg in messages:
            assert detect_sentiment(msg) == "NEUTRAL", f"Failed for: {msg}"


class TestCategoryDetection:
    """Test category detection from messages"""
    
    def test_livraison_category(self):
        messages = [
            "Mon colis est en retard",
            "La livraison n'a pas été effectuée",
            "Le transporteur a perdu mon paquet"
        ]
        for msg in messages:
            assert detect_category(msg) == "livraison", f"Failed for: {msg}"
    
    def test_paiement_category(self):
        messages = [
            "Ma carte a été débitée deux fois",
            "Je veux un remboursement",
            "Il y a un problème avec ma facture"
        ]
        for msg in messages:
            assert detect_category(msg) == "paiement", f"Failed for: {msg}"
    
    def test_produit_category(self):
        messages = [
            "Le produit est arrivé cassé",
            "L'article n'est pas de bonne qualité",
            "La taille ne correspond pas"
        ]
        for msg in messages:
            assert detect_category(msg) == "produit", f"Failed for: {msg}"


class TestPriorityDetection:
    """Test priority detection"""
    
    def test_high_priority_urgent(self):
        assert detect_priority("C'est urgent, j'ai besoin d'une réponse immédiate", "NEUTRAL") == "HIGH"
    
    def test_high_priority_negative_sentiment(self):
        assert detect_priority("Je voudrais signaler un problème", "NEGATIVE") == "HIGH"
    
    def test_medium_priority_normal(self):
        assert detect_priority("J'ai une question sur ma commande", "NEUTRAL") == "MEDIUM"


class TestScenarios:
    """Realistic conversation scenarios"""
    
    def test_scenario_livraison_retard(self, client):
        """
        Scénario: Client signale un retard de livraison
        Le client est frustré car son colis devait arriver il y a 5 jours
        """
        # Message 1: Client initie la conversation
        r1 = client.post("/api/chat", json={
            "message": "Bonjour, mon colis devait arriver la semaine dernière et je n'ai toujours rien reçu. C'est scandaleux!"
        })
        assert r1.status_code == 200
        session_id = r1.json()["session_id"]
        assert r1.json()["intent"] == "reclamation"
        
        # Message 2: Client donne son nom
        r2 = client.post("/api/chat", json={
            "message": "Je suis Pierre Durand",
            "session_id": session_id
        })
        assert r2.status_code == 200
    
    def test_scenario_facture_erreur(self, client):
        """
        Scénario: Client signale une erreur de facturation
        Le client a été débité deux fois pour la même commande
        """
        r1 = client.post("/api/chat", json={
            "message": "J'ai un gros problème! J'ai été débité deux fois pour ma commande!"
        })
        assert r1.status_code == 200
        session_id = r1.json()["session_id"]
        
        # Le client donne plus de détails
        r2 = client.post("/api/chat", json={
            "message": "Je m'appelle Sophie Martin et j'ai été facturée 150€ deux fois le 15 janvier",
            "session_id": session_id
        })
        assert r2.status_code == 200
    
    def test_scenario_client_mecontent(self, client):
        """
        Scénario: Client très en colère
        Test de la gestion d'un client frustré
        """
        r1 = client.post("/api/chat", json={
            "message": "C'est INACCEPTABLE! J'attends depuis 2 semaines! Vous êtes des incompétents! Je veux parler à un responsable IMMÉDIATEMENT!"
        })
        assert r1.status_code == 200
        
        # La réponse devrait être empathique
        response_text = r1.json()["message"].lower()
        # Le bot devrait reconnaître la frustration
        assert r1.json()["intent"] == "reclamation"
    
    def test_scenario_information_simple(self, client):
        """
        Scénario: Client demande une simple information
        """
        r1 = client.post("/api/chat", json={
            "message": "Bonjour, je voudrais savoir quels sont vos délais de livraison habituels?"
        })
        assert r1.status_code == 200
        assert r1.json()["intent"] == "information"


class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_empty_message(self, client):
        """Test handling of empty message"""
        r = client.post("/api/chat", json={
            "message": ""
        })
        # Should either return error or handle gracefully
        assert r.status_code in [200, 400, 422]
    
    def test_very_long_message(self, client):
        """Test handling of very long message"""
        long_message = "Bonjour, " + "je suis très mécontent " * 100
        r = client.post("/api/chat", json={
            "message": long_message
        })
        assert r.status_code == 200
    
    def test_special_characters(self, client):
        """Test handling of special characters"""
        r = client.post("/api/chat", json={
            "message": "Bonjour! 🎉 J'ai un problème <script>alert('test')</script> avec ma commande..."
        })
        assert r.status_code == 200
        # Should not break the system


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
