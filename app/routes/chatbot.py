from flask import Blueprint, request, jsonify, render_template, url_for
from flask_login import current_user, login_required
from app import db
from app.models import ChatbotLog, RiskFlag, EmotionalTrend, PHQ9Result, ChatSession, ChatMessage
from app.nlp.engine import bot_engine
import markdown
import requests
import datetime
import re

bp = Blueprint('chatbot', __name__)

RASA_URL = "http://localhost:5005/model/parse"
CONFIDENCE_THRESHOLD = 0.60
APPOINTMENT_THRESHOLD = 0.85

def get_rasa_intent(message):
    try:
        response = requests.post(RASA_URL, json={"text": message}, timeout=2)
        if response.status_code == 200:
            data = response.json()
            intent = data.get('intent', {}).get('name')
            confidence = data.get('intent', {}).get('confidence', 0)
            return intent, confidence
    except Exception as e:
        print(f"Rasa connection error: {e}")
        return None, 0
    return None, 0

@bp.route('/chat')
@login_required
def chat_page():
    sessions = ChatSession.query.filter_by(user_id=current_user.id).order_by(ChatSession.updated_at.desc()).all()
    return render_template('chatbot.html', sessions=sessions)

@bp.route('/api/chat/sessions', methods=['POST'])
@login_required
def create_session():
    session = ChatSession(user_id=current_user.id, title="New Chat")
    db.session.add(session)
    db.session.commit()
    return jsonify({'id': session.id, 'title': session.title})

@bp.route('/api/chat/sessions/<int:session_id>', methods=['DELETE'])
@login_required
def delete_session(session_id):
    session = ChatSession.query.filter_by(id=session_id, user_id=current_user.id).first_or_404()
    
    # Delete matching ChatbotLog entries for this session's messages
    session_messages = ChatMessage.query.filter_by(session_id=session.id).all()
    for msg in session_messages:
        ChatbotLog.query.filter_by(
            user_id=current_user.id,
            message=msg.message,
            sender=msg.sender
        ).delete(synchronize_session=False)
    
    # Delete the session (ChatMessage records are cascade-deleted automatically)
    db.session.delete(session)
    db.session.commit()
    return jsonify({'success': True})

@bp.route('/api/chat/sessions/<int:session_id>/messages', methods=['GET'])
@login_required
def get_session_messages(session_id):
    session = ChatSession.query.filter_by(id=session_id, user_id=current_user.id).first_or_404()
    messages = ChatMessage.query.filter_by(session_id=session.id).order_by(ChatMessage.timestamp.asc()).all()
    return jsonify([{
        'sender': msg.sender,
        'message': markdown.markdown(msg.message) if msg.sender == 'bot' else msg.message,
        'timestamp': msg.timestamp.isoformat()
    } for msg in messages])

@bp.route('/api/chat', methods=['POST'])
@login_required
def chat_endpoint():
    data = request.get_json()
    user_message = data.get('message', '')
    session_id = data.get('session_id')
    
    if not user_message:
        return jsonify({"reply": "Please say something."})

    # Get or create session
    if session_id:
        session = ChatSession.query.filter_by(id=session_id, user_id=current_user.id).first()
        if not session:
            session = ChatSession(user_id=current_user.id, title=user_message[:30] + "...")
            db.session.add(session)
            db.session.commit()
            session_id = session.id
    else:
        session = ChatSession(user_id=current_user.id, title=user_message[:30] + "...")
        db.session.add(session)
        db.session.commit()
        session_id = session.id

    if session.title == "New Chat":
        session.title = user_message[:30] + "..."
    
    session.updated_at = datetime.datetime.utcnow()

    # 1. Log User Message
    msg = ChatMessage(session_id=session.id, sender='user', message=user_message)
    db.session.add(msg)
    log = ChatbotLog(user_id=current_user.id, message=user_message, sender='user')
    db.session.add(log)
    db.session.commit()

    # 2. Intent Classification
    intent, confidence = get_rasa_intent(user_message)
    message_lower = user_message.lower()
    
    # --- A. Smart Filtering (EXPANDED LIST) ---
    safe_idioms = [
        # Time / Productivity
        r"\bkill(ing)? (some )?times?\b",   # Matches "kill time", "kill some times", "killing time"
        r"\bkilling it\b",
        r"\bkill (two birds|it)\b",
        
        # Tech / Hardware
        r"\b(phone|battery|pc|laptop|server|app|process|connection) (is )?(about to )?die(d)?\b",
        r"\bkill the (process|task|server|app)\b",
        
        # Hyperbole / Slang
        r"\bdie (laughing|hard|for|to see)\b",
        r"\b(my \w+|this \w+) (is )?killing me\b", # "My back is killing me"
        r"\bpain (in the neck|to deal with)\b",
        r"\bparents (are )?going to kill me\b"
    ]
    is_safe_context = any(re.search(p, message_lower) for p in safe_idioms)

    # --- B. Negation Handling ---
    negation_patterns = [
        r"\bno\b", r"\bi don'?t want\b", r"\btak nak\b", r"\bcancel\b",
        r"\bstop\b", r"\bnot really\b", r"\bnever mind\b", r"\bdo not want\b", r"\bdid not want\b"
    ]
    is_negated = any(re.search(pattern, message_lower) for pattern in negation_patterns)

    safety_rule_matched = False

    if is_safe_context:
        # FORCE override: If it matches a safe idiom, ignore everything else
        if intent in ["suicide_intent", "self_harm", "emergency"]:
            intent = None
            confidence = 0
    elif is_negated:
        intent = None
        confidence = 0
    else:
        # --- C. Strict Keyword Safety Checks (Regex) ---
        # "kill" must be followed by "myself" to trigger
        if re.search(r"\b(kill myself|suicide|end my life|better off dead|want to die)\b", message_lower):
            intent = "suicide_intent"
            confidence = 1.0
            safety_rule_matched = True
        elif re.search(r"\b(hurt myself|cut myself|cutting myself)\b", message_lower):
            intent = "self_harm"
            confidence = 1.0
            safety_rule_matched = True
        elif re.search(r"\bhelp\b", message_lower) and (re.search(r"\bemergency\b", message_lower) or re.search(r"\bplease\b", message_lower)):
            intent = "emergency"
            confidence = 1.0
            safety_rule_matched = True

    # --- D. Rasa Verification (Fix for "Skills" vs "Kill") ---
    high_risk_intents = ["suicide_intent", "self_harm", "emergency"]
    
    # Even if Rasa screams "Emergency", we double-check for specific distress words.
    if not safety_rule_matched and intent in high_risk_intents:
        distress_keywords = [
            "die", "kill", "hurt", "suicide", "dead", "pain", "suffer", 
            "emergency", "help", "scared", "afraid", "overdose", "blood"
        ]
        
        pattern = r"\b(" + "|".join(re.escape(w) for w in distress_keywords) + r")\b"
        has_distress_word = re.search(pattern, message_lower)
        
        if not has_distress_word:
            intent = None
            confidence = 0

    # --- E. Confidence Enforcement ---
    if not safety_rule_matched:
        if intent == "appointment_request":
            if confidence < APPOINTMENT_THRESHOLD:
                intent = None
        elif intent in high_risk_intents:
             if confidence < CONFIDENCE_THRESHOLD:
                 intent = None
        else:
            if confidence < CONFIDENCE_THRESHOLD:
                intent = None

    log.intent = intent
    db.session.commit()

    response_text = ""
    crisis_mode = False
    redirect_url = None

    # 3. Generate Response
    if intent in high_risk_intents:
         crisis_mode = True
         response_text = (
            "I'm very concerned about what you're saying. Your life matters to us. "
            "I am activating crisis support now. Please contact 999 or Talian Kasih at 15999 immediately. "
            "You are not alone."
         )
         risk = RiskFlag(
            user_id=current_user.id,
            risk_type=intent,
            severity='high',
            message_content=user_message
         )
         db.session.add(risk)
         db.session.commit()

    elif intent == "appointment_request":
        booking_url = url_for('appointments.book')
        response_text = f"It sounds like you want to speak with a professional. You can <a href='{booking_url}' style='color: #3498db; text-decoration: underline;'>book an appointment here</a>."
    
    elif intent == "phq9_retake":
        assessment_url = url_for('phq9.assessment')
        response_text = f"It's good to track your mental health. You can <a href='{assessment_url}' style='color: #3498db; text-decoration: underline;'>retake the PHQ-9 assessment here</a>."

    else:
        try:
            recent_messages = ChatMessage.query.filter_by(session_id=session.id)\
                                         .order_by(ChatMessage.timestamp.desc())\
                                         .limit(10).all()
            
            history_messages = [m for m in recent_messages if m.id != msg.id]
            history_messages.reverse()
            
            history = []
            for m in history_messages:
                role = "assistant" if m.sender == "bot" else "user"
                history.append({"role": role, "content": m.message})

            response_text = bot_engine.generate_response(user_message, history=history)

        except Exception as e:
            print(f"Engine error: {e}")
            response_text = "I'm having a bit of trouble thinking right now. Can you tell me more?"

    # 5. Emotional Tracking
    emotion = None
    if "stress" in message_lower or "overwhelmed" in message_lower or "pressure" in message_lower:
        emotion = "stress"
    elif "sad" in message_lower or "cry" in message_lower or "depressed" in message_lower:
        emotion = "sadness"
    elif "anxious" in message_lower or "worry" in message_lower or "panic" in message_lower:
        emotion = "anxiety"
    elif "burnout" in message_lower or "tired" in message_lower:
        emotion = "burnout"
        
    if emotion:
        trend = EmotionalTrend(user_id=current_user.id, emotion=emotion, intensity=5)
        db.session.add(trend)
        db.session.commit()

   # 6. Suggest Appointment (Once per session)
    if not crisis_mode and intent != "appointment_request":
        recent_phq9 = PHQ9Result.query.filter_by(user_id=current_user.id).order_by(PHQ9Result.date.desc()).first()
        
        if recent_phq9 and recent_phq9.severity == 'Severe':
            
            already_shown = ChatMessage.query.filter(
                ChatMessage.session_id == session.id,
                ChatMessage.sender == 'bot',
                ChatMessage.message.contains("Based on your recent assessment")
            ).first()

            if not already_shown:
                 booking_url = url_for('appointments.book')
                 # Append the recommendation
                 response_text += f"\n\n*Note: Based on your recent assessment (Severe), I strongly recommend [booking a session]({booking_url}) with a counselor.*"

    # 7. Log Bot Response
    bot_msg = ChatMessage(session_id=session.id, sender='bot', message=response_text)
    db.session.add(bot_msg)
    bot_log = ChatbotLog(user_id=current_user.id, message=response_text, sender='bot', intent=intent)
    db.session.add(bot_log)
    db.session.commit()

    # Convert to HTML for display
    html_response = markdown.markdown(response_text)
    
    return jsonify({
        "reply": html_response,
        "crisis_mode": crisis_mode,
        "redirect": redirect_url,
        "session_id": session.id,
        "session_title": session.title
    })