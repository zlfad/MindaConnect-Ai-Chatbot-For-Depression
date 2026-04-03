from app import db
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash


class User(UserMixin, db.Model):
    """
    User model representing students, professionals, and admins.
    
    Attributes:
        id: Primary key, auto-incrementing integer
        name: User's full name
        email: Unique email address for login
        password_hash: Hashed password using werkzeug
        role: User role ('student', 'professional', or 'admin')
        created_at: Timestamp of account creation
        phq9_results: Relationship to PHQ-9 test results
        appointments_as_student: Appointments where user is the student
        appointments_as_professional: Appointments where user is the professional
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # student, professional, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Professional specific fields
    contact_no = db.Column(db.String(20), nullable=True)
    
    # Relationships
    phq9_results = db.relationship('PHQ9Result', backref='user', lazy=True, cascade='all, delete-orphan')
    appointments_as_student = db.relationship('Appointment', foreign_keys='Appointment.student_id',
                                               backref='student', lazy=True, cascade='all, delete-orphan')
    appointments_as_professional = db.relationship('Appointment', foreign_keys='Appointment.professional_id',
                                                    backref='professional', lazy=True, cascade='all, delete-orphan')
    chatbot_logs = db.relationship('ChatbotLog', backref='log_user', lazy=True, cascade='all, delete-orphan')
    emotional_trends = db.relationship('EmotionalTrend', backref='trend_user', lazy=True, cascade='all, delete-orphan')
    conversation_summaries = db.relationship('ConversationSummary', backref='summary_user', lazy=True, cascade='all, delete-orphan')
    chat_sessions = db.relationship('ChatSession', backref='session_user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_professional(self):
        return self.role == 'professional'
    
    def __repr__(self):
        return f'<User {self.email}>'


class PHQ9Result(db.Model):
    """
    PHQ-9 depression screening test results model.
    
    The PHQ-9 is a 9-question depression screening tool.
    Each question is scored 0-3, with a total score of 0-27.
    
    Attributes:
        id: Primary key
        user_id: Foreign key referencing users table
        q1 through q9: Individual question scores (0-3)
        total_score: Sum of all question scores
        severity: Depressive severity level based on total score
        date: Date when assessment was completed
    """
    __tablename__ = 'phq9_results'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    q1 = db.Column(db.Integer, nullable=False)  # Little interest or pleasure
    q2 = db.Column(db.Integer, nullable=False)  # Feeling down, depressed, or hopeless
    q3 = db.Column(db.Integer, nullable=False)  # Trouble falling asleep or staying asleep
    q4 = db.Column(db.Integer, nullable=False)  # Feeling tired or having little energy
    q5 = db.Column(db.Integer, nullable=False)  # Poor appetite or overeating
    q6 = db.Column(db.Integer, nullable=False)  # Feeling bad about yourself
    q7 = db.Column(db.Integer, nullable=False)  # Trouble concentrating
    q8 = db.Column(db.Integer, nullable=False)  # Moving or speaking slowly
    q9 = db.Column(db.Integer, nullable=False)  # Thoughts of self-harm
    total_score = db.Column(db.Integer, nullable=False)
    severity = db.Column(db.String(20), nullable=False)  # None, Mild, Moderate, Moderately Severe, Severe
    date = db.Column(db.DateTime, default=datetime.utcnow)
    
    @staticmethod
    def calculate_severity(score):
        """
        Determine depression severity based on total PHQ-9 score.
        
        Scoring interpretation:
        - 0-4: None/Minimal
        - 5-9: Mild
        - 10-14: Moderate
        - 15-19: Moderately Severe
        - 20-27: Severe
        
        Args:
            score: Total PHQ-9 score (0-27)
            
        Returns:
            str: Severity level
        """
        if score <= 4:
            return 'None/Minimal'
        elif score <= 9:
            return 'Mild'
        elif score <= 14:
            return 'Moderate'
        elif score <= 19:
            return 'Moderately Severe'
        else:
            return 'Severe'
    
    def __repr__(self):
        return f'<PHQ9Result {self.id} - User {self.user_id} - Score {self.total_score}>'


class Appointment(db.Model):
    """
    Appointment model for scheduling sessions with mental health professionals.
    
    Attributes:
        id: Primary key
        student_id: Foreign key to users table (the student requesting appointment)
        professional_id: Foreign key to users table (the mental health professional)
        appointment_date: Scheduled date and time
        status: Appointment status (pending, approved, declined, completed, cancelled)
        created_at: When the appointment was requested
        notes: Optional notes from the professional
    """
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    appointment_date = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending, approved, declined, completed, cancelled
    appointment_type = db.Column(db.String(20), nullable=True)  # online, in_person
    preferred_contact_method = db.Column(db.String(20), nullable=True)  # email, whatsapp, in_app
    contact_details = db.Column(db.String(255), nullable=True) # Specific contact info for this appointment
    meet_link = db.Column(db.String(200), nullable=True)
    session_summary = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    notes = db.Column(db.Text, nullable=True)
    
    def __repr__(self):
        return f'<Appointment {self.id} - Student {self.student_id} with Professional {self.professional_id}>'


class Tip(db.Model):
    """
    Mental health tips model for providing personalized advice.
    
    Attributes:
        id: Primary key
        title: Tip title
        content: Detailed tip content/advice
        severity_level: Target severity level for this tip ('None', 'Mild', 'Moderate', 'Moderately Severe', 'Severe')
        created_at: When the tip was created
        active: Whether the tip is currently active/visible
    """
    __tablename__ = 'tips'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    severity_level = db.Column(db.String(20), nullable=False)  # Target severity level
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    active = db.Column(db.Boolean, default=True, nullable=False)
    
    def __repr__(self):
        return f'<Tip {self.id} - {self.title} - {self.severity_level}>'


class ChatbotLog(db.Model):
    """
    Logs of messages exchanged between the user and the chatbot.
    """
    __tablename__ = 'chatbot_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    sender = db.Column(db.String(20), nullable=False)  # 'user' or 'bot'
    intent = db.Column(db.String(50), nullable=True)  # Detected intent from Rasa/Rules
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ChatbotLog {self.id} - {self.sender}>'


class RiskFlag(db.Model):
    """
    Stores detected high-risk signals like suicidal intent or self-harm.
    """
    __tablename__ = 'risk_flags'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    risk_type = db.Column(db.String(50), nullable=False)  # e.g., 'suicide_intent', 'self_harm'
    severity = db.Column(db.String(20), nullable=False)  # 'high', 'medium', 'low'
    message_content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # New fields for counselor workflow
    status = db.Column(db.String(20), default='new')  # new, reviewed, actioned, resolved
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    resolved = db.Column(db.Boolean, default=False) # Keep for backward compatibility or sync with status

    user = db.relationship('User', backref=db.backref('risk_flags', cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<RiskFlag {self.id} - {self.risk_type} - {self.severity}>'


class EmotionalTrend(db.Model):
    """
    Tracks emotional patterns over time (stress, anxiety, etc.).
    """
    __tablename__ = 'emotional_trends'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    emotion = db.Column(db.String(50), nullable=False)  # 'stress', 'anxiety', 'sadness', etc.
    intensity = db.Column(db.Integer, nullable=True)  # Optional intensity score
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<EmotionalTrend {self.id} - {self.emotion}>'


class ConversationSummary(db.Model):
    """
    Summaries of conversations for professionals to review.
    """
    __tablename__ = 'conversation_summaries'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    summary_text = db.Column(db.Text, nullable=False)
    risk_level = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ConversationSummary {self.id} - User {self.user_id}>'


class CounselingNote(db.Model):
    """
    Private notes taken by counselors during or after sessions.
    """
    __tablename__ = 'counseling_notes'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'), nullable=True)
    content = db.Column(db.Text, nullable=False)
    is_confidential = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    student = db.relationship('User', foreign_keys=[student_id], backref=db.backref('counseling_notes', cascade='all, delete-orphan'))
    professional = db.relationship('User', foreign_keys=[professional_id], backref=db.backref('notes_as_professional', cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<CounselingNote {self.id} - Student {self.student_id}>'


class Referral(db.Model):
    """
    Referral letters generated by counselors.
    """
    __tablename__ = 'referrals'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    referral_type = db.Column(db.String(50), nullable=False)  # e.g., 'Klinik Kesihatan', 'Psychiatrist', 'Hospital'
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='generated')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    student = db.relationship('User', foreign_keys=[student_id], backref=db.backref('referrals', cascade='all, delete-orphan'))
    professional = db.relationship('User', foreign_keys=[professional_id], backref=db.backref('referrals_as_professional', cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<Referral {self.id} - {self.referral_type}>'


class ChatSession(db.Model):
    """
    Represents a distinct chat session/conversation.
    """
    __tablename__ = 'chat_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(100), default="New Chat")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    messages = db.relationship('ChatMessage', backref='session', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<ChatSession {self.id} - {self.title}>'


class ChatMessage(db.Model):
    """
    Individual messages within a chat session.
    """
    __tablename__ = 'chat_messages'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_sessions.id'), nullable=False)
    sender = db.Column(db.String(20), nullable=False)  # 'user' or 'bot'
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ChatMessage {self.id} - {self.sender}>'

