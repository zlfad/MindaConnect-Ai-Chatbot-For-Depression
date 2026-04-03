"""
PHQ-9 depression assessment routes.

This module handles the PHQ-9 depression screening questionnaire,
processing responses, and calculating severity levels.
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import PHQ9Result, RiskFlag
from datetime import datetime

bp = Blueprint('phq9', __name__)


@bp.route('/assessment', methods=['GET', 'POST'])
@login_required
def assessment():
    """
    PHQ-9 assessment endpoint.
    
    GET: Display the PHQ-9 questionnaire
    POST: Process answers and save results to database
    """
    if request.method == 'POST':
        # Get all 9 question responses
        responses = {}
        total_score = 0
        
        for i in range(1, 10):
            q_value = request.form.get(f'q{i}')
            if q_value is None:
                flash('Please answer all questions.', 'error')
                return redirect(url_for('phq9.assessment'))
            
            try:
                score = int(q_value)
                if score < 0 or score > 3:
                    flash('Invalid response. Please submit the form again.', 'error')
                    return redirect(url_for('phq9.assessment'))
                responses[f'q{i}'] = score
                total_score += score
            except ValueError:
                flash('Invalid response format.', 'error')
                return redirect(url_for('phq9.assessment'))
        
        # Calculate severity level
        severity = PHQ9Result.calculate_severity(total_score)
        
        # Create new PHQ-9 result record
        phq9_result = PHQ9Result(
            user_id=current_user.id,
            q1=responses['q1'],
            q2=responses['q2'],
            q3=responses['q3'],
            q4=responses['q4'],
            q5=responses['q5'],
            q6=responses['q6'],
            q7=responses['q7'],
            q8=responses['q8'],
            q9=responses['q9'],
            total_score=total_score,
            severity=severity
        )
        
        # Save to database
        try:
            db.session.add(phq9_result)
            
            # Create RiskFlag for high severity
            if severity in ['Moderately Severe', 'Severe']:
                risk = RiskFlag(
                    user_id=current_user.id,
                    risk_type='phq9_high_score',
                    severity='high',
                    message_content=f"High PHQ-9 Score: {total_score} ({severity})",
                    status='new'
                )
                db.session.add(risk)
                
            db.session.commit()
            
            flash(f'Assessment completed! Your score: {total_score} ({severity})', 'success')
            return redirect(url_for('phq9.results', result_id=phq9_result.id))
        except Exception as e:
            db.session.rollback()
            flash('Failed to save results. Please try again.', 'error')
            return redirect(url_for('phq9.assessment'))
    
    return render_template('phq9/assessment.html')


@bp.route('/results/<int:result_id>')
@login_required
def results(result_id):
    """
    Display PHQ-9 assessment results.
    
    Args:
        result_id: ID of the PHQ-9 result to display
    """
    result = PHQ9Result.query.get_or_404(result_id)
    
    # Ensure user can only view their own results
    if result.user_id != current_user.id:
        flash('You do not have permission to view this result.', 'error')
        return redirect(url_for('main.index'))
    
    return render_template('phq9/results.html', result=result)


@bp.route('/history')
@login_required
def history():
    """
    Display user's PHQ-9 assessment history.
    Shows all past assessments with dates and scores.
    """
    results = PHQ9Result.query.filter_by(user_id=current_user.id)\
        .order_by(PHQ9Result.date.desc())\
        .all()
    
    return render_template('phq9/history.html', results=results)


@bp.route('/api/get_latest_score')
@login_required
def get_latest_score():
    """
    API endpoint to get user's latest PHQ-9 score.
    Useful for displaying current severity level on dashboard.
    
    Returns:
        JSON with latest score, severity, and date
    """
    latest_result = PHQ9Result.query.filter_by(user_id=current_user.id)\
        .order_by(PHQ9Result.date.desc())\
        .first()
    
    if latest_result:
        return jsonify({
            'score': latest_result.total_score,
            'severity': latest_result.severity,
            'date': latest_result.date.isoformat()
        })
    
    return jsonify({
        'score': None,
        'severity': None,
        'date': None
    })
