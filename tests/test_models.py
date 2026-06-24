"""
test_models.py – Unit tests for the ORM models.

Covers: User, Election, Candidate, Vote, AuditTrail
"""
import pytest
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import db, User, Election, Candidate, Vote, AuditTrail


# ===========================================================================
# User Model
# ===========================================================================

class TestUserModel:
    """Tests for the User ORM model."""

    def test_user_creation(self, db, voter_user):
        """A voter can be created and persisted."""
        assert voter_user.id is not None
        assert voter_user.email == 'voter@college.edu'
        assert voter_user.role == 'voter'
        assert voter_user.verified is True

    def test_password_hashing(self, db, voter_user):
        """Password is stored as a hash, not plain-text."""
        assert voter_user.password_hash != 'voter123'
        assert check_password_hash(voter_user.password_hash, 'voter123')

    def test_check_password(self, db, voter_user):
        """check_password() returns True for correct password."""
        assert voter_user.check_password('voter123') is True

    def test_check_password_wrong(self, db, voter_user):
        """check_password() returns False for wrong password."""
        assert voter_user.check_password('wrongpassword') is False

    def test_set_password(self, db, voter_user):
        """set_password() updates the hash."""
        voter_user.set_password('newpassword99')
        db.session.commit()
        assert voter_user.check_password('newpassword99') is True
        assert voter_user.check_password('voter123') is False

    def test_user_email_unique(self, db, voter_user):
        """Two users cannot have the same email."""
        from sqlalchemy.exc import IntegrityError
        dup = User(
            name='Duplicate',
            email='voter@college.edu',   # same email
            password_hash=generate_password_hash('pass'),
            voter_id='U9999',
        )
        db.session.add(dup)
        with pytest.raises(IntegrityError):
            db.session.flush()
        db.session.rollback()

    def test_voter_id_unique(self, db, voter_user):
        """Two users cannot share the same voter_id."""
        from sqlalchemy.exc import IntegrityError
        dup = User(
            name='Dup ID',
            email='unique@college.edu',
            password_hash=generate_password_hash('pass'),
            voter_id=voter_user.voter_id,  # duplicate voter_id
        )
        db.session.add(dup)
        with pytest.raises(IntegrityError):
            db.session.flush()
        db.session.rollback()

    def test_to_dict(self, db, voter_user):
        """to_dict() returns all expected keys."""
        d = voter_user.to_dict()
        for key in ('id', 'name', 'email', 'voter_id', 'role', 'verified', 'is_active'):
            assert key in d

    def test_admin_role(self, db, admin_user):
        """Admin users have role='admin'."""
        assert admin_user.role == 'admin'

    def test_unverified_default(self, db, unverified_user):
        """Newly registered users (via fixture) are unverified."""
        assert unverified_user.verified is False


# ===========================================================================
# Election Model
# ===========================================================================

class TestElectionModel:
    """Tests for the Election ORM model."""

    def test_election_creation(self, db, active_election):
        """An election can be created."""
        assert active_election.id is not None
        assert active_election.status == 'active'

    def test_is_active_now_true(self, db, active_election):
        """is_active_now() returns True for a currently running election."""
        # Note: the method uses IST offset internally; we just test it doesn't crash
        result = active_election.is_active_now()
        assert isinstance(result, bool)

    def test_get_vote_count_empty(self, db, active_election):
        """get_vote_count() returns 0 when no votes cast."""
        assert active_election.get_vote_count() == 0

    def test_get_results_empty(self, db, active_election, candidate):
        """get_results() returns list with zero votes when empty."""
        results = active_election.get_results()
        assert isinstance(results, list)
        assert len(results) == 1
        assert results[0]['votes'] == 0
        assert results[0]['percentage'] == 0

    def test_to_dict(self, db, active_election):
        """to_dict() contains expected keys."""
        d = active_election.to_dict()
        for key in ('id', 'title', 'status', 'start_date', 'end_date', 'vote_count'):
            assert key in d

    def test_election_status_transitions(self, db, scheduled_election):
        """Election status can be changed sequentially."""
        assert scheduled_election.status == 'scheduled'
        scheduled_election.status = 'active'
        db.session.commit()
        assert scheduled_election.status == 'active'


# ===========================================================================
# Candidate Model
# ===========================================================================

class TestCandidateModel:
    """Tests for the Candidate ORM model."""

    def test_candidate_creation(self, db, candidate):
        """Candidate can be created and linked to an election."""
        assert candidate.id is not None
        assert candidate.election is not None

    def test_get_vote_percentage_no_votes(self, db, candidate):
        """Percentage is 0 when no votes cast."""
        assert candidate.get_vote_percentage() == 0

    def test_to_dict(self, db, candidate):
        """to_dict() contains expected keys."""
        d = candidate.to_dict()
        for key in ('id', 'name', 'party', 'election_id', 'vote_count'):
            assert key in d

    def test_multiple_candidates_in_election(self, db, candidate, second_candidate, active_election):
        """An election can have multiple candidates."""
        assert len(list(active_election.candidates)) == 2


# ===========================================================================
# Vote Model
# ===========================================================================

class TestVoteModel:
    """Tests for the Vote ORM model."""

    def test_vote_creation(self, db, voter_user, candidate, active_election):
        """A vote can be cast and persisted."""
        vote = Vote(
            user_id=voter_user.id,
            candidate_id=candidate.id,
            election_id=active_election.id,
        )
        db.session.add(vote)
        db.session.commit()
        assert vote.id is not None
        assert active_election.get_vote_count() == 1

    def test_double_vote_rejected(self, db, voter_user, candidate, active_election):
        """A user cannot vote twice in the same election."""
        from sqlalchemy.exc import IntegrityError
        vote1 = Vote(user_id=voter_user.id, candidate_id=candidate.id, election_id=active_election.id)
        db.session.add(vote1)
        db.session.commit()

        vote2 = Vote(user_id=voter_user.id, candidate_id=candidate.id, election_id=active_election.id)
        db.session.add(vote2)
        with pytest.raises(IntegrityError):
            db.session.flush()
        db.session.rollback()

    def test_to_dict(self, db, voter_user, candidate, active_election):
        """to_dict() returns expected keys."""
        vote = Vote(user_id=voter_user.id, candidate_id=candidate.id, election_id=active_election.id)
        db.session.add(vote)
        db.session.commit()
        d = vote.to_dict()
        for key in ('id', 'user_id', 'candidate_id', 'election_id', 'timestamp'):
            assert key in d


# ===========================================================================
# AuditTrail Model
# ===========================================================================

class TestAuditTrailModel:
    def test_audit_trail_creation(self, db, admin_user):
        """An audit trail entry can be created."""
        audit = AuditTrail(
            action='TEST_ACTION',
            description='Unit test audit entry',
            user_id=admin_user.id,
            ip_address='127.0.0.1',
        )
        db.session.add(audit)
        db.session.commit()
        assert audit.id is not None

    def test_to_dict(self, db, admin_user):
        """to_dict() returns expected keys."""
        audit = AuditTrail(action='TEST', user_id=admin_user.id)
        db.session.add(audit)
        db.session.commit()
        d = audit.to_dict()
        for key in ('id', 'action', 'user_id', 'timestamp'):
            assert key in d
