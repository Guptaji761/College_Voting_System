"""
test_security.py – Security-focused tests for the College Voting System.

Tests: CSRF protection, session isolation, route authorization,
       health endpoint, and crash protection basics.
"""
import pytest
from app.models import db, User, Vote, Election, Candidate
from tests.conftest import login, logout
from datetime import datetime, timedelta


# ===========================================================================
# Session Isolation
# ===========================================================================

class TestSessionIsolation:
    def test_sessions_are_independent(self, app, db, voter_user, admin_user):
        """Two separate clients have independent sessions."""
        # Cache credentials as plain strings BEFORE any request detaches objects
        voter_email = voter_user.email
        admin_email = admin_user.email

        client_a = app.test_client()
        client_b = app.test_client()

        login(client_a, voter_email, 'voter123')
        login(client_b, admin_email, 'admin123')

        # client_b (admin) should access admin panel
        resp_b = client_b.get('/admin/')
        assert resp_b.status_code == 200

        # client_a (voter) must be denied
        resp_a = client_a.get('/admin/', follow_redirects=True)
        assert resp_a.status_code == 200
        assert (b'Access denied' in resp_a.data or
                b'denied' in resp_a.data.lower() or
                resp_a.request.path != '/admin/')

    def test_logout_clears_session(self, client, db, voter_user):
        """After logout, protected routes return 302."""
        voter_email = voter_user.email
        login(client, voter_email, 'voter123')
        logout(client)
        resp = client.get('/vote', follow_redirects=False)
        assert resp.status_code == 302


# ===========================================================================
# Authorization Checks
# ===========================================================================

class TestAuthorization:
    def test_voter_cannot_schedule_election(self, client, db, voter_user):
        """Voters cannot access election scheduling."""
        login(client, voter_user.email, 'voter123')
        resp = client.get('/admin/schedule', follow_redirects=True)
        assert resp.status_code == 200
        # Should not show the schedule form or should deny
        assert b'Access denied' in resp.data or b'denied' in resp.data.lower() or resp.request.path != '/admin/schedule'

    def test_voter_cannot_manage_users(self, client, db, voter_user):
        """Voters cannot access user management."""
        login(client, voter_user.email, 'voter123')
        resp = client.get('/admin/users', follow_redirects=True)
        assert b'Access denied' in resp.data or b'denied' in resp.data.lower() or resp.request.path != '/admin/users'

    def test_unauthenticated_cannot_access_vote(self, client):
        resp = client.get('/vote', follow_redirects=False)
        assert resp.status_code == 302

    def test_unauthenticated_cannot_post_vote(self, client):
        resp = client.post('/vote', data={'candidate': '1'}, follow_redirects=False)
        assert resp.status_code == 302

    def test_unauthenticated_cannot_access_results(self, client):
        resp = client.get('/results', follow_redirects=False)
        assert resp.status_code == 302


# ===========================================================================
# Health Check Endpoint
# ===========================================================================

class TestHealthEndpoint:
    def test_health_endpoint_exists(self, client):
        """/health returns a JSON response."""
        resp = client.get('/health')
        # Should return JSON
        assert resp.content_type == 'application/json'

    def test_health_endpoint_structure(self, client):
        """/health JSON has required fields."""
        resp = client.get('/health')
        data = resp.get_json()
        assert 'status' in data
        assert 'timestamp' in data


# ===========================================================================
# Input Validation / Injection Defense
# ===========================================================================

class TestInputValidation:
    def test_sql_injection_in_login(self, client, db):
        """SQL injection attempt in login field returns no successful login."""
        resp = client.post('/auth/login', data={
            'email': "' OR 1=1; --@college.edu",
            'password': 'anything',
        }, follow_redirects=True)
        assert resp.status_code == 200
        # Should not be logged in (no session redirect to admin/vote)
        assert b'Invalid' in resp.data or b'danger' in resp.data or b'error' in resp.data.lower()

    def test_xss_in_registration_name(self, client, db):
        """Script tags in name should not appear unescaped."""
        resp = client.post('/auth/register', data={
            'name': '<script>alert(1)</script>',
            'email': 'xss@college.edu',
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow_redirects=True)
        assert resp.status_code == 200
        # The raw <script> tag should not appear in the response body
        assert b'<script>alert(1)</script>' not in resp.data

    def test_empty_login_returns_error(self, client, db):
        """Empty login fields return 200 with errors (no crash)."""
        resp = client.post('/auth/login', data={
            'email': '',
            'password': '',
        }, follow_redirects=True)
        assert resp.status_code == 200

    def test_vote_with_invalid_candidate_id(self, client, db, voter_user, active_election):
        """Voting with a non-existent candidate ID is handled gracefully."""
        login(client, voter_user.email, 'voter123')
        resp = client.post('/vote', data={'candidate': '99999'}, follow_redirects=True)
        assert resp.status_code == 200
        # No vote should be created
        vote = Vote.query.filter_by(user_id=voter_user.id).first()
        assert vote is None

    def test_vote_with_non_integer_candidate(self, client, db, voter_user, active_election):
        """Voting with a non-integer candidate value is handled gracefully (no 500)."""
        login(client, voter_user.email, 'voter123')
        resp = client.post('/vote', data={'candidate': 'not-a-number'}, follow_redirects=True)
        assert resp.status_code in (200, 400)  # Should not be 500


# ===========================================================================
# 404 / Error Handlers
# ===========================================================================

class TestErrorHandlers:
    def test_404_handler(self, client):
        """Non-existent route returns 404."""
        resp = client.get('/this-page-does-not-exist')
        assert resp.status_code == 404

    def test_non_existent_election_returns_404(self, client, db, admin_user):
        """Accessing non-existent election ID returns 404."""
        login(client, admin_user.email, 'admin123')
        resp = client.get('/admin/end/99999')
        assert resp.status_code == 404
