<p align="center">
  <img src="app/static/full_logo.png" alt="MindaConnect Logo" width="320">
</p>

<h1 align="center">MindaConnect</h1>

<p align="center">
  <strong>AI-Powered Mental Health Support System for University Students</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-3.0-green?logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/MySQL-8.0-orange?logo=mysql&logoColor=white" alt="MySQL">
  <img src="https://img.shields.io/badge/LLaMA--3-1B--Instruct-purple?logo=meta&logoColor=white" alt="LLaMA">
  <img src="https://img.shields.io/badge/Rasa-NLU-blueviolet?logo=rasa&logoColor=white" alt="Rasa">
</p>

---

## 📋 Overview

**MindaConnect** is a web-based mental health support platform designed for university students. It integrates a **fine-tuned LLaMA-3 AI chatbot**, **PHQ-9 depression screening**, **risk detection**, and **appointment booking** into a unified system that connects students with professional counselors.

Built as a CSP650 capstone project, MindaConnect addresses the gap in accessible, stigma-free mental health support for Malaysian university students.

---

## ✨ Features

### 🤖 AI Chatbot
- Fine-tuned **LLaMA-3.2-1B-Instruct** model with custom LoRA adapter for empathetic counseling responses
- **Malay ↔ English translation** using Mesolitica T5 model (students can chat in Bahasa Malaysia)
- **Rasa NLU** integration for intent classification (suicide risk, self-harm, anxiety, etc.)
- Real-time **risk flagging** — automatically alerts counselors when high-risk language is detected
- Multi-session chat history with conversation memory

### 📊 PHQ-9 Depression Screening
- Standardized 9-question depression assessment
- Automatic severity scoring (None/Minimal → Severe)
- Historical results tracking with visual trends
- Counselor access to student assessment history

### 📅 Appointment Booking
- Students can book online or in-person sessions with counselors
- Counselors can accept/decline requests with optional meeting links
- Session notes and summaries
- Email notifications via Flask-Mail

### 👨‍⚕️ Counselor Dashboard
- View assigned students and their mental health profiles
- Access chat logs, risk flags, PHQ-9 history, and emotional trends
- Write counseling notes and generate referral letters (PDF)
- Batch resolve risk alerts

### 🛡️ Admin Panel
- User management (create/edit/delete students, counselors)
- System-wide statistics and KPI dashboard
- User growth and risk trend charts (Chart.js)
- Appointment oversight

### 💡 Personalized Tips
- Counselors can create mental health tips targeted by severity level
- Tips shown on student dashboard based on their PHQ-9 results

---

## 🏗️ Tech Stack

| Layer        | Technology                                                        |
| ------------ | ----------------------------------------------------------------- |
| **Backend**  | Python 3.10+, Flask 3.0, SQLAlchemy                              |
| **Database** | MySQL 8.0 (via PyMySQL)                                          |
| **AI/NLP**   | LLaMA-3.2-1B-Instruct (LoRA), Mesolitica T5, Rasa NLU           |
| **Frontend** | Jinja2 Templates, Vanilla CSS, JavaScript, Chart.js, Font Awesome |
| **Auth**     | Flask-Login (session-based)                                       |
| **Email**    | Flask-Mail (SMTP)                                                 |
| **PDF**      | fpdf2                                                             |
| **Migration**| Flask-Migrate (Alembic)                                           |

---

## 📁 Project Structure

```
MINDACONNECT/
├── app/
│   ├── __init__.py          # App factory & extensions
│   ├── models.py            # SQLAlchemy models (User, Appointment, PHQ9Result, etc.)
│   ├── utils.py             # Utility functions
│   ├── nlp/
│   │   ├── engine.py        # LLaMA-3 + Translation engine
│   │   └── models/          # Fine-tuned LoRA adapter weights
│   ├── routes/
│   │   ├── auth.py          # Login, register, logout
│   │   ├── main.py          # Landing page, dashboard
│   │   ├── chatbot.py       # AI chatbot API & UI
│   │   ├── phq9.py          # PHQ-9 assessment
│   │   ├── appointments.py  # Booking & management
│   │   ├── professional.py  # Counselor dashboard & tools
│   │   ├── admin.py         # Admin panel
│   │   └── tips.py          # Mental health tips CRUD
│   ├── templates/           # Jinja2 HTML templates
│   │   ├── base.html        # Base layout
│   │   ├── index.html       # Landing page
│   │   ├── dashboard.html   # Student dashboard
│   │   ├── chatbot.html     # Chat interface
│   │   ├── about.html       # About page
│   │   ├── admin/           # Admin templates
│   │   ├── appointments/    # Appointment templates
│   │   ├── auth/            # Login & register
│   │   ├── phq9/            # Assessment templates
│   │   ├── professional/    # Counselor templates
│   │   └── tips/            # Tips templates
│   └── static/              # Images, JS, CSS assets
├── rasa/                    # Rasa NLU project (intent classification)
├── migrations/              # Flask-Migrate (Alembic) migrations
├── config.py                # App configuration
├── run.py                   # Entry point
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (not committed)
└── .gitignore
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **MySQL 8.0+** (with a database named `mindaconnect`)
- **CUDA-compatible GPU** (recommended for AI chatbot; CPU fallback supported)
- **Git**

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/mindaconnect.git
cd mindaconnect
```

### 2. Create Virtual Environment

```bash
python -m venv ai_env

# Windows
ai_env\Scripts\activate

# macOS/Linux
source ai_env/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

For the AI chatbot, also install:
```bash
pip install torch transformers peft
```

### 4. Configure Environment

Create a `.env` file in the project root:

```env
SECRET_KEY=your-secret-key-here
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

### 5. Configure Database

Update `config.py` with your MySQL credentials:

```python
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/mindaconnect'
```

Create the database in MySQL:

```sql
CREATE DATABASE mindaconnect;
```

### 6. Download AI Models

The AI chatbot requires locally stored models:

1. **LLaMA-3.2-1B-Instruct** — download from Hugging Face (`unsloth/Llama-3.2-1B-Instruct`)
2. **Mesolitica Translation T5** — download from Hugging Face (`mesolitica/translation-t5-small-standard-bahasa-cased`)
3. **Custom LoRA Adapter** — place in `app/nlp/models/student-counselor-adapter/`

> **Note:** Model files are excluded from the repository via `.gitignore` due to their large size. See `RUN_CHATBOT.md` for detailed setup instructions.

### 7. Set Up Rasa NLU (Optional)

```bash
cd rasa
rasa train
rasa run --enable-api --port 5005
```

### 8. Run the Application

```bash
python run.py
```

The application will be available at **http://localhost:5000**

---

## 👥 User Roles

| Role           | Access                                                                                      |
| -------------- | ------------------------------------------------------------------------------------------- |
| **Student**    | Chatbot, PHQ-9 assessment, book appointments, view tips, personal dashboard                 |
| **Counselor**  | Student profiles, chat logs, risk alerts, session notes, referrals, appointment management    |
| **Admin**      | User management, system statistics, appointment oversight, create counselor accounts          |

### Default Admin Account

After first run, create an admin account via MySQL:

```sql
INSERT INTO users (name, email, password_hash, role, created_at)
VALUES ('Admin', 'admin@mindaconnect.com', '<hashed_password>', 'admin', NOW());
```

Or use the registration page for student accounts and the admin panel to create counselor accounts.

---

## 📸 Screenshots

| Landing Page | Student Dashboard | AI Chatbot |
|:---:|:---:|:---:|
| Modern landing with feature showcase | PHQ-9 results, tips, quick actions | Multi-session chat with risk detection |

| Counselor Dashboard | PHQ-9 Assessment | Admin Panel |
|:---:|:---:|:---:|
| Student profiles & risk alerts | 9-question screening tool | User management & analytics |

---

## 🔒 Security

- Passwords hashed with **Werkzeug** (scrypt/pbkdf2)
- Session-based authentication via **Flask-Login**
- Role-based access control (RBAC) with decorator guards
- CSRF protection on all forms
- SQL injection prevention via SQLAlchemy ORM

---

## 📄 License

This project was developed as part of the **CSP650 capstone project** at Universiti Teknologi MARA (UiTM).

---

## 🤝 Acknowledgments

- **Unsloth** — LLaMA-3 model optimization
- **Mesolitica** — Malay-English translation model
- **Rasa** — Intent classification framework
- **Flask** — Web framework
- **Chart.js** — Dashboard visualizations

---

<p align="center">
  Built with ❤️ for student mental health
</p>
