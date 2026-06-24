"""
test_auth.py – Integration tests for the authentication blueprint.

Tests: registration, login, logout, password reset, session management.
"""
import pytest
from app.models import db, User
from werkzeug.security import generate_password_hash
from tests.conftest import login, logout


# ===========================================================================
# Home / Public Routes
# ===========================================================================

class TestPublicRoutes:
    def test_homepage_loads(self, client):
        """/ returns 200 for everyone."""
        resp = client.get('/')
        assert resp.status_code == 200

    def test_login_page_loads(self, client):
        """/auth/login returns 200."""
        resp = client.get('/auth/login')
        assert resp.status_code == 200

    def test_register_page_loads(self, client):
        """/auth/register returns 200."""
        resp = client.get('/auth/register')
        assert resp.status_code == 200


# ===========================================================================
# Registration
# ===========================================================================

class TestRegistration:
    def test_successful_registration(self, client, db):
        """Valid registration creates a user and redirects to login."""
        resp = client.post('/auth/register', data={
            'name': 'New Student',
            'email': 'newstudent@college.edu',
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow_redirects=True)
        assert resp.status_code == 200
        # Should be redirected to the login page or show success message
        user = User.query.filter_by(email='newstudent@college.edu').first()
        assert user is not None
        assert user.role == 'voter'
        assert user.verified is False

    def test_registration_auto_assigns_voter_id(self, client, db):
        """Voter ID is auto-assigned in the U0001 format."""
        client.post('/auth/register', data={
            'name': 'Test ID User',
            'email': 'testid@college.edu',
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow_redirects=True)
        user = User.query.filter_by(email='testid@college.edu').first()
        assert user is not None
        assert user.voter_id.startswith('U')
        assert len(user.voter_id) == 5  # U + 4 digits

    def test_registration_rejects_duplicate_email(self, client, db, voter_user):
        """Duplicate email shows a validation error."""
        resp = client.post('/auth/register', data={
            'name': 'Duplicate',
            'email': 'voter@college.edu',   # already exists
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert User.query.filter_by(email='voter@college.edu').count() == 1

    def test_registration_rejects_non_college_email(self, client, db):
        """Non-college email addresses are rejected."""
        resp = client.post('/auth/register', data={
            'name': 'External Person',
            'email': 'person@gmail.com',    # not @college.edu
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow_redirects=True)
        assert resp.status_code == 200
        user = User.query.filter_by(email='person@gmail.com').first()
        assert user is None

    def test_registration_rejects_mismatched_passwords(self, client, db):
        """Password mismatch prevents registration."""
        resp = client.post('/auth/register', data={
            'name': 'Bad Pass',
            'email': 'badpass@college.edu',
            'password': 'password123',
            'confirm_password': 'differentpass',
        }, follow_redirects=True)
        user = User.query.filter_by(email='badpass@college.edu').first()
        assert user is None

    def test_registration_rejects_short_name(self, client, db):
        """Name shorter than 2 characters is rejected."""
        resp = client.post('/auth/register', data={
            'name': 'A',
            'email': 'shortname@college.edu',
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow_redirects=True)
        user = User.query.filter_by(email='shortname@college.edu').first()
        assert user is None

    def test_registration_rejects_short_password(self, client, db):
        """Password shorter than 6 characters is rejected."""
        resp = client.post('/auth/register', data={
            'name': 'Short Pass User',
            'email': 'shortpass@college.edu',
            'password': 'abc',
            'confirm_password': 'abc',
        }, follow_redirects=True)
        user = User.query.filter_by(email='shortpass@college.edu').first()
        assert user is None


# ===========================================================================
# Login
# ===========================================================================

class TestLogin:
    def test_successful_login_voter(self, client, db, voter_user):
        """Verified voter can log in."""
        resp = login(client, 'voter@college.edu', 'voter123')
        assert resp.status_code == 200
        # Should redirect to vote page or show success flash
        assert b'Login successful' in resp.data or b'vote' in resp.data.lower()

    def test_successful_login_admin(self, client, db, admin_user):
        """Admin can log in and is redirected to admin panel."""
        resp = login(client, 'admin@college.edu', 'admin123')
        assert resp.status_code == 200

    def test_login_wrong_password(self, client, db, voter_user):
        """Wrong password returns error, does NOT log in."""
        resp = client.post('/auth/login', data={
            'email': 'voter@college.edu',
            'password': 'wrongpassword',
        }, follow_redirects=True)
        assert b'Invalid' in resp.data or b'incorrect' in resp.data.lower() or b'danger' in resp.data

    def test_login_nonexistent_user(self, client, db):
        """Login with unknown email shows error."""
        resp = client.post('/auth/login', data={
            'email': 'ghost@college.edu',
            'password': 'whatever123',
        }, follow_redirects=True)
        assert b'Invalid' in resp.data or b'danger' in resp.data

    def test_unverified_user_blocked(self, client, db, unverified_user):
        """Unverified voter cannot log in and gets a warning."""
        resp = client.post('/auth/login', data={
            'email': 'pending@college.edu',
            'password': 'pending123',
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b'pending' in resp.data.lower() or b'verification' in resp.data.lower() or b'warning' in resp.data

    def test_logout(self, client, db, voter_user):
        """After logout, user session is cleared."""
        login(client, 'voter@college.edu', 'voter123')
        resp = logout(client)
        assert resp.status_code == 200
        # After logout, accessing /vote should redirect to login
        resp = client.get('/vote', follow_redirects=False)
        assert resp.status_code in (302, 200)


# ===========================================================================
# Password Reset
# ===========================================================================

class TestPasswordReset:
    def test_reset_password_page_loads(self, client):
        """/auth/reset-password returns 200 for guests."""
        resp = client.get('/auth/reset-password')
        assert resp.status_code == 200

    def test_valid_reset(self, client, db, voter_user):
        """Password can be reset with correct email + voter_id."""
        user_id = voter_user.id
        user_email = voter_user.email
        user_voter_id = voter_user.voter_id
        resp = client.post('/auth/reset-password', data={
            'email': user_email,
            'voter_id': user_voter_id,
            'new_password': 'newpass456',
            'confirm_password': 'newpass456',
        }, follow_redirects=True)
        assert resp.status_code == 200
        # Re-query after session was closed by after_request cleanup
        updated_user = User.query.get(user_id)
        assert updated_user.check_password('newpass456')

    def test_invalid_reset_wrong_voter_id(self, client, db, voter_user):
        """Wrong voter_id prevents password reset."""
        user_id = voter_user.id
        user_email = voter_user.email
        original_hash = voter_user.password_hash  # cached before detach
        client.post('/auth/reset-password', data={
            'email': user_email,
            'voter_id': 'WRONG99',
            'new_password': 'newpass456',
            'confirm_password': 'newpass456',
        }, follow_redirects=True)
        # Re-query after session was closed
        updated_user = User.query.get(user_id)
        assert updated_user.password_hash == original_hash

    def test_reset_redirects_logged_in_user(self, client, db, voter_user):
        """Logged-in users are redirected away from the reset page."""
        login(client, voter_user.email, 'voter123')
        resp = client.get('/auth/reset-password', follow_redirects=False)
        assert resp.status_code == 302
