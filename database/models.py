from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    """User model with authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_active = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    conversations = db.relationship('Conversation', backref='user', lazy=True, cascade='all, delete-orphan')
    stats = db.relationship('UserStats', backref='user', uselist=False, cascade='all, delete-orphan')
    profile = db.relationship('UserProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    goals = db.relationship('Goal', backref='user', lazy=True, cascade='all, delete-orphan')
    skills = db.relationship('Skill', backref='user', lazy=True, cascade='all, delete-orphan')
    documents = db.relationship('Document', backref='user', lazy=True, cascade='all, delete-orphan')
    
    # NEW: Memory System Relationships
    memories = db.relationship('ConversationMemoryDB', backref='user', lazy=True, cascade='all, delete-orphan')
    insights = db.relationship('UserInsight', backref='user', lazy=True, cascade='all, delete-orphan')
    snapshots = db.relationship('ContextSnapshot', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Conversation(db.Model):
    """Conversation history"""
    __tablename__ = 'conversations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user_message = db.Column(db.Text, nullable=False)
    bot_response = db.Column(db.Text, nullable=False)
    persona = db.Column(db.String(50), default='coach')
    feature = db.Column(db.String(100), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    sentiment_score = db.Column(db.Float, nullable=True)
    
    # NEW: Memory System Fields
    context_used = db.Column(db.Boolean, default=False)  # Was context injected?
    memory_referenced = db.Column(db.Boolean, default=False)  # Did AI reference past conversations?
    
    def __repr__(self):
        return f'<Conversation {self.id} - User {self.user_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_message': self.user_message,
            'bot_response': self.bot_response,
            'persona': self.persona,
            'feature': self.feature,
            'timestamp': self.timestamp.isoformat(),
            'sentiment_score': self.sentiment_score
        }


class UserStats(db.Model):
    """User statistics and progress"""
    __tablename__ = 'user_stats'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    level = db.Column(db.Integer, default=1)
    xp = db.Column(db.Integer, default=0)
    streak = db.Column(db.Integer, default=1)
    total_messages = db.Column(db.Integer, default=0)
    interviews_completed = db.Column(db.Integer, default=0)
    resumes_reviewed = db.Column(db.Integer, default=0)
    features_used = db.Column(db.Integer, default=0)
    last_activity_date = db.Column(db.Date, default=datetime.utcnow().date)
    
    # NEW: Memory System Stats
    goals_completed = db.Column(db.Integer, default=0)
    insights_generated = db.Column(db.Integer, default=0)
    
    def __repr__(self):
        return f'<UserStats Level {self.level} - User {self.user_id}>'
    
    def to_dict(self):
        return {
            'level': self.level,
            'xp': self.xp,
            'streak': self.streak,
            'total_messages': self.total_messages,
            'interviews_completed': self.interviews_completed,
            'resumes_reviewed': self.resumes_reviewed,
            'features_used': self.features_used,
            'goals_completed': self.goals_completed,
            'insights_generated': self.insights_generated
        }


class UserProfile(db.Model):
    """Detailed user profile for personalized advice"""
    __tablename__ = 'user_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    
    # Career Info
    current_role = db.Column(db.String(200), nullable=True)
    target_role = db.Column(db.String(200), nullable=True)
    experience_years = db.Column(db.Integer, nullable=True)
    education = db.Column(db.Text, nullable=True)
    location = db.Column(db.String(100), nullable=True)
    
    # Skills (stored as JSON string)
    skills = db.Column(db.Text, nullable=True)
    
    # Career Goals
    short_term_goal = db.Column(db.Text, nullable=True)
    long_term_goal = db.Column(db.Text, nullable=True)
    
    # Assessments
    resume_score = db.Column(db.Integer, default=0)
    confidence_level = db.Column(db.Integer, default=50)
    
    # NEW: Additional Context for Memory System
    industry = db.Column(db.String(100), nullable=True)
    company_size_preference = db.Column(db.String(50), nullable=True)
    remote_preference = db.Column(db.String(50), nullable=True)
    salary_expectation = db.Column(db.String(100), nullable=True)
    
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<UserProfile User {self.user_id}>'
    
    def to_dict(self):
        return {
            'current_role': self.current_role,
            'target_role': self.target_role,
            'experience_years': self.experience_years,
            'education': self.education,
            'location': self.location,
            'skills': self.skills,
            'short_term_goal': self.short_term_goal,
            'long_term_goal': self.long_term_goal,
            'resume_score': self.resume_score,
            'confidence_level': self.confidence_level,
            'industry': self.industry,
            'company_size_preference': self.company_size_preference,
            'remote_preference': self.remote_preference,
            'salary_expectation': self.salary_expectation
        }


class Goal(db.Model):
    """User career goals"""
    __tablename__ = 'goals'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    target_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(50), default='active')  # active, completed, abandoned
    progress = db.Column(db.Integer, default=0)  # 0-100
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # NEW
    
    def __repr__(self):
        return f'<Goal {self.title} - User {self.user_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'target_date': self.target_date.isoformat() if self.target_date else None,
            'status': self.status,
            'progress': self.progress,
            'created_at': self.created_at.isoformat(),
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }


class Skill(db.Model):
    """User skills tracking"""
    __tablename__ = 'skills'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    skill_name = db.Column(db.String(100), nullable=False)
    proficiency_level = db.Column(db.Integer, default=0)  # 0-100
    category = db.Column(db.String(50), nullable=True)  # technical, soft, domain
    is_verified = db.Column(db.Boolean, default=False)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Skill {self.skill_name} - {self.proficiency_level}%>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'skill_name': self.skill_name,
            'proficiency_level': self.proficiency_level,
            'category': self.category,
            'is_verified': self.is_verified,
            'last_updated': self.last_updated.isoformat()
        }


class Document(db.Model):
    """User documents (resume, cover letters, etc.)"""
    __tablename__ = 'documents'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    doc_type = db.Column(db.String(50), nullable=False)  # resume, cover_letter, portfolio
    title = db.Column(db.String(200), nullable=True)
    content = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.String(500), nullable=True)
    
    # AI Analysis
    analysis = db.Column(db.Text, nullable=True)
    ats_score = db.Column(db.Integer, nullable=True)  # 0-100
    suggestions = db.Column(db.Text, nullable=True)  # JSON string
    
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_analyzed = db.Column(db.DateTime, nullable=True)
    
    def __repr__(self):
        return f'<Document {self.doc_type} - User {self.user_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'doc_type': self.doc_type,
            'title': self.title,
            'analysis': self.analysis,
            'ats_score': self.ats_score,
            'uploaded_at': self.uploaded_at.isoformat(),
            'last_analyzed': self.last_analyzed.isoformat() if self.last_analyzed else None
        }


class FeatureUsage(db.Model):
    """Track which features users are using - for analytics"""
    __tablename__ = 'feature_usage'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    feature_name = db.Column(db.String(100), nullable=False)
    used_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<FeatureUsage {self.feature_name} - User {self.user_id}>'


# ==================== NEW: MEMORY SYSTEM MODELS ====================

class ConversationMemoryDB(db.Model):
    """Stores extracted insights and patterns from conversations"""
    __tablename__ = 'conversation_memory'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Memory Type
    memory_type = db.Column(db.String(50), nullable=False)  # topic, pain_point, goal, skill, company, pattern
    
    # Content
    key = db.Column(db.String(200), nullable=False)  # e.g., "resume_help", "interview_anxiety"
    value = db.Column(db.Text, nullable=True)  # Additional context
    confidence = db.Column(db.Float, default=1.0)  # How confident we are (0-1)
    
    # Tracking
    mentioned_count = db.Column(db.Integer, default=1)  # How many times discussed
    first_mentioned = db.Column(db.DateTime, default=datetime.utcnow)
    last_mentioned = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    is_resolved = db.Column(db.Boolean, default=False)
    
    def __repr__(self):
        return f'<ConversationMemory {self.memory_type}:{self.key} - User {self.user_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'memory_type': self.memory_type,
            'key': self.key,
            'value': self.value,
            'confidence': self.confidence,
            'mentioned_count': self.mentioned_count,
            'first_mentioned': self.first_mentioned.isoformat(),
            'last_mentioned': self.last_mentioned.isoformat(),
            'is_active': self.is_active,
            'is_resolved': self.is_resolved
        }


class UserInsight(db.Model):
    """Stores AI-generated insights about the user's career journey"""
    __tablename__ = 'user_insights'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Insight Details
    insight_type = db.Column(db.String(50), nullable=False)  # career_stage, skill_gap, behavior_pattern, progress
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    
    # Metadata
    confidence_score = db.Column(db.Float, default=0.8)  # How confident is this insight (0-1)
    priority = db.Column(db.String(20), default='medium')  # low, medium, high
    
    # Status
    is_actionable = db.Column(db.Boolean, default=True)
    has_been_addressed = db.Column(db.Boolean, default=False)
    
    # Tracking
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)  # Some insights become stale
    
    def __repr__(self):
        return f'<UserInsight {self.insight_type} - User {self.user_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'insight_type': self.insight_type,
            'title': self.title,
            'description': self.description,
            'confidence_score': self.confidence_score,
            'priority': self.priority,
            'is_actionable': self.is_actionable,
            'has_been_addressed': self.has_been_addressed,
            'created_at': self.created_at.isoformat(),
            'expires_at': self.expires_at.isoformat() if self.expires_at else None
        }


class ContextSnapshot(db.Model):
    """Periodic snapshots of conversation context for better continuity"""
    __tablename__ = 'context_snapshots'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Snapshot Content
    summary = db.Column(db.Text, nullable=False)  # AI-generated summary
    key_topics = db.Column(db.Text, nullable=True)  # JSON array of topics
    current_focus = db.Column(db.String(200), nullable=True)  # What user is currently working on
    next_steps = db.Column(db.Text, nullable=True)  # Recommended next actions
    
    # Metadata
    snapshot_type = db.Column(db.String(50), default='automatic')  # automatic, manual, milestone
    conversation_count = db.Column(db.Integer, default=0)  # How many messages since last snapshot
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<ContextSnapshot {self.snapshot_type} - User {self.user_id}>'
    
    def to_dict(self):
        import json
        return {
            'id': self.id,
            'summary': self.summary,
            'key_topics': json.loads(self.key_topics) if self.key_topics else [],
            'current_focus': self.current_focus,
            'next_steps': self.next_steps,
            'snapshot_type': self.snapshot_type,
            'conversation_count': self.conversation_count,
            'created_at': self.created_at.isoformat()
        }