from flask_mail import Message
from app import mail
from flask import current_app
from threading import Thread

def send_async_email(app, msg):
    """
    Sends email asynchronously.
    """
    with app.app_context():
        try:
            print(f"Attempting to send email to {msg.recipients}...")
            mail.send(msg)
            print("Email sent successfully!")
        except Exception as e:
            print(f"Failed to send email: {e}")

def send_email(subject, sender, recipients, text_body, html_body):
    """
    Helper function to send email.
    
    Args:
        subject: Email subject
        sender: Sender email address
        recipients: List of recipient email addresses
        text_body: Plain text body
        html_body: HTML body
    """
    msg = Message(subject, sender=sender, recipients=recipients)
    msg.body = text_body
    msg.html = html_body
    
    # Send asynchronously using a thread
    # We need to pass the real app object to the thread
    # current_app is a proxy, so we need _get_current_object()
    Thread(target=send_async_email, args=(current_app._get_current_object(), msg)).start()
