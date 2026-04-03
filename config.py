import os
from datetime import timedelta

class Config:
    
    # Flask configuration to secure sessions and cookies.
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production-mindaconnect' 
    
    # Database configuration - MySQL connection string
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root@localhost:3306/mindaconnect'
    
    # SQLAlchemy configuration
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False  
    
    # Session configuration
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # Upload configuration 
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = 'app/static/uploads'
    
    # Pagination
    ITEMS_PER_PAGE = 10

    # Mail Configuration
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.googlemail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS') is not None or True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    ADMINS = ['your-email@example.com']

