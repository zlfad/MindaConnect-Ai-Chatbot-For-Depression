from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, send_file
import io
from fpdf import FPDF
from flask_login import login_required, current_user
from app import db
from app.models import User, RiskFlag, Appointment, CounselingNote, Referral, ChatbotLog, PHQ9Result, Tip
from datetime import datetime

bp = Blueprint('professional', __name__)

def professional_required(f):
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_professional():
            flash('Access denied. Professional privileges required.', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@bp.route('/view_assessment/<int:result_id>')
@login_required
@professional_required
def view_assessment(result_id):
    result = PHQ9Result.query.get_or_404(result_id)
    # Pass scores as list for easier template iteration
    scores = [
        result.q1, result.q2, result.q3, 
        result.q4, result.q5, result.q6, 
        result.q7, result.q8, result.q9
    ]
    return render_template('professional/assessment_details.html', result=result, scores=scores)

@bp.route('/open_bookings')
@login_required
def open_bookings():
    if not current_user.is_professional():
        flash('Access denied. Professional access required.', 'error')
        return redirect(url_for('main.index'))
        
    open_appointments = Appointment.query.filter_by(professional_id=None, status='pending')\
        .order_by(Appointment.appointment_date.asc())\
        .all()
        
    return render_template('professional/open_bookings.html', open_appointments=open_appointments)


@bp.route('/dashboard')
@login_required
@professional_required
def dashboard():
    # 1. High Risk Alerts (New, Reviewed, or None/Legacy)
    from sqlalchemy import or_
    alerts = RiskFlag.query.filter(
        or_(
            RiskFlag.status.in_(['new', 'reviewed']),
            RiskFlag.status == None
        )
    ).order_by(RiskFlag.severity == 'high', RiskFlag.timestamp.desc()).all()
    
    # 2. Upcoming Appointments (Approved)
    appointments = Appointment.query.filter_by(
        professional_id=current_user.id,
        status='approved'
    ).filter(Appointment.appointment_date >= datetime.utcnow())\
    .order_by(Appointment.appointment_date.asc()).limit(5).all()



    # 3.5 Open Bookings (No professional assigned)
    open_appointments = Appointment.query.filter_by(
        professional_id=None,
        status='pending'
    ).order_by(Appointment.created_at.desc()).all()
    
    # 4. Recent Referrals
    referrals = Referral.query.filter_by(professional_id=current_user.id)\
        .order_by(Referral.created_at.desc()).all()
        
    # Analytics
    # 1. Risk Distribution
    risk_counts = db.session.query(RiskFlag.risk_type, db.func.count(RiskFlag.id))\
        .group_by(RiskFlag.risk_type).all()
    
    risk_labels = [r[0].replace('_', ' ').title() for r in risk_counts]
    risk_data = [r[1] for r in risk_counts]
    
    # 2. Appointment Stats
    appt_counts = db.session.query(Appointment.status, db.func.count(Appointment.id))\
        .filter(Appointment.professional_id == current_user.id)\
        .group_by(Appointment.status).all()
        
    appt_labels = [a[0].title() for a in appt_counts]
    appt_data = [a[1] for a in appt_counts]
        
    return render_template('professional/dashboard.html', 
                           alerts=alerts,
                           appointments=appointments,

                           open_appointments=open_appointments,
                           referrals=referrals,
                           risk_labels=risk_labels,
                           risk_data=risk_data,
                           appt_labels=appt_labels,
                           appt_data=appt_data)

@bp.route('/student/<int:user_id>')
@professional_required
def student_profile(user_id):
    student = User.query.get_or_404(user_id)
    
    # Privacy Logic: Check max risk severity
    # If student has ANY risk flag that is Moderate, High, or Severe, show logs.
    # Otherwise, hide logs.
    high_risk_flags = RiskFlag.query.filter_by(user_id=user_id).filter(
        RiskFlag.severity.in_(['medium', 'high', 'severe']) # 'medium' usually maps to Moderate
    ).count()
    
    show_logs = high_risk_flags > 0
    
    # Fetch Data
    phq9_history = PHQ9Result.query.filter_by(user_id=user_id).order_by(PHQ9Result.date.desc()).all()
    risk_history = RiskFlag.query.filter_by(user_id=user_id).order_by(RiskFlag.timestamp.desc()).all()
    notes = CounselingNote.query.filter_by(student_id=user_id).order_by(CounselingNote.created_at.desc()).all()
    notes = CounselingNote.query.filter_by(student_id=user_id).order_by(CounselingNote.created_at.desc()).all()
    referrals = Referral.query.filter_by(student_id=user_id).order_by(Referral.created_at.desc()).all()
    
    # Check for active appointment (approved or pending assigned to this professional)
    active_appointment = Appointment.query.filter_by(
        student_id=user_id,
        professional_id=current_user.id
    ).filter(Appointment.status.in_(['approved', 'pending'])).first()
    
    chat_logs = []
    if show_logs:
        high_risk_intents = ['suicide_intent', 'self_harm', 'emergency']
        chat_logs = ChatbotLog.query.filter_by(user_id=user_id).filter(
            ChatbotLog.intent.in_(high_risk_intents)
        ).order_by(ChatbotLog.timestamp.desc()).limit(50).all()
        
    from datetime import datetime
    return render_template('professional/student_profile.html',
                           student=student,
                           phq9_history=phq9_history,
                           risk_history=risk_history,
                           notes=notes,
                           referrals=referrals,
                           chat_logs=chat_logs,
                           show_logs=show_logs,
                           active_appointment=active_appointment,
                           datetime=datetime)

@bp.route('/risk/<int:flag_id>/update', methods=['POST'])
@login_required
@professional_required
def update_risk_status(flag_id):
    flag = RiskFlag.query.get_or_404(flag_id)
    new_status = request.form.get('status')
    if new_status:
        flag.status = new_status
        
        # Batch Resolve Logic: If resolving one, resolve ALL for this student
        if new_status == 'resolved':
            flag.resolved = True
            
            # Find all other unresolved flags for this student
            other_flags = RiskFlag.query.filter_by(user_id=flag.user_id).filter(RiskFlag.id != flag.id).filter(RiskFlag.status != 'resolved').all()
            
            resolved_count = 1
            for f in other_flags:
                f.status = 'resolved'
                f.resolved = True
                resolved_count += 1
            
            flash(f'Risk resolved. {resolved_count} active alerts cleared for this student.', 'success')
        else:
            flash('Risk status updated.', 'success')

    db.session.commit()
    return redirect(url_for('professional.dashboard'))

@bp.route('/student/<int:user_id>/resolve_all_risks', methods=['POST'])
@login_required
@professional_required
def resolve_all_risks(user_id):
    # Find all active (unresolved) risks for this student
    active_flags = RiskFlag.query.filter_by(user_id=user_id).filter(RiskFlag.status != 'resolved').all()
    
    count = 0
    for flag in active_flags:
        flag.status = 'resolved'
        flag.resolved = True
        count += 1
        
    db.session.commit()
    
    if count > 0:
        flash(f'Successfully resolved {count} risk alerts for this student.', 'success')
    else:
        flash('No active risk alerts found to resolve.', 'info')
        
    return redirect(url_for('professional.student_profile', user_id=user_id))

@bp.route('/note/add', methods=['POST'])
@login_required
@professional_required
def add_note():
    student_id = request.form.get('student_id')
    content = request.form.get('content')
    is_confidential = request.form.get('is_confidential') == 'on'
    
    if student_id and content:
        note = CounselingNote(
            student_id=student_id,
            professional_id=current_user.id,
            content=content,
            is_confidential=is_confidential
        )
        db.session.add(note)
        db.session.commit()
        flash('Note added.', 'success')
        
    return redirect(url_for('professional.student_profile', user_id=student_id))


@bp.route('/referral/create', methods=['POST'])
@login_required
@professional_required
def create_referral():
    student_id = request.form.get('student_id')
    referral_type = request.form.get('referral_type')
    reason = request.form.get('reason')
    
    if student_id and referral_type and reason:
        referral = Referral(
            student_id=student_id,
            professional_id=current_user.id,
            referral_type=referral_type,
            reason=reason
        )
        db.session.add(referral)
        db.session.commit()
        flash('Referral generated.', 'success')
        
    return redirect(url_for('professional.student_profile', user_id=student_id))



@bp.route('/referral/<int:referral_id>/download')
@login_required
@professional_required
def download_referral(referral_id):
    referral = Referral.query.get_or_404(referral_id)
    student = User.query.get(referral.student_id)
    professional = User.query.get(referral.professional_id)

    # Generate PDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    # Header
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(200, 10, txt="MindaConnect", ln=True, align='C')
    pdf.set_font("Arial", 'I', 10)
    pdf.cell(200, 10, txt="Student Mental Health Support System", ln=True, align='C')
    pdf.line(10, 30, 200, 30)
    pdf.ln(20)

    # Meta Info
    pdf.set_font("Arial", size=12)
    pdf.cell(40, 10, txt="Date:", border=0)
    pdf.cell(0, 10, txt=referral.created_at.strftime('%d %B %Y'), ln=True)
    
    pdf.cell(40, 10, txt="To:", border=0)
    pdf.cell(0, 10, txt=referral.referral_type, ln=True)
    
    pdf.cell(40, 10, txt="From:", border=0)
    pdf.cell(0, 10, txt=f"{professional.name} (Counselor)", ln=True)
    
    pdf.cell(40, 10, txt="Re:", border=0)
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt=f"Referral for {student.name} (Student ID: {student.id})", ln=True)
    
    pdf.ln(10)

    # Content
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 10, txt="To Whom It May Concern,")
    pdf.ln(5)
    pdf.multi_cell(0, 10, txt="This letter serves as a formal referral for the above-mentioned student who is currently under our care at the university.")
    pdf.ln(5)
    
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt="Reason for Referral:", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 10, txt=referral.reason)
    pdf.ln(10)
    
    pdf.multi_cell(0, 10, txt=f"We believe that {student.name} would benefit from your specialized services and assessment. Please feel free to contact us if you require any further information regarding this case.")
    pdf.ln(10)
    pdf.multi_cell(0, 10, txt="Thank you for your assistance.")
    
    pdf.ln(20)
    
    # Signature
    pdf.cell(0, 10, txt="Sincerely,", ln=True)
    pdf.ln(15)
    pdf.cell(0, 10, txt="__________________________", ln=True)
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, txt=professional.name, ln=True)
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, txt="Professional Counselor", ln=True)
    pdf.cell(0, 10, txt="MindaConnect System", ln=True)

    # Output
    pdf_output = io.BytesIO(pdf.output())
    
    return send_file(
        pdf_output,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'Referral_{student.name}_{referral.created_at.strftime("%Y%m%d")}.pdf'
    )

@bp.route('/tips')
@login_required
@professional_required
def tips():
    """
    Display all mental health tips for management.
    """
    all_tips = Tip.query.order_by(Tip.created_at.desc()).all()
    return render_template('professional/tips.html', tips=all_tips)


@bp.route('/tips/add', methods=['GET', 'POST'])
@login_required
@professional_required
def add_tip():
    """
    Add a new mental health tip.
    
    GET: Display tip creation form
    POST: Process form and save new tip
    """
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        severity_level = request.form.get('severity_level')
        active = request.form.get('active') == 'on'
        
        # Validate input
        if not title or not content or not severity_level:
            flash('All fields are required.', 'error')
            return render_template('professional/add_tip.html')
        
        # Validate severity level
        valid_severities = ['None/Minimal', 'Mild', 'Moderate', 'Moderately Severe', 'Severe']
        if severity_level not in valid_severities:
            flash('Invalid severity level.', 'error')
            return render_template('professional/add_tip.html')
        
        # Create tip
        tip = Tip(
            title=title,
            content=content,
            severity_level=severity_level,
            active=active
        )
        
        try:
            db.session.add(tip)
            db.session.commit()
            flash('Tip added successfully.', 'success')
            return redirect(url_for('professional.tips'))
        except Exception as e:
            db.session.rollback()
            flash('Failed to add tip.', 'error')
            return render_template('professional/add_tip.html')
    
    return render_template('professional/add_tip.html')


@bp.route('/tips/<int:tip_id>/edit', methods=['GET', 'POST'])
@login_required
@professional_required
def edit_tip(tip_id):
    """
    Edit an existing mental health tip.
    
    Args:
        tip_id: ID of the tip to edit
    """
    tip = Tip.query.get_or_404(tip_id)
    
    if request.method == 'POST':
        tip.title = request.form.get('title')
        tip.content = request.form.get('content')
        tip.severity_level = request.form.get('severity_level')
        tip.active = request.form.get('active') == 'on'
        
        try:
            db.session.commit()
            flash('Tip updated successfully.', 'success')
            return redirect(url_for('professional.tips'))
        except Exception as e:
            db.session.rollback()
            flash('Failed to update tip.', 'error')
    
    return render_template('professional/edit_tip.html', tip=tip)


@bp.route('/tips/<int:tip_id>/delete', methods=['POST'])
@login_required
@professional_required
def delete_tip(tip_id):
    """
    Delete a mental health tip.
    
    Args:
        tip_id: ID of the tip to delete
    """
    tip = Tip.query.get_or_404(tip_id)
    
    try:
        db.session.delete(tip)
        db.session.commit()
        flash('Tip deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Failed to delete tip.', 'error')
    
    return redirect(url_for('professional.tips'))
