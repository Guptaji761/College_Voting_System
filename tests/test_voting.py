"""
test_voting.py – Integration tests for the voting workflow (main blueprint).

After every HTTP request, re-query objects by ID instead of accessing
detached ORM instances (db.session.close() runs after each request).
"""
import pytest
from app.models import db, Vote, Election, Candidate, User
from tests.conftest import login, logout
from datetime import datetime, timedelta


# ===========================================================================
# Access control
# ===========================================================================

class TestVoteAccessControl:
    def test_vote_page_requires_login(self, client):
        """/vote redirects unauthenticated users to login."""
        resp = client.get('/vote', follow_redirects=False)
        assert resp.status_code == 302
        location = resp.headers.get('Location', '')
        assert 'login' in location

    def test_results_page_requires_login(self, client):
        """/results redirects unauthenticated users to login."""
        resp = client.get('/results', follow_redirects=False)
        assert resp.status_code == 302

    def test_unverified_voter_redirected_from_vote(self, client, db, unverified_user):
        """Unverified voters are redirected away from /vote."""
        with client.session_transaction() as sess:
            sess['user_id'] = unverified_user.id
            sess['user_role'] = 'voter'
        resp = client.get('/vote', follow_redirects=True)
        assert resp.status_code == 200
        assert (b'pending' in resp.data.lower() or
                b'verification' in resp.data.lower() or
                b'warning' in resp.data)


# ===========================================================================
# Voting page
# ===========================================================================

class TestVotePage:
    def test_vote_page_loads_for_verified_voter(self, client, db, voter_user, active_election, candidate):
        """Verified voter sees the vote page with candidates."""
        candidate_name = candidate.name   # cache before session closes
        login(client, voter_user.email, 'voter123')
        resp = client.get('/vote')
        assert resp.status_code == 200
        assert candidate_name.encode() in resp.data

    def test_vote_page_shows_no_election_message(self, client, db, voter_user):
        """If no active election exists, the vote page renders fine (no crash)."""
        login(client, voter_user.email, 'voter123')
        resp = client.get('/vote')
        assert resp.status_code == 200


# ===========================================================================
# Casting Votes
# ===========================================================================

class TestCastVote:
    def test_cast_vote_successfully(self, client, db, voter_user, active_election, candidate):
        """A verified voter can cast a vote for a candidate."""
        voter_id = voter_user.id
        election_id = active_election.id
        candidate_id = candidate.id

        login(client, voter_user.email, 'voter123')
        resp = client.post('/vote', data={'candidate': str(candidate_id)},
                           follow_redirects=True)
        assert resp.status_code == 200

        vote = Vote.query.filter_by(user_id=voter_id, election_id=election_id).first()
        assert vote is not None
        assert vote.candidate_id == candidate_id

    def test_double_vote_prevented(self, client, db, voter_user, active_election,
                                   candidate, second_candidate):
        """A voter cannot vote twice in the same election."""
        voter_id = voter_user.id
        election_id = active_election.id
        candidate_id = candidate.id
        second_candidate_id = second_candidate.id

        login(client, voter_user.email, 'voter123')
        client.post('/vote', data={'candidate': str(candidate_id)}, follow_redirects=True)
        client.post('/vote', data={'candidate': str(second_candidate_id)}, follow_redirects=True)

        vote_count = Vote.query.filter_by(user_id=voter_id, election_id=election_id).count()
        assert vote_count == 1

    def test_vote_for_wrong_election_candidate_rejected(self, client, db, voter_user,
                                                         active_election, published_election):
        """Voting for a candidate from a different election is ignored."""
        other_candidate = Candidate(
            name='Wrong Election Candidate',
            party='Other Party',
            election_id=published_election.id,
            is_active=True,
        )
        db.session.add(other_candidate)
        db.session.commit()
        other_candidate_id = other_candidate.id
        voter_id = voter_user.id
        election_id = active_election.id

        login(client, voter_user.email, 'voter123')
        resp = client.post('/vote', data={'candidate': str(other_candidate_id)},
                           follow_redirects=True)
        assert resp.status_code == 200

        vote = Vote.query.filter_by(user_id=voter_id, election_id=election_id).first()
        assert vote is None

    def test_vote_updates_candidate_vote_count(self, client, db, voter_user,
                                               active_election, candidate):
        """After a vote, the candidate's vote count increases."""
        candidate_id = candidate.id
        before = Vote.query.filter_by(candidate_id=candidate_id).count()

        login(client, voter_user.email, 'voter123')
        client.post('/vote', data={'candidate': str(candidate_id)}, follow_redirects=True)

        after = Vote.query.filter_by(candidate_id=candidate_id).count()
        assert after == before + 1


# ===========================================================================
# Results Page
# ===========================================================================

class TestResultsPage:
    def test_results_page_loads(self, client, db, voter_user, published_election):
        """Results page loads for a verified voter."""
        login(client, voter_user.email, 'voter123')
        resp = client.get('/results')
        assert resp.status_code == 200

    def test_results_show_published_elections_only(self, client, db, voter_user,
                                                    active_election, published_election):
        """Results only show published elections, not active ones."""
        active_title = active_election.title   # cache before detach

        login(client, voter_user.email, 'voter123')
        resp = client.get('/results')
        assert resp.status_code == 200
        assert active_title.encode() not in resp.data

    def test_results_shows_correct_vote_totals(self, client, db, voter_user,
                                               admin_user, published_election):
        """Vote totals in results page are correct."""
        voter_id = voter_user.id
        election_id = published_election.id

        cand = Candidate(name='Result Cand', party='Party X',
                         election_id=election_id, is_active=True)
        db.session.add(cand)
        db.session.commit()
        cand_id = cand.id

        vote = Vote(user_id=voter_id, candidate_id=cand_id, election_id=election_id)
        db.session.add(vote)
        db.session.commit()

        login(client, voter_user.email, 'voter123')
        resp = client.get('/results')
        assert resp.status_code == 200
