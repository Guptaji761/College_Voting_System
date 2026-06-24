import os
import sys
import traceback
from flask import Flask, render_template, request, send_from_directory, jsonify
from flask_wtf.csrf import CSRFProtect, CSRFError
from .models import db
from dotenv import load_dotenv
import logging
from .extensions import limiter
from functools import wraps
import time
from threading import Lock
from sqlalchemy import text

# Load environment variables from .env
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =============================================================================
# CRASH PROTECTION SYSTEM
# =============================================================================

class CrashProtection:
    def __init__(self):
        self.request_count = 0
        self.error_count = 0
        self.last_error_time = 0
        self.lock = Lock()
        self.circuit_breaker_open = False
        self.circuit_breaker_time = 0
        
    def check_request_rate(self):
        """Check if request rate is too high (potential DDoS)"""
        with self.lock:
            self.request_count += 1
            current_time = time.time()
            
            # Reset counter every minute
            if current_time - self.last_error_time > 60:
                self.request_count = 0
                self.error_count = 0
                
            # If too many requests in short time, trigger protection
            if self.request_count > 1000:  # 1000 requests per minute threshold
                return False
        return True
        
    def check_error_rate(self):
        """Check if error rate is too high"""
        with self.lock:
            current_time = time.time()
            
            # If too many errors in last minute, open circuit breaker
            if self.error_count > 50 and (current_time - self.last_error_time < 60):
                self.circuit_breaker_open = True
                self.circuit_breaker_time = current_time
                return False
                
            # Reset circuit breaker after 5 minutes
            if self.circuit_breaker_open and (current_time - self.circuit_breaker_time > 300):
                self.circuit_breaker_open = False
                self.error_count = 0
                
        return not self.circuit_breaker_open
        
    def record_error(self):
        """Record an error occurrence"""
        with self.lock:
            self.error_count += 1
            self.last_error_time = time.time()

# Initialize crash protection
crash_protection = CrashProtection()

def create_app():
    app = Flask(__name__)

    # CONFIGURATION
    # Use os.getenv to read from .env; fallback to a permanent string for development
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'ballotboxx-static-dev-key')
    app.config['WTF_CSRF_ENABLED'] = True
    app.config['WTF_CSRF_SECRET_KEY'] = os.getenv('CSRF_SECRET_KEY', 'ballotboxx-csrf-static-key')
    
    # Increase CSRF expiration to 2 hours (7200 seconds) to prevent "Expired" errors
    app.config['WTF_CSRF_TIME_LIMIT'] = 7200 
    
    # Database URI Construction
    # TEST_DATABASE_URI takes priority (set in conftest.py before any import)
    # so pytest can inject 'sqlite:///:memory:' without touching .env.
    test_db_uri = os.getenv('TEST_DATABASE_URI')
    if test_db_uri:
        app.config['SQLALCHEMY_DATABASE_URI'] = test_db_uri
    else:
        db_user = os.getenv('DB_USER', 'root')
        db_pass = os.getenv('DB_PASSWORD', 'root')
        db_host = os.getenv('DB_HOST', 'localhost')
        db_port = os.getenv('DB_PORT', '3306')
        db_name = os.getenv('DB_NAME', 'voting_db')
        app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Initialize extensions
    db.init_app(app)
    csrf = CSRFProtect(app)
    limiter.init_app(app)

    # Import blueprints
    from .blueprints import auth_bp, admin_bp, main_bp

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(main_bp)

    # =============================================================================
    # MIDDLEWARE
    # =============================================================================

    @app.before_request
    def protect_request():
        """Apply crash protection before each request"""
        # Check request rate
        if not crash_protection.check_request_rate():
            logger.error("Request rate limit exceeded - potential DDoS attack")
            return jsonify({"error": "Service temporarily unavailable"}), 429
            
        # Check error rate (circuit breaker)
        if not crash_protection.check_error_rate():
            logger.error("Circuit breaker open - too many errors")
            return jsonify({"error": "Service temporarily unavailable"}), 503

    @app.before_request
    def protect_database():
        """Protect database from overload"""
        # Skip DB ping during automated testing – the test DB (SQLite) is
        # already set up by the test fixtures; we don't need the health-check.
        if app.config.get('TESTING'):
            return
        try:
            # Test database connection with text() wrapper
            db.session.execute(text('SELECT 1'))
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            crash_protection.record_error()
            return jsonify({"error": "Database temporarily unavailable"}), 503

    @app.after_request
    def cleanup_request(response):
        """Cleanup after each request"""
        try:
            # Close any unclosed database sessions
            db.session.close()
        except Exception as e:
            logger.error(f"Cleanup error: {e}")
            
        return response

    @app.after_request
    def set_no_cache_headers(response):
        """Prevent caching of pages so that after logout, Back button doesn't show cached logged-in content."""
        if response.content_type and 'text/html' in response.content_type:
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
        return response

    # =============================================================================
    # ROUTES
    # =============================================================================

    @app.route('/favicon.ico')
    def favicon():
        """Serve the favicon or return a 204 No Content response."""
        return '', 204

    @app.route('/health')
    def health_check():
        """Health check endpoint for monitoring"""
        try:
            # Check database connection
            db.session.execute(text('SELECT 1'))
            
            # Get system stats
            health_status = {
                'status': 'healthy',
                'timestamp': time.time(),
                'memory_usage': 'N/A',
                'request_count': crash_protection.request_count,
                'error_count': crash_protection.error_count,
                'circuit_breaker_open': crash_protection.circuit_breaker_open
            }
            
            # Return appropriate status code based on health
            status_code = 200
            if crash_protection.circuit_breaker_open:
                health_status['status'] = 'degraded'
                status_code = 503
                
            return jsonify(health_status), status_code
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return jsonify({
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': time.time()
            }), 503

    # =============================================================================
    # ENHANCED ERROR HANDLERS WITH CRASH PROTECTION
    # =============================================================================

    @app.errorhandler(404)
    def page_not_found(e):
        logger.warning(f'404 error: {request.url}')
        crash_protection.record_error()
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        logger.error(f'500 error: {str(e)}\n{traceback.format_exc()}')
        try:
            db.session.rollback()
        except Exception as db_error:
            logger.error(f'Database rollback failed: {db_error}')
        
        crash_protection.record_error()
        return render_template('errors/500.html'), 500

    @app.errorhandler(403)
    def forbidden(e):
        logger.warning(f'403 error: {request.url}')
        crash_protection.record_error()
        return render_template('errors/403.html'), 403

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        logger.warning(f'CSRF error: {e.description}')
        crash_protection.record_error()
        return render_template('errors/403.html', description=e.description), 400

    @app.errorhandler(429)
    def ratelimit_handler(e):
        logger.warning(f'Rate limit exceeded: {request.url}')
        crash_protection.record_error()
        return render_template('errors/429.html', error=e.description), 429

    # Catch-all exception handler for unhandled errors
    @app.errorhandler(Exception)
    def handle_exception(e):
        logger.error(f'Unhandled exception: {str(e)}\n{traceback.format_exc()}')
        try:
            db.session.rollback()
        except Exception:
            pass
        
        crash_protection.record_error()
        
        # Return JSON for API requests, HTML for web requests
        if request.path.startswith('/api/') or request.headers.get('Content-Type') == 'application/json':
            return jsonify({"error": "Internal server error"}), 500
        else:
            return render_template('errors/500.html'), 500

    return app
