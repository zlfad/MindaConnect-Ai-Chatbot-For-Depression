"""
Admin routes for system management.

This module handles administrative functions including user management,
appointment oversight, and tips management.
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models import User, Appointment, RiskFlag, PHQ9Result
from datetime import datetime

bp = Blueprint('admin', __name__)


def admin_required(f):
    """
    Decorator to require admin role for accessing routes.
    
    Usage:
        @bp.route('/admin_route')
        @login_required
        @admin_required
        def admin_function():
            ...
    """
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    
    # Preserve original function name
    decorated_function.__name__ = f.__name__
    return decorated_function


@bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """
    Admin dashboard showing system overview and statistics.
    """
    # Get statistics (KPIs)
    total_users = User.query.count()
    total_students = User.query.filter_by(role='student').count()
    total_professionals = User.query.filter_by(role='professional').count()
    total_admins = User.query.filter_by(role='admin').count()
    total_appointments = Appointment.query.count()
    pending_appointments = Appointment.query.filter_by(status='pending').count()
    total_high_risk_alerts = RiskFlag.query.count()
    total_phq9_tests = PHQ9Result.query.count()
    
    # Get recent data for Notifications Panel
    new_counselors = User.query.filter_by(role='professional').order_by(User.created_at.desc()).limit(5).all()
    new_students = User.query.filter_by(role='student').order_by(User.created_at.desc()).limit(5).all()
    new_appointments = Appointment.query.order_by(Appointment.created_at.desc()).limit(5).all()
    high_risk_alerts = RiskFlag.query.order_by(RiskFlag.timestamp.desc()).limit(5).all()
    
    # Get recent registrations (for table)
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    
    # Prepare Chart Data
    # 1. User Growth (Group by month)
    from sqlalchemy import func
    user_growth_data = db.session.query(
        func.date_format(User.created_at, '%Y-%m').label('month'),
        func.count(User.id)
    ).group_by('month').order_by('month').all()
    
    growth_labels = [r[0] for r in user_growth_data]
    growth_values = [r[1] for r in user_growth_data]
    
    # 2. High-Risk Trend (Group by month)
    risk_trend_data = db.session.query(
        func.date_format(RiskFlag.timestamp, '%Y-%m').label('month'),
        func.count(RiskFlag.id)
    ).group_by('month').order_by('month').all()
    
    risk_labels = [r[0] for r in risk_trend_data]
    risk_values = [r[1] for r in risk_trend_data]
    
    context = {
        'total_users': total_users,
        'total_students': total_students,
        'total_professionals': total_professionals,
        'total_admins': total_admins,
        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'total_high_risk_alerts': total_high_risk_alerts,
        'total_phq9_tests': total_phq9_tests,
        'new_counselors': new_counselors,
        'new_students': new_students,
        'new_appointments': new_appointments,
        'high_risk_alerts': high_risk_alerts,
        'growth_labels': growth_labels,
        'growth_values': growth_values,
        'risk_labels': risk_labels,
        'risk_values': risk_values,
        'recent_users': recent_users
    }
    
    return render_template('admin/dashboard.html', **context)


@bp.route('/users')
@login_required
@admin_required
def users():
    """
    Display all users with management options.
    """
    # Fetch all users
    all_users = User.query.order_by(User.created_at.desc()).all()
    
    # Filter in Python
    counselors = [u for u in all_users if u.role == 'professional']
    students = [u for u in all_users if u.role == 'student']
        
    return render_template('admin/users.html', 
                         users=all_users,
                         counselors=counselors,
                         students=students)


@bp.route('/add_professional', methods=['GET', 'POST'])
@login_required
@admin_required
def add_professional():
    """
    Manually create a professional account.
    """
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        contact_no = request.form.get('contact_no')
        
        # Validation
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('admin/add_professional.html')
            
        try:
            # Create user with professional role.
            # No status field anymore, professionals are active by default/existence.
            user = User(name=name, email=email, role='professional')
            user.set_password(password)
            user.contact_no = contact_no
            
            db.session.add(user)
            db.session.commit()
            
            flash('Professional account created successfully.', 'success')
            return redirect(url_for('admin.users'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error creating account.', 'error')
            
    return render_template('admin/add_professional.html')


@bp.route('/edit_counselor/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_counselor(user_id):
    """
    Edit counselor details.
    """
    user = User.query.get_or_404(user_id)
    
    if user.role != 'professional':
        flash('Can only edit counselor accounts.', 'error')
        return redirect(url_for('admin.users'))
    
    if request.method == 'POST':
        user.name = request.form.get('name')
        user.email = request.form.get('email')
        user.contact_no = request.form.get('contact_no')
        
        try:
            db.session.commit()
            flash('Counselor details updated successfully.', 'success')
            return redirect(url_for('admin.users'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating counselor details.', 'error')
            
    return render_template('admin/edit_counselor.html', user=user)


@bp.route('/toggle_status/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def toggle_status(user_id):
    """
    Toggle counselor status between active and deactivated.
    """
    user = User.query.get_or_404(user_id)
    
    if user.role != 'professional':
        flash('Can only change status of counselors.', 'error')
        return redirect(url_for('admin.users'))
        
    if user.status == 'active':
        user.status = 'deactivated'
        flash(f'Counselor {user.name} deactivated.', 'info')
    elif user.status == 'deactivated':
        user.status = 'active'
        flash(f'Counselor {user.name} activated.', 'success')
        
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash('Error changing status.', 'error')
        
    return redirect(url_for('admin.users'))


@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """
    Delete a user account.
    
    Args:
        user_id: ID of the user to delete
    """
    # Prevent deleting yourself
    if user_id == current_user.id:
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('admin.users'))
    
    user = User.query.get_or_404(user_id)
    
    try:
        db.session.delete(user)
        db.session.commit()
        flash('User deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Failed to delete user.', 'error')
    
    return redirect(url_for('admin.users'))


@bp.route('/appointments')
@login_required
@admin_required
def appointments():
    """
    Display all appointments with oversight capabilities.
    """
    status_filter = request.args.get('status', 'all')
    
    query = Appointment.query
    
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
        
    all_appointments = query.order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('admin/appointments.html', 
                         appointments=all_appointments,
                         current_filter=status_filter)






