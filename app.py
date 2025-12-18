from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
import sys

# Load environment variables
load_dotenv()
print("🔧 Loading environment variables...")

# Import config
import config

# Create Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = config.DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

print(f"📂 Database URI: {config.DATABASE_URI}")

# Enable CORS
CORS(app)

# Import database models
from database.models import (
    db, User, Conversation, UserStats, UserProfile, Goal,
    ConversationMemoryDB, UserInsight, ContextSnapshot
)

# Initialize database with app
db.init_app(app)

# Create all tables
with app.app_context():
    try:
        db.create_all()
        print("✅ Database tables created successfully!")
    except Exception as e:
        print(f"❌ Database error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

# Import AI utilities
try:
    from utils.ai_handler import get_ai_response, detect_persona_switch, get_feature_response
    print("✅ AI handler imported successfully!")
except Exception as e:
    print(f"❌ AI handler import error: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ==================== HELPER FUNCTIONS ====================

def auto_save_conversation_memory(user_id, message, response):
    """Automatically extract and save memory from conversations"""
    try:
        message_lower = message.lower()
        
        # Detect topics
        topic_keywords = {
            'resume': ['resume', 'cv'],
            'interview': ['interview', 'interviewing'],
            'salary': ['salary', 'compensation', 'pay'],
            'job_search': ['job search', 'applying', 'applications'],
            'networking': ['network', 'linkedin', 'connections'],
            'skills': ['skill', 'learn', 'course', 'certification']
        }
        
        for topic, keywords in topic_keywords.items():
            if any(kw in message_lower for kw in keywords):
                # Check if memory exists
                existing = ConversationMemoryDB.query.filter_by(
                    user_id=user_id,
                    memory_type='topic',
                    key=topic
                ).first()
                
                if existing:
                    existing.mentioned_count += 1
                    existing.last_mentioned = datetime.utcnow()
                else:
                    memory = ConversationMemoryDB(
                        user_id=user_id,
                        memory_type='topic',
                        key=topic,
                        value=message[:200]
                    )
                    db.session.add(memory)
        
        # Detect pain points
        pain_keywords = ['stuck', 'struggling', 'frustrated', 'confused', 'lost', 'worried']
        if any(kw in message_lower for kw in pain_keywords):
            memory = ConversationMemoryDB(
                user_id=user_id,
                memory_type='pain_point',
                key='career_challenge',
                value=message[:200]
            )
            db.session.add(memory)
        
        db.session.commit()
        
    except Exception as e:
        print(f"⚠️ Memory auto-save failed: {str(e)}")
        # Don't crash if memory save fails
        pass

# ==================== ROUTES START HERE ====================

@app.route('/')
def index():
    """Serve the main page"""
    print("📄 Serving index page")
    return render_template('index.html')

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    print("📝 Registration attempt")
    try:
        data = request.json
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        if not username or not email or not password:
            return jsonify({'success': False, 'error': 'All fields required'}), 400
        
        # Check existing users
        if User.query.filter_by(username=username).first():
            return jsonify({'success': False, 'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=email).first():
            return jsonify({'success': False, 'error': 'Email already registered'}), 400
        
        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        # Create user stats
        stats = UserStats(user_id=user.id)
        db.session.add(stats)
        
        # Create user profile
        profile = UserProfile(user_id=user.id)
        db.session.add(profile)
        
        db.session.commit()
        
        print(f"✅ User registered: {username}")
        
        return jsonify({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        })
        
    except Exception as e:
        print(f"❌ Registration error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login"""
    print("🔐 Login attempt")
    try:
        data = request.json
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'success': False, 'error': 'All fields required'}), 400
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
        
        stats = UserStats.query.filter_by(user_id=user.id).first()
        
        print(f"✅ User logged in: {username}")
        
        return jsonify({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            },
            'stats': {
                'level': stats.level if stats else 1,
                'xp': stats.xp if stats else 0,
                'streak': stats.streak if stats else 1
            }
        })
        
    except Exception as e:
        print(f"❌ Login error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    """Enhanced chat with automatic memory saving"""
    print("💬 Chat message received")
    try:
        data = request.json
        message = data.get('message', '').strip()
        user_id = data.get('user_id')
        current_persona = data.get('persona', 'coach')
        current_feature = data.get('feature', None)
        
        print(f"   User ID: {user_id}, Persona: {current_persona}, Feature: {current_feature}")
        print(f"   Message: {message[:50]}...")
        
        if not message or not user_id:
            return jsonify({'success': False, 'error': 'Invalid request'}), 400

        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        # Get AI response (now with enhanced memory and context)
        if current_feature:
            ai_response = get_feature_response(
                message=message,
                user_name=user.username,
                feature=current_feature,
                user_id=user.id
            )
        else:
            new_persona = detect_persona_switch(message)
            if new_persona:
                current_persona = new_persona

            ai_response = get_ai_response(
                message=message,
                user_name=user.username,
                persona=current_persona,
                user_id=user.id
            )

        # Save conversation
        conversation = Conversation(
            user_id=user.id,
            user_message=message,
            bot_response=ai_response,
            persona=current_persona,
            feature=current_feature,
            context_used=True,  # Now we always use context
            memory_referenced=True
        )
        db.session.add(conversation)

        # Auto-save memory from this conversation
        auto_save_conversation_memory(user_id, message, ai_response)

        # Update stats
        stats = UserStats.query.filter_by(user_id=user.id).first()
        if stats:
            xp_gain = 20 if current_feature else 5
            stats.xp = (stats.xp or 0) + xp_gain
            stats.level = stats.xp // 100 + 1
            stats.total_messages = (stats.total_messages or 0) + 1
            if current_feature:
                stats.features_used = (stats.features_used or 0) + 1

        db.session.commit()

        print(f"✅ Response sent: {len(ai_response)} chars")

        return jsonify({
            'success': True,
            'response': ai_response,
            'persona': current_persona,
            'stats': {
                'level': stats.level,
                'xp': stats.xp,
                'streak': stats.streak
            }
        })

    except Exception as e:
        print(f"❌ Chat error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/history/<int:user_id>', methods=['GET'])
def get_history(user_id):
    """Get conversation history"""
    print(f"📜 History requested for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        conversations = Conversation.query.filter_by(user_id=user_id)\
            .order_by(Conversation.timestamp.desc())\
            .limit(50)\
            .all()

        history = [{
            'user_message': conv.user_message,
            'bot_response': conv.bot_response,
            'persona': conv.persona,
            'feature': conv.feature,
            'timestamp': conv.timestamp.isoformat()
        } for conv in reversed(conversations)]

        print(f"✅ Returned {len(history)} messages")
        
        return jsonify({'success': True, 'history': history})

    except Exception as e:
        print(f"❌ History error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/profile/<int:user_id>', methods=['GET', 'POST'])
def user_profile(user_id):
    """Get or update user profile"""
    print(f"👤 Profile request for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        profile = UserProfile.query.filter_by(user_id=user_id).first()
        if not profile:
            profile = UserProfile(user_id=user_id)
            db.session.add(profile)
            db.session.commit()

        if request.method == 'POST':
            data = request.json
            profile.current_role = data.get('current_role', profile.current_role)
            profile.target_role = data.get('target_role', profile.target_role)
            profile.experience_years = data.get('experience_years', profile.experience_years)
            profile.skills = data.get('skills', profile.skills)
            profile.education = data.get('education', profile.education)
            profile.location = data.get('location', profile.location)
            profile.industry = data.get('industry', profile.industry)
            profile.company_size_preference = data.get('company_size_preference', profile.company_size_preference)
            profile.remote_preference = data.get('remote_preference', profile.remote_preference)
            profile.salary_expectation = data.get('salary_expectation', profile.salary_expectation)
            db.session.commit()

        return jsonify({
            'success': True,
            'profile': profile.to_dict()
        })

    except Exception as e:
        print(f"❌ Profile error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== GOAL ROUTES ====================

@app.route('/api/goals/<int:user_id>', methods=['GET'])
def get_goals(user_id):
    """Get all goals for a user"""
    print(f"📋 Goals requested for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        goals = Goal.query.filter_by(user_id=user_id)\
            .order_by(Goal.created_at.desc())\
            .all()

        goals_data = [goal.to_dict() for goal in goals]
        
        print(f"✅ Returned {len(goals_data)} goals")
        
        return jsonify({'success': True, 'goals': goals_data})

    except Exception as e:
        print(f"❌ Get goals error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/goals/<int:user_id>', methods=['POST'])
def create_goal(user_id):
    """Create a new goal"""
    print(f"➕ Creating goal for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        data = request.json
        title = data.get('title', '').strip()
        
        if not title:
            return jsonify({'success': False, 'error': 'Title is required'}), 400

        from datetime import datetime as dt
        
        target_date = None
        if data.get('target_date'):
            try:
                target_date = dt.strptime(data['target_date'], '%Y-%m-%d').date()
            except:
                pass

        goal = Goal(
            user_id=user_id,
            title=title,
            description=data.get('description', ''),
            target_date=target_date,
            status='active',
            progress=0
        )
        
        db.session.add(goal)
        db.session.commit()
        
        print(f"✅ Goal created: {title}")
        
        return jsonify({'success': True, 'goal': goal.to_dict()})

    except Exception as e:
        print(f"❌ Create goal error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/goals/<int:user_id>/<int:goal_id>', methods=['PUT'])
def update_goal(user_id, goal_id):
    """Update a goal"""
    print(f"📝 Updating goal {goal_id} for user {user_id}")
    try:
        goal = Goal.query.filter_by(id=goal_id, user_id=user_id).first()
        if not goal:
            return jsonify({'success': False, 'error': 'Goal not found'}), 404

        data = request.json
        
        if 'progress' in data:
            goal.progress = min(100, max(0, int(data['progress'])))
        
        if 'status' in data:
            goal.status = data['status']
            if data['status'] == 'completed':
                goal.progress = 100
                goal.completed_at = datetime.utcnow()
                
                # Update stats
                stats = UserStats.query.filter_by(user_id=user_id).first()
                if stats:
                    stats.goals_completed = (stats.goals_completed or 0) + 1
        
        db.session.commit()
        
        print(f"✅ Goal updated: {goal.title}")
        
        return jsonify({'success': True, 'goal': goal.to_dict()})

    except Exception as e:
        print(f"❌ Update goal error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/goals/<int:user_id>/<int:goal_id>', methods=['DELETE'])
def delete_goal(user_id, goal_id):
    """Delete a goal"""
    print(f"🗑️ Deleting goal {goal_id} for user {user_id}")
    try:
        goal = Goal.query.filter_by(id=goal_id, user_id=user_id).first()
        if not goal:
            return jsonify({'success': False, 'error': 'Goal not found'}), 404

        db.session.delete(goal)
        db.session.commit()
        
        print(f"✅ Goal deleted")
        
        return jsonify({'success': True})

    except Exception as e:
        print(f"❌ Delete goal error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== MEMORY & INSIGHTS ROUTES ====================

@app.route('/api/memory/<int:user_id>', methods=['GET'])
def get_user_memory(user_id):
    """Get user's conversation memory and patterns"""
    print(f"🧠 Memory requested for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Get all active memories
        memories = ConversationMemoryDB.query.filter_by(
            user_id=user_id, 
            is_active=True
        ).order_by(ConversationMemoryDB.mentioned_count.desc()).all()
        
        # Group by type
        memory_data = {
            'topics': [],
            'pain_points': [],
            'goals': [],
            'skills': [],
            'companies': [],
            'patterns': []
        }
        
        for memory in memories:
            memory_dict = memory.to_dict()
            memory_type = memory.memory_type
            if memory_type in memory_data:
                memory_data[memory_type + 's'].append(memory_dict)
        
        print(f"✅ Returned memory: {len(memories)} entries")
        
        return jsonify({
            'success': True,
            'memory': memory_data,
            'total_entries': len(memories)
        })

    except Exception as e:
        print(f"❌ Memory error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/insights/<int:user_id>', methods=['GET'])
def get_user_insights(user_id):
    """Get AI-generated insights about user's career journey"""
    print(f"💡 Insights requested for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Get recent actionable insights
        insights = UserInsight.query.filter_by(
            user_id=user_id,
            is_actionable=True
        ).order_by(
            UserInsight.priority.desc(),
            UserInsight.created_at.desc()
        ).limit(10).all()
        
        insights_data = [insight.to_dict() for insight in insights]
        
        print(f"✅ Returned {len(insights_data)} insights")
        
        return jsonify({
            'success': True,
            'insights': insights_data
        })

    except Exception as e:
        print(f"❌ Insights error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/insights/<int:user_id>/<int:insight_id>/address', methods=['POST'])
def mark_insight_addressed(user_id, insight_id):
    """Mark an insight as addressed"""
    print(f"✅ Marking insight {insight_id} as addressed")
    try:
        insight = UserInsight.query.filter_by(
            id=insight_id,
            user_id=user_id
        ).first()
        
        if not insight:
            return jsonify({'success': False, 'error': 'Insight not found'}), 404
        
        insight.has_been_addressed = True
        db.session.commit()
        
        return jsonify({'success': True, 'insight': insight.to_dict()})

    except Exception as e:
        print(f"❌ Error marking insight: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/context-snapshot/<int:user_id>', methods=['GET', 'POST'])
def context_snapshot(user_id):
    """Get or create context snapshot"""
    print(f"📸 Context snapshot for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        if request.method == 'GET':
            # Get most recent snapshot
            snapshot = ContextSnapshot.query.filter_by(user_id=user_id)\
                .order_by(ContextSnapshot.created_at.desc())\
                .first()
            
            if snapshot:
                return jsonify({
                    'success': True,
                    'snapshot': snapshot.to_dict()
                })
            else:
                return jsonify({
                    'success': True,
                    'snapshot': None,
                    'message': 'No snapshots yet'
                })
        
        elif request.method == 'POST':
            # Create new snapshot
            data = request.json
            
            snapshot = ContextSnapshot(
                user_id=user_id,
                summary=data.get('summary', ''),
                key_topics=data.get('key_topics', '[]'),
                current_focus=data.get('current_focus'),
                next_steps=data.get('next_steps'),
                snapshot_type=data.get('snapshot_type', 'automatic'),
                conversation_count=data.get('conversation_count', 0)
            )
            
            db.session.add(snapshot)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'snapshot': snapshot.to_dict()
            })

    except Exception as e:
        print(f"❌ Snapshot error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate-insight/<int:user_id>', methods=['POST'])
def generate_insight(user_id):
    """Generate a new AI insight about the user (now using Groq with openai/gpt-oss-120b)"""
    print(f"🔮 Generating insight for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        # Get recent conversations
        recent_convs = Conversation.query.filter_by(user_id=user_id)\
            .order_by(Conversation.timestamp.desc())\
            .limit(10)\
            .all()
        
        if not recent_convs:
            return jsonify({
                'success': False,
                'error': 'Not enough conversation history'
            }), 400
        
        # Get user profile
        profile = UserProfile.query.filter_by(user_id=user_id).first()
        
        # Build context for insight generation
        conv_text = "\n".join([
            f"User: {conv.user_message}\nBot: {conv.bot_response}"
            for conv in reversed(recent_convs[-5:])
        ])
        
        profile_text = ""
        if profile:
            profile_text = f"""
Profile:
- Current: {profile.current_role or 'Not specified'}
- Target: {profile.target_role or 'Not specified'}
- Experience: {profile.experience_years or 'Not specified'} years
- Skills: {profile.skills or 'Not specified'}
"""
        
        prompt = f"""Analyze this user's career journey and generate ONE key insight.

{profile_text}

Recent conversations:
{conv_text}

Provide your response ONLY as JSON:
{{
    "insight_type": "career_stage|skill_gap|behavior_pattern|progress",
    "title": "Brief title (max 50 chars)",
    "description": "Detailed insight (100-200 words)",
    "priority": "low|medium|high",
    "confidence_score": 0.0-1.0
}}

Focus on actionable insights they might not see themselves."""

        # Use Groq API with openai/gpt-oss-120b (replaces Gemini)
        from groq import Groq
        import json
        import re
        import os

        client = Groq(api_key=os.getenv("GROQ_API_KEY"))

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=1024
        )
        
        if response and response.choices[0].message.content:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response.choices[0].message.content, re.DOTALL)
            if json_match:
                insight_data = json.loads(json_match.group())
                
                # Create insight
                insight = UserInsight(
                    user_id=user_id,
                    insight_type=insight_data.get('insight_type', 'general'),
                    title=insight_data.get('title', 'Career Insight'),
                    description=insight_data.get('description', ''),
                    priority=insight_data.get('priority', 'medium'),
                    confidence_score=float(insight_data.get('confidence_score', 0.8))
                )
                
                db.session.add(insight)
                
                # Update stats
                stats = UserStats.query.filter_by(user_id=user_id).first()
                if stats:
                    stats.insights_generated = (stats.insights_generated or 0) + 1
                
                db.session.commit()
                
                return jsonify({
                    'success': True,
                    'insight': insight.to_dict()
                })
        
        return jsonify({
            'success': False,
            'error': 'Could not generate insight'
        }), 500

    except Exception as e:
        print(f"❌ Generate insight error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/memory-stats/<int:user_id>', methods=['GET'])
def get_memory_stats(user_id):
    """Get statistics about user's conversation memory"""
    print(f"📊 Memory stats for user {user_id}")
    try:
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Count memories by type
        total_memories = ConversationMemoryDB.query.filter_by(
            user_id=user_id, 
            is_active=True
        ).count()
        
        # Count insights
        total_insights = UserInsight.query.filter_by(user_id=user_id).count()
        actionable_insights = UserInsight.query.filter_by(
            user_id=user_id,
            is_actionable=True,
            has_been_addressed=False
        ).count()
        
        # Count snapshots
        total_snapshots = ContextSnapshot.query.filter_by(user_id=user_id).count()
        
        # Count total conversations
        total_conversations = Conversation.query.filter_by(user_id=user_id).count()
        
        # Get most discussed topics
        top_topics = db.session.query(
            ConversationMemoryDB.key,
            ConversationMemoryDB.mentioned_count
        ).filter_by(
            user_id=user_id,
            memory_type='topic',
            is_active=True
        ).order_by(
            ConversationMemoryDB.mentioned_count.desc()
        ).limit(5).all()
        
        stats = {
            'total_memories': total_memories,
            'total_insights': total_insights,
            'actionable_insights': actionable_insights,
            'total_snapshots': total_snapshots,
            'total_conversations': total_conversations,
            'top_topics': [
                {'topic': topic, 'count': count}
                for topic, count in top_topics
            ]
        }
        
        return jsonify({'success': True, 'stats': stats})

    except Exception as e:
        print(f"❌ Memory stats error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== DEBUG INFO ====================

print("\n" + "=" * 60)
print("📋 REGISTERED ROUTES:")
print("=" * 60)
for rule in app.url_map.iter_rules():
    if rule.endpoint != 'static':
        methods = ', '.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))
        print(f"  {rule.endpoint:30s} {rule.rule:40s} [{methods}]")
print("=" * 60 + "\n")

# ==================== RUN SERVER ====================

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 CAREER COSMOS - AI Career Counselor")
    print("=" * 60)
    print(f"🌐 Open: http://localhost:5000")
    print(f"📊 Debug Mode: ON")
    print("=" * 60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5010)