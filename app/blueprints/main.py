from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_wtf.csrf import generate_csrf
from app.models import db, Election, Candidate, Vote, User
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone, timedelta
from functools import wraps
import logging

logger = logging.getLogger(__name__)

main_bp = Blueprint('main', __name__)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@main_bp.route('/')
def index():
    # Show the beautiful landing page to everyone
    return render_template('main/index.html')

@main_bp.route('/vote', methods=['GET', 'POST'])
@login_required
def vote():
    user_id = session.get('user_id')
    if not user_id:
        flash('Please log in to access this page.', 'danger')
        return redirect(url_for('auth.login'))
    
    # --- SECURITY CHECK: VERIFICATION ---
    user = User.query.get(user_id)
    if not user:
        session.clear()
        return redirect(url_for('auth.login'))
        
    # Only check verification for non-admin users (optional, but good practice)
    if user.role != 'admin' and not user.verified:
        flash('Your account is pending verification. Please wait for admin approval.', 'warning')
        # We can render a simple "wait" view or redirect to logout/results
        return redirect(url_for('main.results')) 
    # ------------------------------------

    now = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=5, minutes=30)

    # Get active elections with optimized query
    active_election = Election.query.filter(
        Election.status == 'active',
        Election.start_date <= now,
        Election.end_date > now
    ).first()

    if request.method == 'POST':
        if not active_election:
            flash('No active election available', 'danger')
            return redirect(url_for('main.vote'))

        try:
            votes_cast = 0
            
            # Get candidate selected for this election
            candidate_id = request.form.get('candidate')
            
            if candidate_id:
                candidate_id = int(candidate_id)
                candidate = Candidate.query.get(candidate_id)
                
                # Validate candidate
                if candidate and candidate.election_id == active_election.id:
                    # Check if already voted for this election
                    existing_vote = Vote.query.filter_by(
                        user_id=user_id, 
                        election_id=active_election.id
                    ).first()
                    
                    if not existing_vote:
                        vote = Vote(
                            user_id=user_id, 
                            candidate_id=candidate.id, 
                            election_id=active_election.id
                        )
                        db.session.add(vote)
                        votes_cast += 1
            
            if votes_cast > 0:
                db.session.commit()
                flash(f'Successfully cast your vote!', 'success')
            else:
                flash('No vote was cast. You may have already voted for this election or made no selection.', 'warning')
                
            return redirect(url_for('main.vote'))
            
        except IntegrityError:
            db.session.rollback()
            logger.warning(f'IntegrityError for user {user_id} voting in election {active_election.id}')
            flash('Vote failed: You may have already voted for this candidate.', 'danger')
        except Exception as e:
            logger.error(f'Vote error: {str(e)}')
            db.session.rollback()
            flash('An error occurred. Please try again.', 'danger')

    return render_template('main/vote.html', election=active_election, csrf_token=generate_csrf())

@main_bp.route('/results')
@login_required
def results():
    # Get published elections with optimized query using joins
    published_elections = Election.query.filter_by(status='published').all()
    results_data = []

    for election in published_elections:
        # Use optimized query with join to get vote counts
        candidates_with_votes = db.session.query(
            Candidate,
            db.func.count(Vote.id).label('vote_count')
        ).outerjoin(Vote).filter(Candidate.election_id == election.id).group_by(Candidate.id).all()

        candidate_results = []
        for candidate, vote_count in candidates_with_votes:
            candidate_results.append({
                'name': candidate.name,
                'party': candidate.party,
                'symbol': candidate.symbol,
                'votes': vote_count
            })
        candidate_results.sort(key=lambda x: x['votes'], reverse=True)
        results_data.append({
            'election': election,
            'results': candidate_results
        })

    return render_template('main/results.html', results_data=results_data)