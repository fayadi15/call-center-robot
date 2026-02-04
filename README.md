# 🤖 AI Ticket Bot - Chatbot Call Center

Un chatbot IA open-source jouant le rôle d'un agent de call center pour recevoir les réclamations clients et créer automatiquement des tickets structurés.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Fonctionnalités

- 💬 **Chat conversationnel** - Dialogue naturel avec un agent virtuel empathique
- 🎯 **Détection d'intention** - Reconnaissance automatique (réclamation, information, autre)
- 📊 **Analyse de sentiment** - Détection du niveau de satisfaction client
- 📝 **Génération de tickets** - Création automatique de tickets JSON structurés
- 💾 **Persistance** - Sauvegarde en base SQLite
- 📥 **Export CSV** - Téléchargement des tickets
- 🧪 **Mode Mock** - Tests rapides sans LLM

## 🏗️ Architecture

```
Frontend (HTML/CSS/JS)
        │
        ▼
Backend API (FastAPI)
        │
        ▼
LLM Service (Mock / Hugging Face)
        │
        ▼
Ticket Generator (JSON)
        │
        ▼
SQLite Database
```

## 📋 Prérequis

- Python 3.10 ou supérieur
- pip (gestionnaire de packages Python)

## 🚀 Installation

### 1. Cloner le projet

```bash
cd "d:\projects\chatbot call center\ai-ticket-bot"
```

### 2. Créer un environnement virtuel

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Configuration (optionnel)

```bash
copy .env.example .env
# Éditer .env si nécessaire
```

### 5. Lancer l'application

```bash
python -m backend.main
```

### 6. Ouvrir dans le navigateur

```
http://localhost:8000
```

## 📖 Utilisation

### Interface Chat

1. Ouvrez http://localhost:8000
2. Cliquez sur une action rapide ou tapez votre message
3. Le bot pose des questions pour collecter les informations
4. Un ticket est créé automatiquement quand toutes les infos sont collectées

### API REST

```bash
# Envoyer un message
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Bonjour, j'ai un problème avec ma livraison"}'

# Liste des tickets
curl "http://localhost:8000/api/tickets"

# Export CSV
curl "http://localhost:8000/api/tickets/export/csv" -o tickets.csv
```

### Documentation API

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🧪 Tests

### Lancer les tests

```bash
# Tous les tests
pytest tests/ -v

# Tests API uniquement
pytest tests/test_api.py -v

# Tests scénarios uniquement
pytest tests/test_scenarios.py -v
```

### Scénarios de test inclus

| Scénario | Description |
|----------|-------------|
| Réclamation livraison | Client signale un colis non reçu |
| Erreur facturation | Client débité deux fois |
| Client mécontent | Gestion d'un client en colère |
| Demande d'information | Question simple sur les services |
| Infos incomplètes | Bot demande les infos manquantes |

## ⚙️ Configuration

### Variables d'environnement

| Variable | Description | Défaut |
|----------|-------------|--------|
| `USE_LLM` | Activer le mode LLM réel | `false` |
| `MODEL_NAME` | Modèle Hugging Face | `mistralai/Mistral-7B-Instruct-v0.2` |
| `HOST` | Adresse du serveur | `0.0.0.0` |
| `PORT` | Port du serveur | `8000` |

### Mode Mock vs LLM

- **Mode Mock** (par défaut): Utilise des règles simples, pas besoin de GPU
- **Mode LLM**: Utilise Hugging Face Transformers, nécessite GPU recommandé

Pour activer le mode LLM:
```bash
# Dans .env
USE_LLM=true
```

⚠️ **Attention**: Le mode LLM nécessite ~16GB RAM ou GPU avec 8GB VRAM.

## 📁 Structure du Projet

```
ai-ticket-bot/
├── backend/
│   ├── __init__.py
│   ├── main.py              # Application FastAPI
│   ├── models.py            # Modèles Pydantic
│   ├── database.py          # Opérations SQLite
│   ├── llm_service.py       # Service LLM/Mock
│   ├── ticket_generator.py  # Génération tickets
│   └── routes/
│       ├── chat.py          # Routes /chat
│       └── tickets.py       # Routes /tickets
├── frontend/
│   ├── index.html           # Interface chat
│   ├── style.css            # Styles
│   └── app.js               # Logique JavaScript
├── prompts/
│   └── system_prompt.txt    # Prompt système
├── data/
│   └── tickets.db           # Base de données
├── tests/
│   ├── test_api.py          # Tests API
│   └── test_scenarios.py    # Tests scénarios
├── requirements.txt
├── .env.example
└── README.md
```

## 📝 Format du Ticket

```json
{
  "id": 1,
  "client_name": "Jean Dupont",
  "channel": "chat",
  "category": "livraison",
  "subject": "Colis non reçu depuis 5 jours",
  "description": "Client signale ne pas avoir reçu son colis...",
  "priority": "HIGH",
  "sentiment": "NEGATIVE",
  "status": "open",
  "created_at": "2024-02-04T21:00:00"
}
```

### Catégories
- `livraison` - Problèmes de livraison
- `paiement` - Facturation, remboursement
- `produit` - Qualité, défauts
- `service` - Support, assistance
- `autre` - Autres demandes

### Priorités
- `LOW` - Basse priorité
- `MEDIUM` - Priorité normale
- `HIGH` - Urgente

### Sentiments
- `NEGATIVE` - Client mécontent
- `NEUTRAL` - Client neutre
- `POSITIVE` - Client satisfait

## 🔧 Améliorations Futures

- [ ] WebSocket pour chat temps réel
- [ ] Dashboard administrateur
- [ ] Notifications email/SMS
- [ ] Support multi-langue
- [ ] Intégration CRM
- [ ] Historique de conversation persistant

## 📄 Licence

Ce projet est sous licence MIT - voir le fichier [LICENSE](LICENSE) pour plus de détails.

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à ouvrir une issue ou une pull request.

---

Développé avec ❤️ pour simplifier le support client
