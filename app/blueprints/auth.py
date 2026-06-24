from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, EmailField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.models import db, User
from werkzeug.security import generate_password_hash, check_password_hash
import logging

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__)

# --- Helper Function to Auto-Generate Student ID ---
def generate_student_id():
    last_user = User.query.order_by(User.id.desc()).first()
    
    if not last_user or not last_user.voter_id or not last_user.voter_id.startswith('U'):
        return 'U0001'
    
    try:
        # Extract number (e.g., '0001' from 'U0001') and increment
        last_number = int(last_user.voter_id[1:]) 
        new_number = last_number + 1
        # Format back to U0002, U0003, etc.
        return f"U{new_number:04d}"
    except ValueError:
        return 'U0001'
# ------------------------------------------------------

class RegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = EmailField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    
   
    submit = SubmitField('Register') 
    # --------------------------

    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError('Email already registered.')
        
        # Add college domain validation
        if not field.data.endswith('@college.edu'):
            raise ValidationError('Must use college email address (@college.edu)')

class LoginForm(FlaskForm):
    email = EmailField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class ResetPasswordForm(FlaskForm):
    email = EmailField('Email', validators=[DataRequired(), Email()])
    voter_id = StringField('Voter ID', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Reset Password')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        try:
            hashed_password = generate_password_hash(form.password.data)
            
            # Auto-generate student ID instead of using form input
            new_student_id = generate_student_id()

            new_user = User(
                name=form.name.data,
                email=form.email.data,
                password_hash=hashed_password,
                voter_id=new_student_id,
                role='voter',  # Explicitly set role
                verified=False  # Explicitly set verification status
            )
            db.session.add(new_user)
            db.session.commit()
            
            logger.info(f'New user registered: {form.email.data} with ID {new_student_id}')
            flash(f'Registration successful! Your Student ID is {new_student_id}. Your account is pending admin verification before you can vote.', 'info')
            return redirect(url_for('auth.login'))
        except Exception as e:
            logger.error(f'Registration error: {str(e)}')
            db.session.rollback()
            flash('Registration failed. Please try again.', 'danger')

    return render_template('auth/register.html', form=form)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            # Check if user is verified (except admin users)
            if user.role != 'admin' and not user.verified:
                flash('Your account is pending verification. Please wait for admin approval.', 'warning')
                return redirect(url_for('auth.login'))
            
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_role'] = user.role
            logger.info(f'User logged in: {form.email.data}')
            flash('Login successful!', 'success')
            
            if user.role == 'admin':
                return redirect(url_for('admin.admin'))
            else:
                return redirect(url_for('main.vote'))
        else:
            logger.warning(f'Failed login attempt: {form.email.data}')
            flash('Invalid email or password', 'danger')

    return render_template('auth/login.html', form=form)

@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if 'user_id' in session:
        return redirect(url_for('main.index'))
        
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data, voter_id=form.voter_id.data).first()
        
        if user:
            user.password_hash = generate_password_hash(form.new_password.data)
            db.session.commit()
            logger.info(f'Password reset for user: {user.email}')
            flash('Password reset successful! You can now login.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Invalid Email or Voter ID combination.', 'danger')
            
    return render_template('auth/reset_password.html', form=form)

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('main.index'))