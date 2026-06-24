from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    voter_id = db.Column(db.String(50), unique=True, nullable=False)
    role = db.Column(db.String(20), default='voter')  # voter, admin
    verified = db.Column(db.Boolean, default=False)
    registration_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    failed_login_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
    
    # Password methods
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_locked(self):
        return self.locked_until and self.locked_until > datetime.utcnow()
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'voter_id': self.voter_id,
            'role': self.role,
            'verified': self.verified,
            'registration_date': self.registration_date.isoformat() if self.registration_date else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'is_active': self.is_active
        }

class Election(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='scheduled')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    max_votes_per_user = db.Column(db.Integer, default=1)
    is_active = db.Column(db.Boolean, default=True)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
    
    # Relationships
    creator = db.relationship('User', backref='created_elections')
    
    def is_active_now(self):
        now = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=5, minutes=30)
        return (self.start_date <= now <= self.end_date and 
                self.status == 'active' and self.is_active)
    
    def get_vote_count(self):
        return self.votes.count()
    
    def get_results(self):
        """Returns candidates with their vote counts"""
        results = []
        for candidate in self.candidates:
            vote_count = candidate.votes.count()
            percentage = (vote_count / self.get_vote_count() * 100) if self.get_vote_count() > 0 else 0
            results.append({
                'candidate': candidate,
                'votes': vote_count,
                'percentage': round(percentage, 2)
            })
        return sorted(results, key=lambda x: x['votes'], reverse=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'max_votes_per_user': self.max_votes_per_user,
            'is_active': self.is_active,
            'candidate_count': len(self.candidates),
            'vote_count': self.get_vote_count(),
            'is_active_now': self.is_active_now()
        }

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    party = db.Column(db.String(100))
    symbol = db.Column(db.String(100))
    manifesto = db.Column(db.Text)
    photo_url = db.Column(db.String(255))
    election_id = db.Column(db.Integer, db.ForeignKey('election.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    is_active = db.Column(db.Boolean, default=True)
    vote_count = db.Column(db.Integer, default=0)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
    
    # Relationships
    election = db.relationship('Election', backref=db.backref('candidates', lazy=True, cascade="all, delete-orphan"))
    
    def get_vote_percentage(self):
        total_votes = self.election.votes.count()
        if total_votes == 0:
            return 0
        return round((self.votes.count() / total_votes) * 100, 2)
    
    def is_winning(self):
        if self.election.votes.count() == 0:
            return False
        return self.votes.count() == max(c.votes.count() for c in self.election.candidates)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'party': self.party,
            'symbol': self.symbol,
            'manifesto': self.manifesto,
            'photo_url': self.photo_url,
            'election_id': self.election_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_active': self.is_active,
            'vote_count': self.votes.count(),
            'vote_percentage': self.get_vote_percentage(),
            'is_winning': self.is_winning()
        }

class Vote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidate.id'), nullable=False)
    election_id = db.Column(db.Integer, db.ForeignKey('election.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(500))
    is_valid = db.Column(db.Boolean, default=True)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('votes', lazy='dynamic', cascade="all, delete-orphan"))
    candidate = db.relationship('Candidate', backref=db.backref('votes', lazy='dynamic', cascade="all, delete-orphan"))
    election = db.relationship('Election', backref=db.backref('votes', lazy='dynamic', cascade="all, delete-orphan"))
    
    # Constraints
    __table_args__ = (
        db.UniqueConstraint('user_id', 'election_id', name='unique_user_election_vote'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'candidate_id': self.candidate_id,
            'election_id': self.election_id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'ip_address': self.ip_address,
            'is_valid': self.is_valid
        }

class AuditTrail(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(500))
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('audit_logs', lazy=True))
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'description': self.description,
            'ip_address': self.ip_address,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }