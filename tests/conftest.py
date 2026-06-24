"""
conftest.py – Pytest configuration and shared fixtures.

Key design decisions:
- Sets DB env vars BEFORE importing app so load_dotenv() won't override them
- Uses function-scoped app fixture → each test gets a fresh Flask app instance
- Uses sqlite:///:memory: with StaticPool so all connections share the same DB
- No transaction-rollback tricks (Session.bind is removed in SQLAlchemy 2.x)
"""

import os

# MUST be set before any app import so that load_dotenv() (called at module
# level in app/__init__.py) won't override these values.
# TEST_DATABASE_URI tells create_app() to use SQLite instead of MySQL.
os.environ.update({
    'TEST_DATABASE_URI': 'sqlite:///:memory:',
    'DB_USER':     'unused',
    'DB_PASSWORD': 'unused',
    'DB_HOST':     '127.0.0.1',
    'DB_PORT':     '3306',
    'DB_NAME':     'unused_test_db',
    'SECRET_KEY':  'test-secret-key',
    'CSRF_SECRET_KEY': 'test-csrf-key',
})


import pytest
from sqlalchemy.pool import StaticPool

from app import create_app
from app.models import db as _db, User, Election, Candidate, Vote, AuditTrail
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta, timezone


# ---------------------------------------------------------------------------
# App fixture  (function scope → each test gets a brand-new Flask app & DB)
# ---------------------------------------------------------------------------

@pytest.fixture(scope='function')
def app():
    """
    Create a fresh Flask application for each test.

    SQLite in-memory + StaticPool ensures:
      - No MySQL server needed
      - All connections within the same test share one in-memory database
      - Tests are fully isolated from each other
    """
    flask_app = create_app()
    flask_app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SQLALCHEMY_ENGINE_OPTIONS': {
            'connect_args': {'check_same_thread': False},
            'poolclass': StaticPool,
        },
        'WTF_CSRF_ENABLED': False,
        'SECRET_KEY': 'test-secret-key',
        'WTF_CSRF_SECRET_KEY': 'test-csrf-key',
        'RATELIMIT_ENABLED': False,
        'RATELIMIT_STORAGE_URI': 'memory://',
    })

    with flask_app.app_context():
        _db.create_all()
        yield flask_app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture(scope='function')
def db(app):
    """Return the SQLAlchemy db object (app context already active)."""
    yield _db


@pytest.fixture(scope='function')
def client(app, db):
    """Flask test client backed by a clean in-memory database."""
    return app.test_client()


# ---------------------------------------------------------------------------
# User factory
# ---------------------------------------------------------------------------

def _make_user(name, email, password, role='voter', verified=False):
    """Insert a user into the current test database and return it."""
    count = User.query.count()
    user = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        voter_id=f"U{count + 1:04d}",
        role=role,
        verified=verified,
        is_active=True,
    )
    _db.session.add(user)
    _db.session.commit()
    return user


@pytest.fixture
def admin_user(db):
    return _make_user('Admin User', 'admin@college.edu', 'admin123',
                      role='admin', verified=True)


@pytest.fixture
def voter_user(db):
    return _make_user('Voter User', 'voter@college.edu', 'voter123',
                      role='voter', verified=True)


@pytest.fixture
def unverified_user(db):
    return _make_user('Pending User', 'pending@college.edu', 'pending123',
                      role='voter', verified=False)


# ---------------------------------------------------------------------------
# Election / Candidate fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def active_election(db, admin_user):
    """
    An election that is currently running.

    The vote route computes 'now' as UTC + 5:30 (IST).  To ensure the
    election is seen as active by that route, we give it a wide window:
      start_date = utcnow() - 7h  (well before IST-now)
      end_date   = utcnow() + 8h  (well after  IST-now = utcnow()+5.5h)
    """
    now = datetime.utcnow()
    election = Election(
        title='Student Council Election 2024',
        description='Annual student council election',
        start_date=now - timedelta(hours=7),
        end_date=now + timedelta(hours=8),
        status='active',
        is_active=True,
        created_by=admin_user.id,
    )
    _db.session.add(election)
    _db.session.commit()
    return election


@pytest.fixture
def scheduled_election(db, admin_user):
    now = datetime.utcnow()
    election = Election(
        title='Future Election',
        start_date=now + timedelta(days=1),
        end_date=now + timedelta(days=2),
        status='scheduled',
        is_active=True,
        created_by=admin_user.id,
    )
    _db.session.add(election)
    _db.session.commit()
    return election


@pytest.fixture
def published_election(db, admin_user):
    now = datetime.utcnow()
    election = Election(
        title='Past Election',
        start_date=now - timedelta(days=2),
        end_date=now - timedelta(days=1),
        status='published',
        is_active=True,
        created_by=admin_user.id,
    )
    _db.session.add(election)
    _db.session.commit()
    return election


@pytest.fixture
def candidate(db, active_election):
    c = Candidate(
        name='Alice Smith',
        party='Progress Party',
        symbol='Star',
        election_id=active_election.id,
        is_active=True,
    )
    _db.session.add(c)
    _db.session.commit()
    return c


@pytest.fixture
def second_candidate(db, active_election):
    c = Candidate(
        name='Bob Jones',
        party='Future First',
        symbol='Rocket',
        election_id=active_election.id,
        is_active=True,
    )
    _db.session.add(c)
    _db.session.commit()
    return c


# ---------------------------------------------------------------------------
# Login helpers
# ---------------------------------------------------------------------------

def login(client, email, password):
    return client.post(
        '/auth/login',
        data={'email': email, 'password': password},
        follow_redirects=True,
    )


def logout(client):
    return client.get('/auth/logout', follow_redirects=True)
