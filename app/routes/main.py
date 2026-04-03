"""
Main routes for the application homepage and general navigation.

This module handles the index page and other general-purpose routes.
"""

from flask import Blueprint, render_template, redirect, url_for  # 👈 added redirect here
from flask_login import login_required, current_user

bp = Blueprint('main', __name__)


@bp.route('/')
def index():
    """
    Homepage endpoint.
    Shows different content based on authentication status.
    """
    # If user is logged in, redirect to their dashboard
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect('/admin/dashboard')
        elif current_user.is_professional():
            return redirect(url_for('professional.dashboard'))
        else:
            # Students see the main dashboard
            return redirect('/dashboard')
    
    # Non-authenticated users see landing page
    return render_template('index.html')


@bp.route('/about')
def about():
    """
    About page endpoint.
    Accessible to all users.
    """
    return render_template('about.html')


@bp.route('/dashboard')
@login_required
def dashboard():
    """
    User dashboard endpoint.
    Displays personalized content based on user role and recent activity.
    """
    # Import here to avoid circular imports
    from app.models import PHQ9Result, Appointment, Tip, CounselingNote
    
    # Get user's recent PHQ-9 results
    recent_phq9 = PHQ9Result.query.filter_by(user_id=current_user.id)\
        .order_by(PHQ9Result.date.desc())\
        .limit(1)\
        .first()
    
    # Get upcoming appointments for students
    upcoming_appointments = None
    tip_of_the_day = None
    
    if current_user.role == 'student':
        upcoming_appointments = Appointment.query.filter_by(
            student_id=current_user.id,
            status='approved'
        ).order_by(Appointment.appointment_date.asc()).limit(3).all()
        
        # Get a random tip based on severity (Tip of the Day)
        if recent_phq9:
            from sqlalchemy.sql.expression import func
            tip_of_the_day = Tip.query.filter_by(
                severity_level=recent_phq9.severity,
                active=True
            ).order_by(func.random()).first()
    
    context = {
        'recent_phq9': recent_phq9,
        'upcoming_appointments': upcoming_appointments,
        'tip_of_the_day': tip_of_the_day
    }
    
    return render_template('dashboard.html', **context)
