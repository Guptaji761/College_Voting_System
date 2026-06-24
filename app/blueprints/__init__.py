"""
Blueprints package for BALLOT BOX voting system
"""

from .auth import auth_bp
from .admin import admin_bp
from .main import main_bp

__all__ = ['auth_bp', 'admin_bp', 'main_bp']
