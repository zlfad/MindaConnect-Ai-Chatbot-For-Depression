"""
Mental health tips routes.

This module handles displaying personalized mental health tips
based on the user's latest PHQ-9 severity level.
"""

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import PHQ9Result, Tip

bp = Blueprint('tips', __name__)


@bp.route('/personalized')
@login_required
def personalized():
    """
    Display personalized mental health tips based on user's latest PHQ-9 severity.
    
    If user hasn't completed a PHQ-9 assessment, suggests they take one.
    Otherwise, displays tips matching their current severity level.
    """
    # Get user's latest PHQ-9 result
    latest_result = PHQ9Result.query.filter_by(user_id=current_user.id)\
        .order_by(PHQ9Result.date.desc())\
        .first()
    
    if not latest_result:
        flash('Please complete a PHQ-9 assessment to receive personalized tips.', 'info')
        return redirect(url_for('phq9.assessment'))
    
    # Get tips matching the user's severity level
    tips = Tip.query.filter_by(
        severity_level=latest_result.severity,
        active=True
    ).order_by(Tip.created_at.desc()).all()
    
    context = {
        'severity': latest_result.severity,
        'tips': tips,
        'latest_score': latest_result.total_score
    }
    
    return render_template('tips/personalized.html', **context)


@bp.route('/all')
@login_required
def all_tips():
    """
    Display all available mental health tips.
    Organized by severity level.
    """
    tips_by_severity = {}
    
    # Get all active tips
    all_tips = Tip.query.filter_by(active=True).order_by(Tip.created_at.desc()).all()
    
    # Group tips by severity level
    for tip in all_tips:
        if tip.severity_level not in tips_by_severity:
            tips_by_severity[tip.severity_level] = []
        tips_by_severity[tip.severity_level].append(tip)
    
    return render_template('tips/all.html', tips_by_severity=tips_by_severity)

