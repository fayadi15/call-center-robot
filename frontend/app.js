/**
 * AI Ticket Bot - Chat Application
 * Handles chat functionality, session management, ticket display, voice interaction, and multi-language support
 */

// ============================================
// Configuration
// ============================================

const API_BASE = '/api';
let sessionId = null;
let isLoading = false;
let currentLanguage = 'fr'; // Default language

// Speech Recognition (Web Speech API)
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let isListening = false;
// TTS
const synth = window.speechSynthesis;
let isSpeaking = false;

// Language Resources
const translations = {
    fr: {
        welcome: "Bienvenue !",
        welcomeMsg: "Je suis votre assistant virtuel. Comment puis-je vous aider aujourd'hui ?",
        placeholder: "Écrivez votre message...",
        typing: "Agent en train d'écrire...",
        online: "En ligne",
        actions: {
            delivery: "📦 Problème de livraison",
            billing: "💳 Question facturation",
            complaint: "⚠️ Faire une réclamation"
        },
        panel: {
            title: "📋 Tickets Récents",
            loading: "Chargement des tickets...",
            empty: "Aucun ticket pour le moment",
            error: "Erreur de chargement",
            export: "📥 Exporter en CSV"
        },
        modal: {
            created: "✅ Ticket Créé",
            close: "Fermer"
        },
        voice: {
            listening: "Écoute en cours...",
            error: "Erreur micro"
        }
    },
    en: {
        welcome: "Welcome!",
        welcomeMsg: "I am your virtual assistant. How can I help you today?",
        placeholder: "Type your message...",
        typing: "Agent is typing...",
        online: "Online",
        actions: {
            delivery: "📦 Delivery Issue",
            billing: "💳 Billing Question",
            complaint: "⚠️ File a Complaint"
        },
        panel: {
            title: "📋 Recent Tickets",
            loading: "Loading tickets...",
            empty: "No tickets yet",
            error: "Loading error",
            export: "📥 Export to CSV"
        },
        modal: {
            created: "✅ Ticket Created",
            close: "Close"
        },
        voice: {
            listening: "Listening...",
            error: "Mic Error"
        }
    },
    ar: {
        welcome: "مرحباً بك!",
        welcomeMsg: "أنا مساعدك الافتراضي. كيف يمكنني مساعدتك اليوم؟",
        placeholder: "اكتب رسالتك...",
        typing: "جاري الكتابة...",
        online: "متصل",
        actions: {
            delivery: "📦 مشكلة توصيل",
            billing: "💳 استفسار عن الفاتورة",
            complaint: "⚠️ تقديم شكوى"
        },
        panel: {
            title: "📋 التذاكر الحديثة",
            loading: "جاري تحميل التذاكر...",
            empty: "لا توجد تذاكر بعد",
            error: "خطأ في التحميل",
            export: "📥 تصدير CSV"
        },
        modal: {
            created: "✅ تم إنشاء التذكرة",
            close: "إغلاق"
        },
        voice: {
            listening: "جاري الاستماع...",
            error: "خطأ في الميكروفون"
        }
    }
};

// ============================================
// DOM Elements
// ============================================

const elements = {
    chatMessages: document.getElementById('chatMessages'),
    chatForm: document.getElementById('chatForm'),
    messageInput: document.getElementById('messageInput'),
    sendBtn: document.getElementById('sendBtn'),
    micBtn: document.getElementById('micBtn'), // New
    typingIndicator: document.getElementById('typingIndicator'),
    newChatBtn: document.getElementById('newChatBtn'),
    viewTicketsBtn: document.getElementById('viewTicketsBtn'),
    ticketsPanel: document.getElementById('ticketsPanel'),
    closePanelBtn: document.getElementById('closePanelBtn'),
    ticketsList: document.getElementById('ticketsList'),
    ticketModal: document.getElementById('ticketModal'),
    ticketDetails: document.getElementById('ticketDetails'),
    closeModalBtn: document.getElementById('closeModalBtn'),
    confirmTicketBtn: document.getElementById('confirmTicketBtn'),
    modeIndicator: document.getElementById('modeIndicator'),
    sessionIndicator: document.getElementById('sessionIndicator'),
    langSelector: document.getElementById('langSelector') // New
};

// ============================================
// Initialization
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    initSpeechRecognition();
    initEventListeners();
    checkHealth();
    applyLanguage('fr'); // Default
});

function initEventListeners() {
    // Chat form submission
    elements.chatForm.addEventListener('submit', handleSubmit);

    // Quick action buttons
    document.querySelectorAll('.quick-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const message = btn.textContent.trim(); // Use text content which is localized
            sendMessage(message);
            hideWelcome();
        });
    });

    // Voice Interaction
    if (elements.micBtn) {
        elements.micBtn.addEventListener('click', toggleVoice);
    }

    // Language Switch
    if (elements.langSelector) {
        elements.langSelector.addEventListener('change', (e) => {
            applyLanguage(e.target.value);
        });
    }

    // New chat button
    elements.newChatBtn.addEventListener('click', resetChat);

    // Tickets panel
    elements.viewTicketsBtn.addEventListener('click', toggleTicketsPanel);
    elements.closePanelBtn.addEventListener('click', closeTicketsPanel);

    // Modal
    elements.closeModalBtn.addEventListener('click', closeModal);
    elements.confirmTicketBtn.addEventListener('click', closeModal);
    elements.ticketModal.addEventListener('click', (e) => {
        if (e.target === elements.ticketModal) closeModal();
    });
}

// ============================================
// Voice Logic (STT & TTS)
// ============================================

function initSpeechRecognition() {
    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;

        recognition.onstart = () => {
            isListening = true;
            elements.micBtn.classList.add('listening');
            elements.messageInput.placeholder = translations[currentLanguage].voice.listening;
        };

        recognition.onend = () => {
            isListening = false;
            elements.micBtn.classList.remove('listening');
            elements.messageInput.placeholder = translations[currentLanguage].placeholder;
        };

        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            elements.messageInput.value = transcript;
            handleSubmit(new Event('submit'));
        };

        recognition.onerror = (event) => {
            console.error('Speech recognition error', event.error);
            isListening = false;
            elements.micBtn.classList.remove('listening');
        };
    } else {
        console.warn("Web Speech API not supported in this browser.");
        if (elements.micBtn) elements.micBtn.style.display = 'none';
    }
}

function toggleVoice(e) {
    if (e) {
        e.preventDefault();
        e.stopPropagation();
    }

    console.log("🎤 Toggle Voice clicked");

    if (!SpeechRecognition) {
        alert("Votre navigateur ne supporte pas la reconnaissance vocale.");
        return;
    }

    if (!recognition) {
        initSpeechRecognition();
    }

    if (isListening) {
        console.log("🛑 Stopping recognition manually");
        recognition.stop();
        isListening = false;
        elements.micBtn.classList.remove('listening');
    } else {
        console.log("🟢 Starting recognition");
        // Set language based on selection
        if (currentLanguage === 'ar') recognition.lang = 'ar-SA';
        else if (currentLanguage === 'en') recognition.lang = 'en-US';
        else recognition.lang = 'fr-FR';

        try {
            recognition.start();
            isListening = true;
            elements.micBtn.classList.add('listening');
        } catch (err) {
            console.error("Error starting recognition:", err);
            isListening = false;
        }
    }
}

function speak(text) {
    if (!synth) return;

    // Cancel current speech
    synth.cancel();

    const utterance = new SpeechSynthesisUtterance(text);

    // Select voice based on language
    const voices = synth.getVoices();
    let voice = null;

    // Simple voice selection logic
    if (currentLanguage === 'ar') {
        voice = voices.find(v => v.lang.includes('ar'));
    } else if (currentLanguage === 'en') {
        voice = voices.find(v => v.lang.includes('en'));
    } else {
        voice = voices.find(v => v.lang.includes('fr'));
    }

    if (voice) utterance.voice = voice;
    utterance.rate = 1;
    utterance.pitch = 1;

    synth.speak(utterance);
}

// ============================================
// Multi-language Logic
// ============================================

function applyLanguage(lang) {
    currentLanguage = lang;
    const t = translations[lang];

    // Update direction for RTL
    document.body.dir = lang === 'ar' ? 'rtl' : 'ltr';
    document.body.className = lang === 'ar' ? 'rtl-mode' : '';

    // Update fixed UI elements
    document.querySelector('.welcome-message h2').textContent = t.welcome;
    document.querySelector('.welcome-message p').textContent = t.welcomeMsg;
    elements.messageInput.placeholder = t.placeholder;
    document.querySelector('.agent-status').innerHTML = `<span class="status-dot"></span> ${t.online}`;
    document.querySelector('.panel-header h2').textContent = t.panel.title;
    document.querySelector('.loading-tickets p').textContent = t.panel.loading;
    document.querySelector('#newChatBtn').lastChild.textContent = ' ' + (lang === 'ar' ? 'جديد' : (lang === 'en' ? 'New' : 'Nouveau'));
    document.querySelector('#viewTicketsBtn').lastChild.textContent = ' ' + (lang === 'ar' ? 'تذاكر' : (lang === 'en' ? 'Tickets' : 'Tickets'));
    document.querySelector('.modal-header h2').textContent = t.modal.created;
    elements.confirmTicketBtn.textContent = t.modal.close;

    // Update quick actions
    const quickBtns = document.querySelectorAll('.quick-btn');
    if (quickBtns.length >= 3) {
        quickBtns[0].textContent = t.actions.delivery;
        quickBtns[0].dataset.message = t.actions.delivery; // Also update message sent
        quickBtns[1].textContent = t.actions.billing;
        quickBtns[1].dataset.message = t.actions.billing;
        quickBtns[2].textContent = t.actions.complaint;
        quickBtns[2].dataset.message = t.actions.complaint;
    }
}

// ============================================
// API Functions
// ============================================

async function checkHealth() {
    try {
        const response = await fetch('/health');
        const data = await response.json();
        elements.modeIndicator.textContent = data.mode === 'llm' ? 'LLM' : 'Mock';
        elements.modeIndicator.style.color = data.mode === 'llm' ? '#10b981' : '#60a5fa';
    } catch (error) {
        console.error('Health check failed:', error);
        elements.modeIndicator.textContent = 'Erreur';
        elements.modeIndicator.style.color = '#ef4444';
    }
}

async function sendMessage(message) {
    if (isLoading || !message.trim()) return;

    isLoading = true;
    setLoading(true);

    // Add user message to UI
    addMessage('user', message);
    hideWelcome();

    try {
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                session_id: sessionId
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();

        // Update session ID
        sessionId = data.session_id;
        updateSessionIndicator();

        // Add bot response
        addMessage('assistant', data.message);

        // Speak response
        speak(data.message);

        // Check if ticket was created
        if (data.ticket) {
            showTicketModal(data.ticket);
        }

    } catch (error) {
        console.error('Error sending message:', error);
        addMessage('assistant', '❌ Désolé, une erreur est survenue. Veuillez réessayer.');
    } finally {
        isLoading = false;
        setLoading(false);
    }
}

async function loadTickets() {
    const ticketsList = elements.ticketsList;
    ticketsList.innerHTML = `<div class="loading-tickets"><div class="spinner"></div><p>${translations[currentLanguage].panel.loading}</p></div>`;

    try {
        const response = await fetch(`${API_BASE}/tickets`);
        const data = await response.json();

        if (data.tickets && data.tickets.length > 0) {
            ticketsList.innerHTML = data.tickets.map(ticket => createTicketCard(ticket)).join('');
        } else {
            ticketsList.innerHTML = `
                <div class="empty-tickets">
                    <span>📭</span>
                    <p>${translations[currentLanguage].panel.empty}</p>
                </div>
            `;
        }
    } catch (error) {
        console.error('Error loading tickets:', error);
        ticketsList.innerHTML = `
            <div class="empty-tickets">
                <span>❌</span>
                <p>${translations[currentLanguage].panel.error}</p>
            </div>
        `;
    }
}

async function resetChat() {
    if (sessionId) {
        try {
            await fetch(`${API_BASE}/chat/reset?session_id=${sessionId}`, {
                method: 'POST'
            });
        } catch (error) {
            console.error('Error resetting session:', error);
        }
    }

    sessionId = null;
    elements.chatMessages.innerHTML = getWelcomeHTML();
    updateSessionIndicator();

    // Re-apply language to new welcome message
    applyLanguage(currentLanguage);

    // Reinitialize quick buttons
    document.querySelectorAll('.quick-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            sendMessage(btn.textContent.trim());
            hideWelcome();
        });
    });
}

// ============================================
// UI Functions
// ============================================

function handleSubmit(e) {
    if (e) e.preventDefault();
    const message = elements.messageInput.value.trim();
    if (message) {
        sendMessage(message);
        elements.messageInput.value = '';
    }
}

function addMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const time = new Date().toLocaleTimeString(currentLanguage === 'fr' ? 'fr-FR' : (currentLanguage === 'en' ? 'en-US' : 'ar-SA'), {
        hour: '2-digit',
        minute: '2-digit'
    });

    const avatar = role === 'assistant' ? '👨‍💼' : '👤';

    // Convert markdown-style bold to HTML
    const formattedContent = content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br>');

    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <div class="message-bubble">${formattedContent}</div>
            <div class="message-time">${time}</div>
        </div>
    `;

    elements.chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

function setLoading(loading) {
    elements.sendBtn.disabled = loading;
    elements.typingIndicator.style.display = loading ? 'flex' : 'none';
    elements.typingIndicator.innerHTML = `<span></span><span></span><span></span> ${translations[currentLanguage].typing}`;

    if (loading) {
        elements.sendBtn.innerHTML = '<div class="spinner" style="width:20px;height:20px;border-width:2px;"></div>';
    } else {
        elements.sendBtn.innerHTML = langIsRTL() ? '<span class="send-icon">◀</span>' : '<span class="send-icon">➤</span>';
    }
}

function langIsRTL() {
    return currentLanguage === 'ar';
}

function hideWelcome() {
    const welcome = document.querySelector('.welcome-message');
    if (welcome) {
        welcome.style.display = 'none';
    }
}

function getWelcomeHTML() {
    return `
        <div class="welcome-message">
            <div class="welcome-icon">👋</div>
            <h2>Bienvenue !</h2>
            <p>Je suis votre assistant virtuel. Comment puis-je vous aider aujourd'hui ?</p>
            <div class="quick-actions">
                <button class="quick-btn" data-message="Problème de livraison">📦 Problème de livraison</button>
                <button class="quick-btn" data-message="Question facturation">💳 Question facturation</button>
                <button class="quick-btn" data-message="Faire une réclamation">⚠️ Faire une réclamation</button>
            </div>
        </div>
    `;
}

function scrollToBottom() {
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

function updateSessionIndicator() {
    elements.sessionIndicator.textContent = sessionId ? sessionId.substring(0, 8) + '...' : '-';
}

// ============================================
// Tickets Panel
// ============================================

function toggleTicketsPanel() {
    const panel = elements.ticketsPanel;
    const isOpen = panel.classList.contains('open');

    if (isOpen) {
        closeTicketsPanel();
    } else {
        panel.classList.add('open');
        loadTickets();
    }
}

function closeTicketsPanel() {
    elements.ticketsPanel.classList.remove('open');
}

function createTicketCard(ticket) {
    const priorityClass = ticket.priority.toLowerCase();
    const date = new Date(ticket.created_at).toLocaleDateString(currentLanguage === 'ar' ? 'ar-SA' : 'fr-FR');

    return `
        <div class="ticket-card priority-${priorityClass}">
            <div class="ticket-card-header">
                <span class="ticket-id">#${ticket.id}</span>
                <span class="ticket-priority ${priorityClass}">${ticket.priority}</span>
            </div>
            <div class="ticket-subject">${escapeHtml(ticket.subject)}</div>
            <div class="ticket-meta">
                <span>👤 ${escapeHtml(ticket.client_name)}</span>
                <span>📁 ${ticket.category}</span>
                <span>📅 ${date}</span>
            </div>
        </div>
    `;
}

// ============================================
// Ticket Modal
// ============================================

function showTicketModal(ticket) {
    const date = new Date(ticket.created_at).toLocaleString(currentLanguage === 'ar' ? 'ar-SA' : 'fr-FR');

    elements.ticketDetails.innerHTML = `
        <div class="ticket-detail-item">
            <span class="ticket-detail-label">ID</span>
            <span class="ticket-detail-value">#${ticket.id}</span>
        </div>
        <div class="ticket-detail-item">
            <span class="ticket-detail-label">Client</span>
            <span class="ticket-detail-value">${escapeHtml(ticket.client_name)}</span>
        </div>
        <div class="ticket-detail-item">
            <span class="ticket-detail-label">Category</span>
            <span class="ticket-detail-value">${ticket.category}</span>
        </div>
        <div class="ticket-detail-item">
            <span class="ticket-detail-label">Subject</span>
            <span class="ticket-detail-value">${escapeHtml(ticket.subject)}</span>
        </div>
        <div class="ticket-detail-item">
            <span class="ticket-detail-label">Priorité</span>
            <span class="ticket-detail-value">${ticket.priority}</span>
        </div>
        <div class="ticket-detail-item">
            <span class="ticket-detail-label">Date</span>
            <span class="ticket-detail-value">${date}</span>
        </div>
        <div class="ticket-detail-item" style="flex-direction: column;">
            <span class="ticket-detail-label">Description</span>
            <span class="ticket-detail-value" style="margin-top: 0.5rem;">${escapeHtml(ticket.description)}</span>
        </div>
    `;

    elements.ticketModal.classList.add('open');
}

function closeModal() {
    elements.ticketModal.classList.remove('open');
}

// ============================================
// Utility Functions
// ============================================

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

