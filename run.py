from app import create_app
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# Create Flask application instance
app = create_app()

if __name__ == '__main__':
    # Run development server
    # In production, use a proper WSGI server like gunicorn or uWSGI
    app.run(debug=True, host='0.0.0.0', port=5000)

