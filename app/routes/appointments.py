"""
Appointment booking routes.

This module handles appointment scheduling, viewing, and management
for both students and mental health professionals.
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app import db
from app.models import Appointment, User
from datetime import datetime
from app.utils import send_email
from flask import current_app

bp = Blueprint('appointments', __name__)


@bp.route('/book', methods=['GET', 'POST'])
@login_required
def book():
    """
    Appointment booking endpoint for students.
    
    GET: Display appointment booking form with list of professionals
    POST: Process appointment request and save to database
    """
    if request.method == 'POST':
        # Get form data
        appointment_date = request.form.get('appointment_date')
        appointment_time = request.form.get('appointment_time')
        appointment_type = request.form.get('appointment_type')
        contact_details = request.form.get('contact_details') # New field
        notes = request.form.get('notes')
        
        # Validate input
        if not appointment_date or not appointment_time or not contact_details:
            flash('Date, time, and contact details are required.', 'error')
            return redirect(url_for('appointments.book'))
        
        # Combine date and time
        try:
            datetime_str = f"{appointment_date} {appointment_time}"
            appointment_datetime = datetime.strptime(datetime_str, '%Y-%m-%d %H:%M')
        except ValueError:
            flash('Invalid date or time format.', 'error')
            return redirect(url_for('appointments.book'))
        
        # Create appointment - NO professional assigned yet
        appointment = Appointment(
            student_id=current_user.id,
            professional_id=None, # Explicitly None
            appointment_date=appointment_datetime,
            status='pending',
            appointment_type=appointment_type,
            contact_details=contact_details,
            notes=notes
        )
        
        # Save to database
        try:
            db.session.add(appointment)
            db.session.commit()
            
            # Generate Conversation Summary (existing logic)
            try:
                from app.models import ChatbotLog, ConversationSummary, PHQ9Result, RiskFlag
                
                # Get recent chat logs
                logs = ChatbotLog.query.filter_by(user_id=current_user.id)\
                    .order_by(ChatbotLog.timestamp.desc())\
                    .limit(20).all()
                logs.reverse()
                
                chat_history = "\n".join([f"{log.sender}: {log.message}" for log in logs])
                
                # Get latest PHQ-9
                phq9 = PHQ9Result.query.filter_by(user_id=current_user.id)\
                    .order_by(PHQ9Result.date.desc()).first()
                phq9_info = f"Score: {phq9.total_score} ({phq9.severity})" if phq9 else "No recent test"
                
                # Get Risk Flags
                risks = RiskFlag.query.filter_by(user_id=current_user.id, resolved=False).all()
                risk_info = ", ".join([r.risk_type for r in risks]) if risks else "None"
                
                summary_text = (
                    f"Appointment booked on {datetime.utcnow().strftime('%Y-%m-%d')}.\n"
                    f"PHQ-9: {phq9_info}\n"
                    f"Active Risks: {risk_info}\n"
                    f"Recent Chat History:\n{chat_history}"
                )
                
                summary = ConversationSummary(
                    user_id=current_user.id,
                    summary_text=summary_text,
                    risk_level='High' if risks else 'Normal'
                )
                db.session.add(summary)
                db.session.commit()
            except Exception as e:
                print(f"Error generating summary: {e}")

            try:
                # Prepare email content for ALL professionals
                # (DISABLED per user request - checking dashboard instead)
                # professionals = User.query.filter_by(role='professional').all()
                pass
                
            except Exception as e:
                print(f"ERROR in email notification block: {e}")
                # Don't rollback transaction just because email failed
                
            flash('Appointment request broadcasted to all counselors! You will be notified when one accepts.', 'success')
            return redirect(url_for('appointments.my_appointments'))
        except Exception as e:
            db.session.rollback()
            flash('Failed to book appointment. Please try again.', 'error')
            print(f"Booking Error: {e}")
            return redirect(url_for('appointments.book'))
    
    # GET request: No professionals needed
    return render_template('appointments/book.html', datetime=datetime)


@bp.route('/<int:appointment_id>/accept', methods=['GET', 'POST'])
@login_required
def accept_appointment(appointment_id):
    """
    Professional accepts an open appointment.
    GET: Show confirmation form to add details (meet link, etc.)
    POST: Process acceptance
    """
    if not current_user.is_professional():
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
        
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.professional_id is not None:
        flash('This appointment has already been taken by another counselor.', 'error')
        return redirect(url_for('professional.dashboard'))
    
    if request.method == 'POST':
        # Double check availability in case of race condition
        if appointment.professional_id is not None:
            flash('This appointment has already been taken.', 'error')
            return redirect(url_for('professional.dashboard'))

        appointment.professional_id = current_user.id
        appointment.status = 'approved'
        
        # Update details if provided
        meet_link = request.form.get('meet_link')
        counselor_notes = request.form.get('counselor_notes')
        
        if meet_link:
            appointment.meet_link = meet_link
            
        # If counselor adds notes, append to existing or replace? 
        # Usually internal notes or message to student. 
        # Let's append to session_summary or notes?
        # The model has 'notes' (usually from student) and 'session_summary'.
        # Let's just keep 'notes' as student's request notes for now, 
        # but maybe we need a field for 'counselor_message'? 
        # For now, let's not overwrite student notes but maybe send in email only?
        # User said "fill appointment detail".
        # If I look at the SQL error earlier, there is `appointments_notes`.
        # Let's assume `notes` is shared or add to it.
        if counselor_notes:
            if appointment.notes:
                appointment.notes += f"\n\n[Counselor]: {counselor_notes}"
            else:
                appointment.notes = f"[Counselor]: {counselor_notes}"
        
        db.session.commit()
        
        # Notify Student
        try:
            subject = f"[MindaConnect] Appointment Accepted"
            sender = current_app.config.get('MAIL_USERNAME') or 'noreply@mindaconnect.com'
            recipients = [appointment.student.email]
            
            email_notes = counselor_notes if counselor_notes else "No additional message."
            if appointment.appointment_type == 'online':
                link_label = "Meeting Link"
            else:
                link_label = "Location"
            
            link_info = f"{link_label}: {meet_link}" if meet_link else ""
            
            text_body = f"""
            Hello {appointment.student.name},
            
            Your appointment request for {appointment.appointment_date.strftime('%Y-%m-%d %H:%M')} has been accepted by {current_user.name}.
            
            Counselor Contact: {current_user.email} {current_user.contact_no or ''}
            {link_info}
            Message: {email_notes}
            
            Please log in to view details.
            """
            
            html_body = f"""
            <p>Hello {appointment.student.name},</p>
            <p>Your appointment request for <strong>{appointment.appointment_date.strftime('%Y-%m-%d %H:%M')}</strong> has been accepted by <strong>{current_user.name}</strong>.</p>
            <p><strong>Counselor Contact:</strong><br>
            Email: {current_user.email}<br>
            Phone: {current_user.contact_no or 'N/A'}</p>
            <p>{link_info}</p>
            <p><strong>Message:</strong> {email_notes}</p>
            <p>Please <a href="{url_for('auth.login', _external=True)}">log in to your dashboard</a> to view details.</p>
            """
            
            send_email(subject, sender, recipients, text_body, html_body)
        except Exception as e:
            print(f"Error notifying student: {e}")
            
        flash('Appointment accepted successfully!', 'success')
        return redirect(url_for('professional.dashboard'))
    
    # GET: Show form
    return render_template('appointments/accept.html', appointment=appointment)


@bp.route('/create_for_student/<int:student_id>', methods=['GET', 'POST'])
@login_required
def create_for_student(student_id):
    """
    Counselor initiates booking for a student.
    """
    if not current_user.is_professional():
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
        
    student = User.query.get_or_404(student_id)
    
    if request.method == 'POST':
        date = request.form.get('appointment_date')
        time = request.form.get('appointment_time')
        type = request.form.get('appointment_type')
        notes = request.form.get('notes')
        
        if date and time:
            try:
                datetime_str = f"{date} {time}"
                appt_datetime = datetime.strptime(datetime_str, '%Y-%m-%d %H:%M')
                
                appt = Appointment(
                    student_id=student.id,
                    professional_id=current_user.id,
                    appointment_date=appt_datetime,
                    status='approved', # Auto-approve since counselor created it
                    appointment_type=type,
                    notes=notes
                )
                
                db.session.add(appt)
                db.session.commit()
                
                # Notify Student
                try:
                    subject = f"[MindaConnect] Appointment Scheduled by Counselor"
                    sender = current_app.config.get('MAIL_USERNAME') or 'noreply@mindaconnect.com'
                    recipients = [student.email]
                    
                    text_body = f"""
                    Hello {student.name},
                    
                    Counselor {current_user.name} has scheduled an appointment with you.
                    
                    Date/Time: {appt_datetime.strftime('%Y-%m-%d %H:%M')}
                    Type: {type}
                    
                    Please log in to your dashboard to view details.
                    """
                    
                    html_body = f"""
                    <p>Hello {student.name},</p>
                    <p>Counselor <strong>{current_user.name}</strong> has scheduled an appointment with you.</p>
                    <p><strong>Details:</strong><br>
                    Date/Time: {appt_datetime.strftime('%Y-%m-%d %H:%M')}<br>
                    Type: {type}</p>
                    <p>Please <a href="{url_for('auth.login', _external=True)}">log in to your dashboard</a> to view details.</p>
                    """
                    
                    send_email(subject, sender, recipients, text_body, html_body)
                except Exception as e:
                    print(f"Error notifying student: {e}")
                    
                flash(f'Appointment scheduled with {student.name}.', 'success')
                return redirect(url_for('professional.student_profile', user_id=student.id))
                
            except ValueError:
                flash('Invalid date format.', 'error')
                
    # If GET, normally we'd show a form, but let's use a modal in the profile page so we don't need a separate page.
    # But if we did need a separate page, we'd render it here.
    # For now redirect back to profile if GET (assuming modal usage)
    return redirect(url_for('professional.student_profile', user_id=student.id))


@bp.route('/my_appointments')
@login_required
def my_appointments():
    """
    Display user's appointments.
    Shows different views for students vs professionals.
    """
    if current_user.is_professional():
        # For professionals: show appointments where they are the professional
        appointments = Appointment.query.filter_by(professional_id=current_user.id)\
            .order_by(Appointment.appointment_date.desc())\
            .all()
    else:
        # For students: show appointments where they are the student
        appointments = Appointment.query.filter_by(student_id=current_user.id)\
            .order_by(Appointment.appointment_date.desc())\
            .all()
    
    return render_template('appointments/my_appointments.html', appointments=appointments)


@bp.route('/professional')
@login_required
def professional_view():
    """
    Professional view of appointments.
    Only accessible by users with professional role.
    """
    if not current_user.is_professional():
        flash('Access denied. Professional access required.', 'error')
        return redirect(url_for('main.index'))
    
    appointments = Appointment.query.filter_by(professional_id=current_user.id)\
        .order_by(Appointment.appointment_date.desc())\
        .all()
    
    return render_template('appointments/professional_view.html', appointments=appointments)


@bp.route('/<int:appointment_id>/details')
@login_required
def details(appointment_id):
    """
    View appointment details.
    """
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Verify permission
    if appointment.student_id != current_user.id and appointment.professional_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
        
    # Get risk flags for professional view
    risk_flags = []
    if current_user.is_professional():
        from app.models import RiskFlag
        risk_flags = RiskFlag.query.filter_by(user_id=appointment.student_id, resolved=False).all()
        
    return render_template('appointments/details.html', appointment=appointment, risk_flags=risk_flags)


@bp.route('/<int:appointment_id>/edit', methods=['POST'])
@login_required
def edit(appointment_id):
    """
    Student edits appointment details.
    """
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.student_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
        
    if appointment.status != 'pending':
        flash('Cannot edit confirmed appointments.', 'error')
        return redirect(url_for('appointments.details', appointment_id=appointment.id))
        
    new_date = request.form.get('new_date')
    new_time = request.form.get('new_time')
    
    if new_date and new_time:
        try:
            date_obj = datetime.strptime(new_date, '%Y-%m-%d').date()
            time_obj = datetime.strptime(new_time, '%H:%M').time()
            combined_datetime = datetime.combine(date_obj, time_obj)
            appointment.appointment_date = combined_datetime
        except ValueError:
            flash('Invalid date or time format.', 'error')
            return redirect(url_for('appointments.details', appointment_id=appointment.id))

    appointment.appointment_type = request.form.get('appointment_type')
    # appointment.preferred_contact_method = request.form.get('preferred_contact_method') # field removed from form
    appointment.notes = request.form.get('notes')
    
    db.session.commit()
    flash('Appointment request updated.', 'success')
    return redirect(url_for('appointments.details', appointment_id=appointment.id))


@bp.route('/<int:appointment_id>/update_status/<string:status>')
@login_required
def update_status(appointment_id, status):
    """
    Professional updates appointment status (approve, complete, etc).
    """
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if not current_user.is_professional() or appointment.professional_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
        
    if status not in ['approved', 'completed']:
        flash('Invalid status.', 'error')
        return redirect(url_for('appointments.details', appointment_id=appointment.id))
        
    appointment.status = status
    db.session.commit()
    flash(f'Appointment marked as {status}.', 'success')
    return redirect(url_for('appointments.details', appointment_id=appointment.id))


@bp.route('/<int:appointment_id>/update_details', methods=['POST'])
@login_required
def update_details(appointment_id):
    """
    Professional updates appointment details (reschedule, link, summary).
    """
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if not current_user.is_professional() or appointment.professional_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
        
    # Handle rescheduling
    new_date = request.form.get('appointment_date')
    new_time = request.form.get('appointment_time')
    if new_date and new_time:
        try:
            datetime_str = f"{new_date} {new_time}"
            appointment.appointment_date = datetime.strptime(datetime_str, '%Y-%m-%d %H:%M')
            flash('Appointment rescheduled.', 'success')
        except ValueError:
            flash('Invalid date format.', 'error')
            
    # Handle meet link
    meet_link = request.form.get('meet_link')
    if meet_link is not None:
        appointment.meet_link = meet_link
        
    # Handle session summary
    summary = request.form.get('session_summary')
    if summary is not None:
        appointment.session_summary = summary
        
    db.session.commit()
    return redirect(url_for('appointments.details', appointment_id=appointment.id))


@bp.route('/<int:appointment_id>/cancel')
@login_required
def cancel(appointment_id):
    """
    Student endpoint to cancel an appointment.
    """
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Verify permission (student can only cancel their own appointments)
    if appointment.student_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
    
    # Update status
    appointment.status = 'cancelled'
    db.session.commit()
    
    flash('Appointment cancelled.', 'info')
    return redirect(url_for('appointments.details', appointment_id=appointment.id))

