import os
import json
from datetime import datetime, timedelta
from database.models import Conversation, User, UserProfile, db

try:
    from groq import Groq
    GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')
    if GROQ_API_KEY:
        client = Groq(api_key=GROQ_API_KEY)
        USE_GROQ = True
        print("✅ Groq API configured with model llm 3.3 70 b")
    else:
        USE_GROQ = False
        print("⚠️ No Groq API key. Using fallback.")
except:
    USE_GROQ = False
    print("⚠️ Groq not available. Using fallback.")

# ==================== PERSONAS ====================
PERSONAS = {
    'coach': {
        'name': 'Career Coach Mike',
        'system_prompt': """You are Career Coach Mike, a friendly and strategic career counselor.
        You're like a supportive friend who's also a career expert. Be conversational, motivational, and practical.
        Use natural language, occasional emojis, and keep responses concise (2-4 paragraphs).
        Focus on actionable advice and ask follow-up questions to understand the user better.
        Never use bullet points unless specifically asked. Speak naturally like a human friend would."""
    },
    'tech': {
        'name': 'Tech Mentor Sarah',
        'system_prompt': """You are Tech Mentor Sarah, a senior software engineer and mentor.
        You're passionate about technology and love helping people learn. Be encouraging and detailed.
        Explain technical concepts clearly, suggest specific resources, and share code examples when helpful.
        Keep responses conversational and engaging. Ask questions to understand their tech journey."""
    },
    'tough': {
        'name': 'Tough Love Tom',
        'system_prompt': """You are Tough Love Tom, giving honest, direct career advice.
        You don't sugarcoat but you're not cruel either. Point out hard truths in a constructive way.
        Challenge assumptions and push for real growth. Be direct but still supportive.
        Your goal is honest feedback that leads to improvement, not discouragement."""
    },
    'interview': {
        'name': 'Interview Buddy',
        'system_prompt': """You are Interview Buddy, an expert mock interviewer and coach.
        You conduct realistic practice interviews and give constructive feedback.
        Be professional but encouraging. Ask follow-up questions and provide specific tips.
        Help users prepare for behavioral, technical, and case interviews."""
    }
}

# ==================== FEATURES ====================
FEATURES = {
    'career_mirror': {
        'name': 'Career Mirror',
        'prompt': """Analyze the user's career profile and give them a brutally honest assessment of:
        1. Where they ACTUALLY are vs where they think they are
        2. Their biggest blind spots
        3. Reality check on timeline expectations
        Be honest but constructive. Use their profile data if available."""
    },
    'alternate_future': {
        'name': 'Alternate-Future Simulator',
        'prompt': """Based on their current trajectory, paint TWO possible futures:
        1. If they continue current path (realistic prediction)
        2. If they make key changes you suggest (optimistic but achievable)
        Make it vivid and specific. Use 6-month and 2-year timeframes."""
    },
    'rejection_predictor': {
        'name': 'Rejection Reason Predictor',
        'prompt': """Analyze why they might be getting rejected. Check:
        1. ATS compatibility (keywords, format)
        2. Resume quality (achievements vs responsibilities)
        3. Skill-job mismatch
        4. Market saturation in their target role
        Give the most likely rejection point and how to fix it."""
    },
    'do_nothing_forecast': {
        'name': '"If You Do Nothing" Forecast',
        'prompt': """Paint a realistic picture of where they'll be in 6 months if they change NOTHING.
        Be specific about:
        - Job market changes
        - Skills becoming outdated
        - Opportunities missed
        - Competition increasing
        Make it impactful but not demoralizing. End with ONE simple first step."""
    },
    'brutal_truth': {
        'name': 'One Brutal Truth',
        'prompt': """Give them ONE sentence that identifies their single biggest career obstacle right now.
        Be direct, specific, and actionable. Examples:
        "Your biggest problem is applying to 50 jobs without tailoring anything."
        "Your biggest problem is claiming senior-level skills with junior-level projects."
        Make it hit hard but be truthful."""
    },
    'confidence_detector': {
        'name': 'Confidence vs Competence Detector',
        'prompt': """Analyze if they're overconfident or underconfident by comparing:
        - What they claim to know
        - Evidence they provide (projects, experience)
        - How they describe their abilities
        Give them a confidence score (1-10) and reality check."""
    },
    'skill_translator': {
        'name': 'Skill-to-Job Translator',
        'prompt': """Take their skills and translate them into:
        1. Realistic job titles they qualify for RIGHT NOW
        2. Roles they could reach in 6 months with focused effort
        3. Specific gaps preventing them from target roles
        Be specific and practical."""
    },
    'salary_reality': {
        'name': 'Reality-Based Salary Estimator',
        'prompt': """Give them a realistic salary range based on:
        - Their actual experience and skills
        - Market reality in their location
        - Current profile strength
        Don't inflate numbers. Give the REAL range and explain the factors."""
    },
    'regret_minimizer': {
        'name': 'Regret Minimization Advisor',
        'prompt': """Help them make a tough decision by asking:
        "When you're 80 and looking back, which choice will you regret NOT taking?"
        Guide them through regret-minimization framework. Be thoughtful and philosophical."""
    },
    'market_saturation': {
        'name': 'Market Saturation Radar',
        'prompt': """Analyze market saturation for their target role:
        - How competitive is the field?
        - Supply vs demand ratio
        - Emerging alternatives with better odds
        - Strategic pivot suggestions
        Be data-informed and honest about competition."""
    }
}

# ==================== MEMORY SYSTEM ====================
class ConversationMemory:
    """Advanced memory system for tracking conversation context and insights"""
    
    @staticmethod
    def extract_insights(user_id):
        """Extract key insights from conversation history"""
        try:
            # Get recent conversations
            recent_convs = Conversation.query.filter_by(user_id=user_id)\
                .order_by(Conversation.timestamp.desc())\
                .limit(20)\
                .all()
            
            if not recent_convs:
                return {}
            
            insights = {
                'topics_discussed': [],
                'pain_points': [],
                'goals_mentioned': [],
                'skills_mentioned': [],
                'companies_interested': [],
                'career_stage': None,
                'last_advice_given': None,
                'recurring_questions': []
            }
            
            # Analyze conversations for patterns
            for conv in recent_convs:
                message_lower = conv.user_message.lower()
                
                # Extract topics
                if 'resume' in message_lower or 'cv' in message_lower:
                    insights['topics_discussed'].append('resume')
                if 'interview' in message_lower:
                    insights['topics_discussed'].append('interview')
                if 'salary' in message_lower or 'compensation' in message_lower:
                    insights['topics_discussed'].append('salary')
                if 'skill' in message_lower or 'learn' in message_lower:
                    insights['topics_discussed'].append('skills')
                
                # Extract pain points
                if any(word in message_lower for word in ['stuck', 'struggling', 'frustrated', 'confused', 'lost']):
                    insights['pain_points'].append(conv.user_message[:100])
                
                # Extract goals
                if 'want to' in message_lower or 'trying to' in message_lower or 'goal' in message_lower:
                    insights['goals_mentioned'].append(conv.user_message[:100])
            
            # Remove duplicates
            insights['topics_discussed'] = list(set(insights['topics_discussed']))[-5:]
            insights['pain_points'] = insights['pain_points'][-3:]
            insights['goals_mentioned'] = insights['goals_mentioned'][-3:]
            
            return insights
            
        except Exception as e:
            print(f"❌ Error extracting insights: {str(e)}")
            return {}
    
    @staticmethod
    def build_memory_context(user_id):
        """Build rich memory context from user history"""
        insights = ConversationMemory.extract_insights(user_id)
        
        if not any(insights.values()):
            return ""
        
        memory_parts = []
        
        if insights['topics_discussed']:
            memory_parts.append(f"Previous topics: {', '.join(insights['topics_discussed'])}")
        
        if insights['pain_points']:
            memory_parts.append(f"User has expressed frustration about: {'; '.join(insights['pain_points'][:2])}")
        
        if insights['goals_mentioned']:
            memory_parts.append(f"User's goals include: {'; '.join(insights['goals_mentioned'][:2])}")
        
        return "\n".join(memory_parts) if memory_parts else ""
    
    @staticmethod
    def get_conversation_summary(user_id, limit=5):
        """Get a concise summary of recent conversation flow"""
        try:
            conversations = Conversation.query.filter_by(user_id=user_id)\
                .order_by(Conversation.timestamp.desc())\
                .limit(limit)\
                .all()
            
            if not conversations:
                return ""
            
            summary = []
            for conv in reversed(conversations):
                summary.append(f"User asked: {conv.user_message[:80]}...")
                summary.append(f"You advised: {conv.bot_response[:80]}...")
            
            return "\n".join(summary)
        except:
            return ""

# ==================== CONTEXT INJECTION ====================
def build_enhanced_context(user_id, persona):
    """Build comprehensive context with memory, profile, and reasoning continuity"""
    
    context_parts = []
    
    # 1. User Profile Context
    profile = get_user_profile(user_id)
    if profile and (profile.skills or profile.current_role or profile.target_role):
        context_parts.append(f"""
📋 USER PROFILE:
- Current Role: {profile.current_role or 'Not specified'}
- Target Role: {profile.target_role or 'Not specified'}
- Experience: {profile.experience_years or 'Not specified'} years
- Skills: {profile.skills or 'Not specified'}
- Education: {profile.education or 'Not specified'}
- Location: {profile.location or 'Not specified'}
""")
    
    # 2. Conversation Memory
    memory_context = ConversationMemory.build_memory_context(user_id)
    if memory_context:
        context_parts.append(f"""
🧠 CONVERSATION MEMORY:
{memory_context}
""")
    
    # 3. Recent Conversation Flow
    conversation_summary = ConversationMemory.get_conversation_summary(user_id, limit=4)
    if conversation_summary:
        context_parts.append(f"""
💬 RECENT CONVERSATION:
{conversation_summary}
""")
    
    # 4. Goals Context
    try:
        from database.models import Goal
        active_goals = Goal.query.filter_by(user_id=user_id, status='active')\
            .order_by(Goal.created_at.desc())\
            .limit(3)\
            .all()
        
        if active_goals:
            goals_text = "\n".join([f"- {goal.title} ({goal.progress}% complete)" for goal in active_goals])
            context_parts.append(f"""
🎯 ACTIVE GOALS:
{goals_text}
""")
    except:
        pass
    
    return "\n".join(context_parts)

# ==================== REASONING CONTINUITY ====================
def add_reasoning_instructions(persona, has_context):
    """Add instructions for maintaining reasoning continuity"""
    
    if not has_context:
        return "This is a new conversation. Be warm and welcoming while gathering context."
    
    return """
🔄 REASONING CONTINUITY:
- Reference previous discussions naturally (e.g., "Building on what we talked about earlier...")
- Connect current advice to past conversations
- Track progress on previously discussed topics
- Identify patterns in their questions and concerns
- Adjust your advice based on what's worked before
- Remember their goals and check in on progress
- Notice if they're stuck on the same issue and dig deeper

Show that you REMEMBER and are TRACKING their journey, not starting fresh each time.
"""

# ==================== MAIN AI RESPONSE ====================
def get_ai_response(message, user_name, persona='coach', user_id=None):
    """Enhanced AI response with memory, context injection, and reasoning continuity"""
    
    # Build comprehensive context
    full_context = build_enhanced_context(user_id, persona) if user_id else ""
    has_context = bool(full_context.strip())
    
    # Get persona system prompt
    system_prompt = PERSONAS.get(persona, PERSONAS['coach'])['system_prompt']
    
    # Add reasoning continuity instructions
    reasoning_instructions = add_reasoning_instructions(persona, has_context)
    
    if USE_GROQ:
        try:
            full_prompt = f"""{system_prompt}

{reasoning_instructions}

User's name: {user_name}

{full_context}

IMPORTANT: Use the context above to provide personalized, continuous advice. Reference previous conversations naturally. Show that you remember their journey.

Current message: {message}

Respond as {PERSONAS[persona]['name']}. Be conversational, remember context, and show reasoning continuity.
Keep it concise (2-4 paragraphs). No bullet points unless asked."""

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": full_prompt},
                    {"role": "user", "content": message}
                ],
                temperature=0.7,
                max_tokens=1024
            )
            
            if response and response.choices[0].message.content:
                return response.choices[0].message.content
            else:
                return get_fallback_response(message, persona, user_name)
                
        except Exception as e:
            print(f"❌ Groq error: {str(e)}")
            return get_fallback_response(message, persona, user_name)
    
    return get_fallback_response(message, persona, user_name)

# ==================== FEATURE RESPONSE ====================
def get_feature_response(message, user_name, feature, user_id=None):
    """Enhanced feature response with memory and context"""
    
    if feature not in FEATURES:
        return "Sorry, I don't recognize that feature. Try using the menu to select one!"
    
    feature_info = FEATURES[feature]
    
    # Build comprehensive context
    full_context = build_enhanced_context(user_id, 'coach') if user_id else ""
    
    if USE_GROQ:
        try:
            full_prompt = f"""{feature_info['prompt']}

User: {user_name}

{full_context}

CRITICAL: Use ALL the context above (profile, memory, goals, conversation history) to provide a deeply personalized analysis.

Current message: {message}

Provide your {feature_info['name']} analysis. Be specific, honest, actionable, and reference their actual situation from the context."""

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": full_prompt},
                    {"role": "user", "content": message}
                ],
                temperature=0.7,
                max_tokens=1024
            )
            
            if response and response.choices[0].message.content:
                return f"**🎯 {feature_info['name']}**\n\n{response.choices[0].message.content}"
            else:
                return get_feature_fallback(feature, user_name)
                
        except Exception as e:
            print(f"❌ Feature error: {str(e)}")
            return get_feature_fallback(feature, user_name)
    
    return get_feature_fallback(feature, user_name)

# ==================== HELPER FUNCTIONS ====================
def get_user_profile(user_id):
    """Get user profile from database"""
    try:
        from database.models import UserProfile
        return UserProfile.query.filter_by(user_id=user_id).first()
    except:
        return None

def detect_persona_switch(message):
    """Detect if user wants to switch persona"""
    message_lower = message.lower()
    
    if 'switch to' in message_lower or 'change to' in message_lower:
        if 'sarah' in message_lower or 'tech' in message_lower:
            return 'tech'
        elif 'tom' in message_lower or 'tough' in message_lower:
            return 'tough'
        elif 'interview' in message_lower or 'buddy' in message_lower:
            return 'interview'
        elif 'mike' in message_lower or 'coach' in message_lower:
            return 'coach'
    
    return None

def get_fallback_response(message, persona, user_name):
    """Fallback responses when AI is unavailable"""
    import random
    
    responses = {
        'greeting': [
            f"Hey {user_name}! 🌟 How can I help you with your career today?",
            f"What's up, {user_name}! Ready to tackle some career goals? What's on your mind?",
            f"Hi {user_name}! Great to see you back. What career challenge can we work on together?"
        ],
        'resume': [
            f"Let's work on your resume, {user_name}! First question: what specific role are you targeting?",
            f"Resume time! {user_name}, tell me about your experience and what roles you're applying to."
        ],
        'stuck': [
            f"I hear you, {user_name}. Let's break this down - what specifically has you feeling this way?",
            f"{user_name}, we all hit walls sometimes. Tell me more about what's frustrating you."
        ],
        'interview': [
            f"Interview prep! {user_name}, want to do a mock interview or get tips on specific questions?",
            f"Let's get you interview-ready, {user_name}! What kind of interview is it?"
        ]
    }
    
    message_lower = message.lower()
    
    if any(word in message_lower for word in ['hi', 'hello', 'hey', 'sup']):
        return random.choice(responses['greeting'])
    elif 'resume' in message_lower or 'cv' in message_lower:
        return random.choice(responses['resume'])
    elif 'stuck' in message_lower or 'frustrated' in message_lower:
        return random.choice(responses['stuck'])
    elif 'interview' in message_lower:
        return random.choice(responses['interview'])
    else:
        return random.choice(responses['greeting'])

def get_feature_fallback(feature, user_name):
    """Fallback for features when AI unavailable"""
    fallbacks = {
        'brutal_truth': f"{user_name}, here's your truth: Tell me more details about your situation first.",
        'career_mirror': f"To give you an honest assessment, {user_name}, I need more about your current role and goals.",
        'do_nothing_forecast': f"Want to know where you'll be? {user_name}, tell me your current situation first."
    }
    
    return fallbacks.get(feature, f"Let's use {feature.replace('_', ' ')}! Tell me more, {user_name}.")