from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_wtf import FlaskForm
from wtforms import StringField, DateTimeLocalField, SelectField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length, ValidationError, Email
from app.models import db, Election, Candidate, User, Vote, AuditTrail
from werkzeug.security import generate_password_hash
from functools import wraps
import logging
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

admin_bp = Blueprint('admin', __name__)

# --- Helper Functions ---

def get_indian_time():
    """Returns current time in Indian Standard Time (UTC+5:30)"""
    return datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=5, minutes=30)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        if session.get('user_role') != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

def generate_voter_id():
    """Generates a sequential Voter ID like U0001, U0002..."""
    last_user = User.query.order_by(User.id.desc()).first()
    
    # If no users exist or format is different, start with U0001
    if not last_user or not last_user.voter_id or not last_user.voter_id.startswith('U'):
        return 'U0001'
    
    try:
        # Extract the number part (e.g., '0001') and increment
        last_number = int(last_user.voter_id[1:]) 
        new_number = last_number + 1
        # Format back to 4 digits with U prefix
        return f"U{new_number:04d}"
    except ValueError:
        return 'U0001'

def generate_student_id():
    """Generates a sequential Student ID like U0001, U0002..."""
    last_user = User.query.order_by(User.id.desc()).first()
    
    # If no users exist or format is different, start with U0001
    if not last_user or not last_user.voter_id or not last_user.voter_id.startswith('U'):
        return 'U0001'
    
    try:
        # Extract the number part (e.g., '0001') and increment
        last_number = int(last_user.voter_id[1:]) 
        new_number = last_number + 1
        # Format back to 4 digits with U prefix
        return f"U{new_number:04d}"
    except ValueError:
        return 'U0001'

# --- Forms ---

class ElectionForm(FlaskForm):
    title = StringField('Election Title', validators=[DataRequired(), Length(min=5, max=200)])
    start_date = DateTimeLocalField('Start Date & Time', validators=[DataRequired()])
    end_date = DateTimeLocalField('End Date & Time', validators=[DataRequired()])

    def validate_end_date(self, field):
        if self.start_date.data and field.data <= self.start_date.data:
            raise ValidationError('End date must be after start date.')

class CandidateForm(FlaskForm):
    election_id = SelectField('Election', coerce=int, validators=[DataRequired()])
    name = StringField('Candidate Name', validators=[DataRequired(), Length(min=2, max=100)])
    party = StringField('Party', validators=[Length(max=100)])
    symbol = StringField('Symbol', validators=[Length(max=100)])

class MemberForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    role = SelectField('Role', coerce=str, validators=[DataRequired()], 
                      choices=[('voter', 'Voter'), ('admin', 'Admin')])

# --- Dashboard Route ---

@admin_bp.route('/')
@admin_required
def admin():
    elections = Election.query.order_by(Election.start_date.desc()).all()
    total_users = User.query.count()
    total_elections = Election.query.count()
    active_elections = Election.query.filter_by(status='active').count()
    
    # Calculate Pending Users for Dashboard Card
    try:
        pending_users = User.query.filter_by(verified=False).count()
    except:
        pending_users = 0
        
    total_votes = Vote.query.count()
    total_candidates = Candidate.query.count()
    
    now = get_indian_time()

    return render_template('admin/admin.html', 
                         elections=elections, 
                         total_users=total_users,
                         total_elections=total_elections, 
                         active_elections=active_elections,
                         pending_users=pending_users,
                         total_votes=total_votes,
                         total_candidates=total_candidates,
                         now=now)

# --- Election Management ---

@admin_bp.route('/schedule', methods=['GET', 'POST'])
@admin_required
def schedule_election():
    form = ElectionForm()
    if form.validate_on_submit():
        try:
            election = Election(
                title=form.title.data,
                start_date=form.start_date.data,
                end_date=form.end_date.data
            )
            db.session.add(election)
            db.session.commit()
            logger.info(f'Election scheduled: {form.title.data}')
            flash('Election scheduled successfully!', 'success')
            return redirect(url_for('admin.admin'))
        except Exception as e:
            logger.error(f'Election scheduling error: {str(e)}')
            db.session.rollback()
            flash('Failed to schedule election. Please try again.', 'danger')

    return render_template('admin/schedule.html', form=form)

@admin_bp.route('/start/<int:election_id>')
@admin_required
def start_election(election_id):
    election = Election.query.get_or_404(election_id)
    if election.status == 'scheduled':
        # Use IST since DateTimeLocalField stores time in the user's local timezone
        now = get_indian_time()
        
        # Check if election is scheduled for the past (more than 1 hour ago)
        if election.start_date < now - timedelta(hours=1):
            flash('Cannot start election: Scheduled date was in the past. Please reschedule the election.', 'danger')
            return redirect(url_for('admin.admin'))
        
        # Check if election is scheduled for the distant future (more than 1 hour from now)
        if election.start_date > now + timedelta(hours=1):
            flash('Cannot start election: Scheduled date is in the future. Please wait until the scheduled time or reschedule.', 'danger')
            return redirect(url_for('admin.admin'))
        
        election.status = 'active'
        # Only update start date if it's slightly in the future (within 1 hour)
        if election.start_date > now:
            election.start_date = now
        db.session.commit()
        flash('Election started!', 'success')
    else:
        flash('Cannot start election', 'danger')
    return redirect(url_for('admin.admin'))

@admin_bp.route('/end/<int:election_id>')
@admin_required
def end_election(election_id):
    election = Election.query.get_or_404(election_id)
    if election.status == 'active':
        election.status = 'ended'
        db.session.commit()
        flash('Election ended!', 'success')
    else:
        flash('Cannot end election', 'danger')
    return redirect(url_for('admin.admin'))

@admin_bp.route('/publish/<int:election_id>')
@admin_required
def publish_results(election_id):
    election = Election.query.get_or_404(election_id)
    if election.status == 'ended':
        election.status = 'published'
        db.session.commit()
        flash('Results published!', 'success')
    else:
        flash('Cannot publish results', 'danger')
    return redirect(url_for('admin.admin'))

@admin_bp.route('/delete/<int:election_id>')
@admin_required
def delete_election(election_id):
    election = Election.query.get_or_404(election_id)
    
    # Only allow deletion of published elections
    if election.status != 'published':
        flash('Can only delete published elections!', 'danger')
        return redirect(url_for('admin.admin'))
    
    try:
        # Log the deletion
        from app.models import AuditTrail
        audit = AuditTrail(
            action='DELETE_ELECTION',
            description=f'Admin deleted election {election.title} (ID: {election.id})',
            user_id=session.get('user_id'),
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        db.session.add(audit)
        
        # Delete the election (cascade will handle candidates and votes)
        db.session.delete(election)
        db.session.commit()
        
        flash(f'Election "{election.title}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting election: {e}")
        flash('Error deleting election. Please try again.', 'danger')
    
    return redirect(url_for('admin.admin'))

@admin_bp.route('/audit-trail')
@admin_required
def audit_trail():
    page = request.args.get('page', 1, type=int)
    action_filter = request.args.get('action', '')
    
    # Build query
    query = AuditTrail.query
    if action_filter:
        query = query.filter(AuditTrail.action.ilike(f'%{action_filter}%'))
    
    # Order by timestamp descending
    audit_logs = query.order_by(AuditTrail.timestamp.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/audit_trail.html', 
                         audit_logs=audit_logs, 
                         action_filter=action_filter)

# --- User Management ---

@admin_bp.route('/users')
@admin_required
def manage_users():
    users = User.query.all()
    try:
        pending_users = User.query.filter_by(verified=False).count()
        verified_count = User.query.filter_by(verified=True).count()
    except:
        pending_users = 0
        verified_count = 0
    return render_template('admin/manage_users.html', users=users, pending_users=pending_users, verified_count=verified_count)

@admin_bp.route('/users/add', methods=['GET', 'POST'])
@admin_required
def add_member():
    form = MemberForm()
    if form.validate_on_submit():
        try:
            if User.query.filter_by(email=form.email.data).first():
                flash('Email already registered.', 'warning')
                return render_template('admin/add_member.html', form=form)

            hashed_password = generate_password_hash(form.password.data)
            
            # Use the new helper function for consistent ID generation
            student_id = generate_student_id()
            
            new_user = User(
                name=form.name.data,
                email=form.email.data,
                password_hash=hashed_password,
                voter_id=student_id,
                role=form.role.data,
                verified=True # Admin added users are verified by default
            )
            db.session.add(new_user)
            db.session.commit()
            
            role_text = "Admin" if form.role.data == 'admin' else "Voter"
            flash(f'{role_text} {form.name.data} added successfully with ID {student_id}!', 'success')
            return redirect(url_for('admin.manage_users'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error adding member: {e}")
            flash('Error adding member.', 'danger')
            
    return render_template('admin/add_member.html', form=form)

@admin_bp.route('/users/verify/<int:user_id>')
@admin_required
def verify_user(user_id):
    user = User.query.get_or_404(user_id)
    
    # Prevent admin from modifying their own verification status
    if user.id == session['user_id']:
        flash('Cannot modify your own verification status!', 'danger')
        return redirect(url_for('admin.manage_users'))
    
    user.verified = True
    db.session.commit()
    
    # Log the verification action
    from app.models import AuditTrail
    audit = AuditTrail(
        action='VERIFY_USER',
        description=f'Admin verified user {user.name} (ID: {user.id})',
        user_id=session.get('user_id'),
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent')
    )
    db.session.add(audit)
    db.session.commit()
    
    flash(f'User {user.name} verified!', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/users/unverify/<int:user_id>')
@admin_required
def unverify_user(user_id):
    user = User.query.get_or_404(user_id)
    
    # Prevent admin from modifying their own verification status
    if user.id == session['user_id']:
        flash('Cannot modify your own verification status!', 'danger')
        return redirect(url_for('admin.manage_users'))
    
    # Prevent unverifying other admins
    if user.role == 'admin':
        flash('Cannot unverify admin account!', 'danger')
        return redirect(url_for('admin.manage_users'))
    
    user.verified = False
    db.session.commit()
    
    # Log the unverification action
    from app.models import AuditTrail
    audit = AuditTrail(
        action='UNVERIFY_USER',
        description=f'Admin unverified user {user.name} (ID: {user.id})',
        user_id=session.get('user_id'),
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent')
    )
    db.session.add(audit)
    db.session.commit()
    
    flash(f'User {user.name} unverified!', 'warning')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/users/delete/<int:user_id>')
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        flash('Cannot delete admin account!', 'danger')
    else:
        # Note: Cascade delete in models.py handles the votes automatically now
        db.session.delete(user)
        db.session.commit()
        flash('User deleted successfully.', 'success')
    return redirect(url_for('admin.manage_users'))

# --- Candidate Management ---

@admin_bp.route('/candidates')
@admin_required
def manage_candidates():
    candidates = Candidate.query.all()
    return render_template('admin/manage_candidates.html', candidates=candidates)

@admin_bp.route('/add_candidate', methods=['GET', 'POST'])
@admin_required
def add_candidate():
    form = CandidateForm()
    elections = Election.query.filter(Election.status.in_(['scheduled', 'active'])).all()
    form.election_id.choices = [(e.id, e.title) for e in elections]

    if form.validate_on_submit():
        try:
            candidate = Candidate(
                name=form.name.data,
                party=form.party.data,
                symbol=form.symbol.data,
                election_id=form.election_id.data
            )
            db.session.add(candidate)
            db.session.commit()
            flash('Candidate added successfully!', 'success')
            return redirect(url_for('admin.manage_candidates'))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error adding candidate: {e}")
            flash('Error adding candidate.', 'danger')
            
    return render_template('admin/add_candidate.html', form=form)

@admin_bp.route('/candidates/delete/<int:candidate_id>')
@admin_required
def delete_candidate(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    
    # Optional: Prevent deletion if election is active to preserve integrity
    if candidate.election.status in ['active', 'ended', 'published']:
        flash('Cannot delete candidate from an active or completed election.', 'danger')
    else:
        db.session.delete(candidate)
        db.session.commit()
        flash('Candidate deleted.', 'success')
    return redirect(url_for('admin.manage_candidates'))

# --- Emergency Freeze Routes ---

@admin_bp.route('/freeze-election/<int:election_id>', methods=['POST'])
@admin_required
def freeze_election(election_id):
    election = Election.query.get_or_404(election_id)
    
    if election.status == 'active':
        election.is_active = False
        db.session.commit()
        flash(f'🚨 Election "{election.title}" has been FROZEN due to emergency!', 'warning')
        
        # Log the emergency freeze
        from app.models import AuditTrail
        audit = AuditTrail(
            action='EMERGENCY_FREEZE',
            description=f'Election {election.title} (ID: {election.id}) frozen by admin',
            user_id=session.get('user_id')
        )
        db.session.add(audit)
        db.session.commit()
        
    else:
        flash('Only active elections can be frozen.', 'danger')
    
    return redirect(url_for('admin.admin'))

@admin_bp.route('/unfreeze-election/<int:election_id>', methods=['POST'])
@admin_required
def unfreeze_election(election_id):
    election = Election.query.get_or_404(election_id)
    
    if election.status == 'active':
        election.is_active = True
        db.session.commit()
        flash(f'✅ Election "{election.title}" has been UNFROZEN and resumed!', 'success')
        
        # Log the unfreeze action
        from app.models import AuditTrail
        audit = AuditTrail(
            action='EMERGENCY_UNFREEZE',
            description=f'Election {election.title} (ID: {election.id}) unfrozen by admin',
            user_id=session.get('user_id')
        )
        db.session.add(audit)
        db.session.commit()
        
    else:
        flash('Only active elections can be unfrozen.', 'danger')
    
    return redirect(url_for('admin.admin'))

@admin_bp.route('/freeze-all-elections', methods=['POST'])
@admin_required
def freeze_all_elections():
    """Emergency freeze all active elections"""
    active_elections = Election.query.filter_by(status='active', is_active=True).all()
    
    if active_elections:
        for election in active_elections:
            election.is_active = False
        
        db.session.commit()
        flash(f'🚨 EMERGENCY: All {len(active_elections)} active elections have been FROZEN!', 'danger')
        
        # Log the emergency action
        from app.models import AuditTrail
        audit = AuditTrail(
            action='EMERGENCY_FREEZE_ALL',
            description=f'All {len(active_elections)} active elections frozen by admin',
            user_id=session.get('user_id')
        )
        db.session.add(audit)
        db.session.commit()
    else:
        flash('No active elections to freeze.', 'info')
    
    return redirect(url_for('admin.admin'))

@admin_bp.route('/unfreeze-all-elections', methods=['POST'])
@admin_required
def unfreeze_all_elections():
    """Unfreeze all frozen elections"""
    frozen_elections = Election.query.filter_by(status='active', is_active=False).all()
    
    if frozen_elections:
        for election in frozen_elections:
            election.is_active = True
        
        db.session.commit()
        flash(f'✅ All {len(frozen_elections)} frozen elections have been UNFROZEN and resumed!', 'success')
        
        # Log the unfreeze action
        from app.models import AuditTrail
        audit = AuditTrail(
            action='EMERGENCY_UNFREEZE_ALL',
            description=f'All {len(frozen_elections)} frozen elections unfrozen by admin',
            user_id=session.get('user_id')
        )
        db.session.add(audit)
        db.session.commit()
    else:
        flash('No frozen elections to unfreeze.', 'info')
    
    return redirect(url_for('admin.admin'))