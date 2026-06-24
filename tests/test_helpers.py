"""
test_helpers.py – Unit tests for pure helper functions.

Covers: CrashProtection class, voter ID generation logic.
"""
import pytest
import time
from app import CrashProtection
from app.models import User
from werkzeug.security import generate_password_hash


# ===========================================================================
# CrashProtection
# ===========================================================================

class TestCrashProtection:
    def test_initial_state(self):
        """CrashProtection starts in a healthy state."""
        cp = CrashProtection()
        assert cp.circuit_breaker_open is False
        assert cp.error_count == 0
        assert cp.request_count == 0

    def test_check_request_rate_within_limit(self):
        """check_request_rate() returns True when under threshold."""
        cp = CrashProtection()
        result = cp.check_request_rate()
        assert result is True

    def test_check_request_rate_over_limit(self):
        """check_request_rate() returns False when over 1000 requests/min."""
        cp = CrashProtection()
        cp.request_count = 1001
        # Set last_error_time to NOW so the 60-second reset window doesn't
        # trigger and clear the counter before the threshold check.
        cp.last_error_time = time.time()
        result = cp.check_request_rate()
        assert result is False

    def test_record_error_increments_count(self):
        """record_error() increments error_count."""
        cp = CrashProtection()
        assert cp.error_count == 0
        cp.record_error()
        assert cp.error_count == 1

    def test_check_error_rate_opens_circuit_breaker(self):
        """Circuit breaker opens when error count exceeds threshold."""
        cp = CrashProtection()
        cp.error_count = 51
        cp.last_error_time = time.time()
        result = cp.check_error_rate()
        assert result is False
        assert cp.circuit_breaker_open is True

    def test_circuit_breaker_resets_after_timeout(self):
        """Circuit breaker resets after 5 minutes (simulated)."""
        cp = CrashProtection()
        cp.circuit_breaker_open = True
        cp.circuit_breaker_time = time.time() - 361   # 6 min ago
        cp.error_count = 51
        cp.last_error_time = time.time() - 400         # errors were long ago
        result = cp.check_error_rate()
        assert cp.circuit_breaker_open is False

    def test_multiple_errors_logged(self):
        """Multiple record_error() calls are cumulative."""
        cp = CrashProtection()
        for _ in range(10):
            cp.record_error()
        assert cp.error_count == 10


# ===========================================================================
# Voter ID generation logic
# ===========================================================================

class TestVoterIdGeneration:
    """Tests for the generate_student_id() helper in auth blueprint."""

    def test_first_id_when_no_users(self, db):
        """First generated voter ID is U0001 when the DB is empty."""
        from app.blueprints.auth import generate_student_id
        # DB is fresh (function-scoped app) – no users yet
        assert User.query.count() == 0
        result = generate_student_id()
        assert result == 'U0001'

    def test_sequential_id_increment(self, db):
        """Voter ID increments from the last user's voter_id."""
        from app.blueprints.auth import generate_student_id
        from app.models import db as _db

        user = User(
            name='Test',
            email='seq@college.edu',
            password_hash=generate_password_hash('pass'),
            voter_id='U0005',
            role='voter',
        )
        _db.session.add(user)
        _db.session.commit()

        result = generate_student_id()
        assert result == 'U0006'

    def test_id_format_always_4_digits(self, db):
        """Voter IDs are always U + 4-digit zero-padded number."""
        from app.blueprints.auth import generate_student_id
        from app.models import db as _db

        user = User(
            name='Test',
            email='fmt@college.edu',
            password_hash=generate_password_hash('pass'),
            voter_id='U0009',
            role='voter',
        )
        _db.session.add(user)
        _db.session.commit()

        result = generate_student_id()
        assert result == 'U0010'
        assert len(result) == 5   # 'U' + 4 digits
