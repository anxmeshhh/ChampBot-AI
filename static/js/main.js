// ==================== GLOBAL STATE ====================
let currentUser = null;
let currentPersona = 'coach';
let currentFeature = null;
let userStats = { level: 1, xp: 0, streak: 1 };

const personas = {
    coach: { name: 'Career Coach Mike', icon: '💼' },
    tech: { name: 'Tech Mentor Sarah', icon: '🧑‍💻' },
    tough: { name: 'Tough Love Tom', icon: '😤' },
    interview: { name: 'Interview Buddy', icon: '🤝' }
};

const features = {
    career_mirror: '🪞 Career Mirror',
    brutal_truth: '💥 One Brutal Truth',
    confidence_detector: '🎯 Confidence Detector',
    rejection_predictor: '❌ Rejection Predictor',
    alternate_future: '🔮 Alternate-Future',
    do_nothing_forecast: '⏳ "Do Nothing" Forecast',
    skill_translator: '🔄 Skill Translator',
    salary_reality: '💰 Salary Reality',
    market_saturation: '📊 Market Saturation',
    regret_minimizer: '🤔 Regret Minimizer'
};

// ==================== INITIALIZATION ====================
document.addEventListener('DOMContentLoaded', () => {
    createFloatingStars();
    initializeEventListeners();
    checkSession();
});

function createFloatingStars() {
    const container = document.getElementById('starsContainer');
    for (let i = 0; i < 50; i++) {
        const star = document.createElement('div');
        star.className = 'star';
        star.style.left = Math.random() * 100 + '%';
        star.style.top = Math.random() * 100 + '%';
        star.style.animationDelay = Math.random() * 3 + 's';
        star.style.animationDuration = (2 + Math.random() * 3) + 's';
        container.appendChild(star);
    }
}

// ==================== EVENT LISTENERS ====================
function initializeEventListeners() {
    // Auth forms
    document.getElementById('loginForm').addEventListener('submit', handleLogin);
    document.getElementById('signupForm').addEventListener('submit', handleSignup);
    document.getElementById('showSignup').addEventListener('click', showSignup);
    document.getElementById('showLogin').addEventListener('click', showLogin);

    // Chat
    document.getElementById('sendButton').addEventListener('click', handleSendMessage);
    document.getElementById('messageInput').addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
        }
    });
    document.getElementById('messageInput').addEventListener('input', () => {
        document.getElementById('sendButton').disabled = !document.getElementById('messageInput').value.trim();
    });

    // Hamburger menu
    document.getElementById('hamburgerBtn').addEventListener('click', toggleSidebar);
    document.getElementById('closeSidebar').addEventListener('click', toggleSidebar);

    // Feature buttons
    document.querySelectorAll('.feature-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const feature = btn.getAttribute('data-feature');
            activateFeature(feature);
        });
    });
}

// ==================== AUTHENTICATION ====================
function showSignup(e) {
    if (e) e.preventDefault();
    document.getElementById('loginBox').style.display = 'none';
    document.getElementById('signupBox').style.display = 'block';
    document.getElementById('signupError').style.display = 'none';
}

function showLogin(e) {
    if (e) e.preventDefault();
    document.getElementById('signupBox').style.display = 'none';
    document.getElementById('loginBox').style.display = 'block';
    document.getElementById('authError').style.display = 'none';
}

async function handleLogin(e) {
    e.preventDefault();
    
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value;

    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();

        if (data.success) {
            currentUser = data.user;
            userStats = data.stats;
            localStorage.setItem('career_cosmos_user', JSON.stringify(currentUser));
            startChat();
        } else {
            showError('authError', data.error);
        }
    } catch (error) {
        showError('authError', 'Connection error. Please try again.');
    }
}

async function handleSignup(e) {
    e.preventDefault();
    
    const username = document.getElementById('signupUsername').value.trim();
    const email = document.getElementById('signupEmail').value.trim();
    const password = document.getElementById('signupPassword').value;

    if (password.length < 6) {
        showError('signupError', 'Password must be at least 6 characters');
        return;
    }

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, email, password })
        });

        const data = await response.json();

        if (data.success) {
            currentUser = data.user;
            localStorage.setItem('career_cosmos_user', JSON.stringify(currentUser));
            startChat();
        } else {
            showError('signupError', data.error);
        }
    } catch (error) {
        showError('signupError', 'Connection error. Please try again.');
    }
}

function showError(elementId, message) {
    const errorElement = document.getElementById(elementId);
    errorElement.textContent = message;
    errorElement.style.display = 'block';
}

function checkSession() {
    const savedUser = localStorage.getItem('career_cosmos_user');
    if (savedUser) {
        try {
            currentUser = JSON.parse(savedUser);
            // Verify user still exists by attempting to load history
            fetch(`/api/history/${currentUser.id}`)
                .then(response => {
                    if (response.ok) {
                        startChat();
                    } else {
                        // User doesn't exist anymore, clear storage
                        localStorage.removeItem('career_cosmos_user');
                        console.log('Previous session invalid, please login again');
                    }
                })
                .catch(() => {
                    localStorage.removeItem('career_cosmos_user');
                });
        } catch (e) {
            localStorage.removeItem('career_cosmos_user');
        }
    }
}

// ==================== START CHAT ====================
function startChat() {
    document.getElementById('authScreen').style.display = 'none';
    document.getElementById('chatScreen').style.display = 'flex';
    
    updateStatsDisplay();
    loadChatHistory();

    setTimeout(() => {
        showTypingIndicator();
        setTimeout(() => {
            hideTypingIndicator();
            addBotMessage(
                `Welcome back, ${currentUser.username}! 🚀 I'm your AI Career Guide, ready to help you reach the stars!\n\nI've got some POWERFUL features in the menu (☰ top-left) that can give you real insights:\n\n🪞 Career Mirror - See yourself honestly\n💥 One Brutal Truth - Your biggest obstacle\n🔮 Alternate-Future - Two possible paths\n⏳ "Do Nothing" Forecast - What happens if you wait\n\nPlus personas for different advice styles! Just say "Switch to Sarah" for tech help, "Switch to Tom" for tough love, or "Switch to Interview Buddy" for mock interviews.\n\nWhat's on your mind today?`
            );
        }, 1500);
    }, 500);

    document.getElementById('messageInput').focus();
}

async function loadChatHistory() {
    try {
        const response = await fetch(`/api/history/${currentUser.id}`);
        const data = await response.json();
        
        if (data.success && data.history && data.history.length > 0) {
            data.history.slice(-10).forEach(msg => {
                addUserMessage(msg.user_message, false);
                addBotMessage(msg.bot_response, false);
            });
        }
    } catch (error) {
        console.error('Error loading history:', error);
        // Don't show error to user, just continue
    }
}

// ==================== SIDEBAR ====================
function toggleSidebar() {
    const sidebar = document.getElementById('sidebarMenu');
    sidebar.classList.toggle('active');
}

function activateFeature(feature) {
    currentFeature = feature;
    toggleSidebar();
    
    const featureName = features[feature];
    addBotMessage(`✨ **${featureName} Activated!**\n\nTell me about your career situation and I'll give you real insights using this tool. The more details you share, the better my analysis will be!`);
    
    document.getElementById('messageInput').focus();
}

// ==================== SEND MESSAGE ====================
async function handleSendMessage() {
    const messageInput = document.getElementById('messageInput');
    const message = messageInput.value.trim();

    if (!message) return;

    addUserMessage(message);
    messageInput.value = '';
    showTypingIndicator();

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                user_id: currentUser.id,
                persona: currentPersona,
                feature: currentFeature
            })
        });

        const data = await response.json();
        hideTypingIndicator();

        if (data.success) {
            if (data.persona && data.persona !== currentPersona) {
                currentPersona = data.persona;
                updatePersonaDisplay();
            }

            if (data.stats) {
                userStats = data.stats;
                updateStatsDisplay();
            }

            addBotMessage(data.response);
            
            // Reset feature after use
            if (currentFeature) {
                currentFeature = null;
            }
        } else {
            addBotMessage("Oops! Something went wrong. Please try again.");
        }
    } catch (error) {
        console.error('Error:', error);
        hideTypingIndicator();
        addBotMessage("Connection error. Please check your internet and try again.");
    }
}

// ==================== MESSAGE DISPLAY ====================
function addUserMessage(text, scroll = true) {
    const container = document.getElementById('messagesContainer');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user';
    messageDiv.innerHTML = `
        <div class="message-avatar">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                <circle cx="12" cy="7" r="4"/>
            </svg>
        </div>
        <div class="message-content">
            <div class="message-header">
                <span class="message-sender">${currentUser.username}</span>
            </div>
            <div class="message-text">${escapeHtml(text)}</div>
        </div>
    `;
    container.appendChild(messageDiv);
    if (scroll) scrollToBottom();
}

function addBotMessage(text, scroll = true) {
    const container = document.getElementById('messagesContainer');
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot';
    messageDiv.innerHTML = `
        <div class="message-avatar">
            <span class="bot-emoji">${personas[currentPersona].icon}</span>
        </div>
        <div class="message-content">
            <div class="message-header">
                <span class="message-sender">${personas[currentPersona].name}</span>
            </div>
            <div class="message-text">${formatMessage(text)}</div>
        </div>
    `;
    container.appendChild(messageDiv);
    if (scroll) scrollToBottom();
}

function showTypingIndicator() {
    const container = document.getElementById('messagesContainer');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot';
    typingDiv.id = 'typingIndicator';
    typingDiv.innerHTML = `
        <div class="message-avatar">
            <span class="bot-emoji">${personas[currentPersona].icon}</span>
        </div>
        <div class="message-content">
            <div class="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    container.appendChild(typingDiv);
    scrollToBottom();
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.remove();
}

// ==================== UTILITY FUNCTIONS ====================
function formatMessage(text) {
    text = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    text = text.replace(/\n/g, '<br>');
    return text;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function scrollToBottom() {
    const container = document.getElementById('messagesContainer');
    setTimeout(() => {
        container.scrollTop = container.scrollHeight;
    }, 100);
}

function updatePersonaDisplay() {
    document.getElementById('currentPersona').textContent = 
        `${personas[currentPersona].icon} ${personas[currentPersona].name}`;
}

function updateStatsDisplay() {
    document.getElementById('userLevel').textContent = userStats.level;
    document.getElementById('userXP').textContent = userStats.xp;
    document.getElementById('userStreak').textContent = userStats.streak;
}

// ==================== GOALS SYSTEM (FIXED - USING localStorage) ====================

// Initialize goal system
document.addEventListener('DOMContentLoaded', () => {
    initializeGoalSystem();
});

function initializeGoalSystem() {
    const viewGoalsBtn = document.getElementById('viewGoalsBtn');
    if (viewGoalsBtn) {
        viewGoalsBtn.addEventListener('click', () => {
            toggleSidebar();
            showGoalModal();
        });
    }

    const closeBtn = document.getElementById('closeGoalModal');
    if (closeBtn) closeBtn.addEventListener('click', closeGoalModal);

    const modalOverlay = document.getElementById('goalModal');
    if (modalOverlay) {
        modalOverlay.addEventListener('click', (e) => {
            if (e.target === modalOverlay) closeGoalModal();
        });
    }

    const addGoalFromListBtn = document.getElementById('addGoalFromList');
    if (addGoalFromListBtn) addGoalFromListBtn.addEventListener('click', showGoalForm);

    const cancelBtn = document.getElementById('cancelGoalForm');
    if (cancelBtn) {
        cancelBtn.addEventListener('click', () => {
            document.getElementById('goalForm').reset();
            showGoalsList();
        });
    }

    const goalForm = document.getElementById('goalForm');
    if (goalForm) goalForm.addEventListener('submit', handleGoalSubmit);
}

// ==================== MODAL DISPLAY ====================

function showGoalModal() {
    document.getElementById('goalModal').style.display = 'flex';
    loadGoals();
    showGoalsList();
}

function closeGoalModal() {
    document.getElementById('goalModal').style.display = 'none';
    document.getElementById('goalForm').reset();
}

function showGoalsList() {
    document.getElementById('goalsListView').style.display = 'block';
    document.getElementById('goalFormView').style.display = 'none';
    document.getElementById('goalModalTitle').textContent = '🎯 My Career Goals';
}

function showGoalForm() {
    document.getElementById('goalsListView').style.display = 'none';
    document.getElementById('goalFormView').style.display = 'block';
    document.getElementById('goalModalTitle').textContent = '➕ Add New Goal';
    document.getElementById('goalTitle').focus();
}

// ==================== LOAD GOALS ====================

function loadGoals() {
    const goalsList = document.getElementById('goalsList');

    goalsList.innerHTML = `
        <div style="text-align: center; padding: 2rem; color: rgba(255,255,255,0.6);">
            <div style="font-size: 2rem; margin-bottom: 1rem;">⏳</div>
            <p>Loading your goals...</p>
        </div>
    `;

    if (!currentUser || !currentUser.id) {
        goalsList.innerHTML = `
            <div class="empty-goals">
                <p style="color: #ff4757;">Please log in to view goals</p>
            </div>
        `;
        return;
    }

    const storageKey = `goals_${currentUser.id}`;
    const stored = localStorage.getItem(storageKey);
    const goals = stored ? JSON.parse(stored) : [];

    if (goals.length > 0) {
        goalsList.innerHTML = goals.map(goal => createGoalHTML(goal)).join('');
        attachGoalEventListeners();
    } else {
        goalsList.innerHTML = `
            <div class="empty-goals">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                    <path d="M12 6v6l4 2"/>
                </svg>
                <h3>No goals yet!</h3>
                <p>Start by adding your first career goal.</p>
            </div>
        `;
    }
}

// ==================== CREATE GOAL HTML ====================

function createGoalHTML(goal) {
    const statusClass = goal.status === 'completed' ? 'completed' : 'active';
    const statusText = goal.status === 'completed' ? '✅ Completed' : '🎯 Active';
    const targetDate = goal.target_date 
        ? new Date(goal.target_date).toLocaleDateString() 
        : 'No deadline';

    return `
        <div class="goal-item ${statusClass}" data-goal-id="${goal.id}">
            <div class="goal-header">
                <div>
                    <div class="goal-title">${escapeHtml(goal.title)}</div>
                    ${goal.description ? `<div class="goal-description">${escapeHtml(goal.description)}</div>` : ''}
                </div>
                <span class="goal-status ${statusClass}">${statusText}</span>
            </div>

            ${goal.status !== 'completed' ? `
                <div style="margin: 0.8rem 0;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 0.4rem;">
                        <span style="color: #FFD700; font-size: 0.9rem;">Progress: <span class="progress-value">${goal.progress}%</span></span>
                    </div>
                    <div class="goal-progress-bar">
                        <div class="goal-progress-fill" style="width: ${goal.progress}%"></div>
                    </div>
                    <input type="range" min="0" max="100" value="${goal.progress}" 
                           class="goal-progress-slider" data-goal-id="${goal.id}">
                </div>
            ` : ''}

            <div class="goal-meta">
                <span class="goal-date">📅 ${targetDate}</span>
                <div class="goal-actions">
                    ${goal.status !== 'completed' ? 
                        `<button class="goal-action-btn complete" data-action="complete" data-goal-id="${goal.id}">✓ Complete</button>` : ''}
                    <button class="goal-action-btn delete" data-action="delete" data-goal-id="${goal.id}">🗑️ Delete</button>
                </div>
            </div>
        </div>
    `;
}

// ==================== EVENT LISTENERS FOR GOALS ====================

function attachGoalEventListeners() {
    // Progress sliders - live update
    document.querySelectorAll('.goal-progress-slider').forEach(slider => {
        slider.addEventListener('input', (e) => {
            const progress = e.target.value;
            const goalItem = e.target.closest('.goal-item');
            const fill = goalItem.querySelector('.goal-progress-fill');
            const valueText = goalItem.querySelector('.progress-value');
            if (fill) fill.style.width = progress + '%';
            if (valueText) valueText.textContent = progress + '%';
        });

        slider.addEventListener('change', (e) => {
            const goalId = e.target.dataset.goalId;
            const progress = parseInt(e.target.value);
            updateGoalProgress(goalId, progress);
        });
    });

    // Complete / Delete buttons
    document.querySelectorAll('.goal-action-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const goalId = e.target.dataset.goalId;
            const action = e.target.dataset.action;
            if (action === 'complete') completeGoal(goalId);
            else if (action === 'delete') deleteGoal(goalId);
        });
    });
}

// ==================== CREATE NEW GOAL ====================

function handleGoalSubmit(e) {
    e.preventDefault();

    const title = document.getElementById('goalTitle').value.trim();
    const description = document.getElementById('goalDescription').value.trim();
    const targetDate = document.getElementById('goalTargetDate').value;

    if (!title) {
        alert('Please enter a goal title');
        return;
    }

    const submitBtn = e.target.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.innerHTML = '💾 Saving...';
    submitBtn.disabled = true;

    try {
        if (!currentUser || !currentUser.id) throw new Error('Not logged in');

        const storageKey = `goals_${currentUser.id}`;
        const stored = localStorage.getItem(storageKey);
        const goals = stored ? JSON.parse(stored) : [];

        const newGoal = {
            id: Date.now(),
            title,
            description,
            target_date: targetDate,
            status: 'active',
            progress: 0,
            created_at: new Date().toISOString()
        };

        goals.push(newGoal);
        localStorage.setItem(storageKey, JSON.stringify(goals));

        document.getElementById('goalForm').reset();
        showGoalsList();
        loadGoals();

        addBotMessage(`🎯 Awesome! I've added "${title}" to your goals. Let's crush it together! What's your first step?`);
        showToast('Goal added successfully!', 'success');

    } catch (err) {
        console.error('Error creating goal:', err);
        alert('Failed to save goal: ' + err.message);
    } finally {
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    }
}

// ==================== UPDATE PROGRESS ====================

function updateGoalProgress(goalId, progress) {
    try {
        const storageKey = `goals_${currentUser.id}`;
        const stored = localStorage.getItem(storageKey);
        if (!stored) return;

        const goals = JSON.parse(stored);
        const goal = goals.find(g => g.id == goalId);
        if (goal) {
            goal.progress = progress;
            goal.updated_at = new Date().toISOString();
            localStorage.setItem(storageKey, JSON.stringify(goals));
        }
    } catch (err) {
        console.error('Error updating progress:', err);
        showToast('Failed to update progress', 'error');
    }
}

// ==================== COMPLETE GOAL ====================

function completeGoal(goalId) {
    if (!confirm('Mark this goal as completed? 🎉')) return;

    try {
        const storageKey = `goals_${currentUser.id}`;
        const stored = localStorage.getItem(storageKey);
        if (!stored) return;

        const goals = JSON.parse(stored);
        const goalIndex = goals.findIndex(g => g.id == goalId);
        if (goalIndex === -1) return;

        goals[goalIndex].status = 'completed';
        goals[goalIndex].progress = 100;
        goals[goalIndex].completed_at = new Date().toISOString();

        localStorage.setItem(storageKey, JSON.stringify(goals));
        loadGoals();

        addBotMessage(`🎉 Huge congrats on completing "${goals[goalIndex].title}"! You're making real progress. What's next?`);
        showToast('Goal completed! 🎉', 'success');

    } catch (err) {
        console.error('Error completing goal:', err);
        showToast('Failed to complete goal', 'error');
    }
}

// ==================== DELETE GOAL ====================

function deleteGoal(goalId) {
    if (!confirm('Delete this goal permanently?')) return;

    try {
        const storageKey = `goals_${currentUser.id}`;
        const stored = localStorage.getItem(storageKey);
        if (!stored) return;

        let goals = JSON.parse(stored);
        goals = goals.filter(g => g.id != goalId);

        localStorage.setItem(storageKey, JSON.stringify(goals));
        loadGoals();
        showToast('Goal deleted', 'info');

    } catch (err) {
        console.error('Error deleting goal:', err);
        showToast('Failed to delete goal', 'error');
    }
}

// ==================== TOAST NOTIFICATION ====================

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.style.cssText = `
        position: fixed; top: 20px; right: 20px; z-index: 10000;
        background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#f44336' : '#2196F3'};
        color: white; padding: 1rem 1.5rem; border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3); font-weight: 600;
        transform: translateX(400px); transition: transform 0.3s ease;
    `;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => toast.style.transform = 'translateX(0)', 10);
    setTimeout(() => {
        toast.style.transform = 'translateX(400px)';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}