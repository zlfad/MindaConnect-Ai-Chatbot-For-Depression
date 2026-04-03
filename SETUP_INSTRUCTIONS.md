# MindaConnect Setup Instructions

Quick setup guide to get MindaConnect running on your local machine.

## Prerequisites

- Python 3.8 or higher installed
- MySQL Server installed and running
- pip (Python package manager)

## Step-by-Step Setup

### 1. Navigate to Project Directory

```bash
cd mindaconnect
```

### 2. Create and Activate Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up MySQL Database

**Option A: Using MySQL Command Line**
```sql
-- Open MySQL client
mysql -u root -p

-- Create database
CREATE DATABASE mindaconnect CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Exit MySQL
EXIT;
```

**Option B: Using MySQL Workbench or phpMyAdmin**
- Create a new database named `mindaconnect`
- Set character set to `utf8mb4`
- Set collation to `utf8mb4_unicode_ci`

### 5. Configure Database Connection

Edit `config.py` or set environment variable:

**Method 1: Edit config.py**
```python
# In config.py, update this line:
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://username:password@localhost:3306/mindaconnect'
```

**Method 2: Set Environment Variable**
```bash
# Windows
set DATABASE_URL=mysql+pymysql://root:yourpassword@localhost:3306/mindaconnect

# macOS/Linux
export DATABASE_URL=mysql+pymysql://root:yourpassword@localhost:3306/mindaconnect
```

### 6. (Optional) Seed Sample Data

To populate the database with sample users and tips for testing:

```bash
python seed_data.py
```

This will create:
- 1 Admin user
- 2 Professional users
- 2 Student users
- 10 Mental health tips across all severity levels

**Sample Credentials:**
- **Admin**: admin@mindaconnect.com / admin123
- **Professional**: sarah.johnson@mindaconnect.com / pro123
- **Student**: alex.thompson@university.edu / student123

### 7. Run the Application

```bash
python run.py
```

Or using Flask CLI:

```bash
# Windows
set FLASK_APP=run.py
flask run

# macOS/Linux
export FLASK_APP=run.py
flask run
```

The application will start at: **http://localhost:5000**

### 8. Access the Application

Open your web browser and navigate to:
```
http://localhost:5000
```

## First Steps After Setup

1. **Login or Register** a new user
2. **Take a PHQ-9 Assessment** to see how the depression screening works
3. **View Personalized Tips** based on your assessment results
4. **Book an Appointment** (if you registered as a student with professionals in the database)
5. **Explore Admin Features** (if you logged in as admin)

## Troubleshooting

### Connection Error to MySQL

**Problem:** "Can't connect to MySQL server"
**Solution:**
- Ensure MySQL server is running
- Check credentials in config.py
- Verify database name is correct

### Module Not Found Errors

**Problem:** "No module named 'flask'" or similar
**Solution:**
- Ensure virtual environment is activated
- Run: `pip install -r requirements.txt`

### Database Tables Not Created

**Problem:** Tables don't appear in MySQL
**Solution:**
- Check that database connection is correct
- The app automatically creates tables on first run
- You can manually trigger creation by running the app once

### Port Already in Use

**Problem:** "Address already in use"
**Solution:**
- Kill the process using port 5000
- Or change port in run.py: `app.run(debug=True, port=5001)`

## Development Notes

### Hot Reload

The app is configured with `debug=True` for development, which enables:
- Automatic reload on code changes
- Detailed error messages
- Debug mode

### Database Migrations

Currently using SQLAlchemy's automatic table creation. For production, consider:
- Flask-Migrate for database versioning
- Manual migration scripts
- Backup strategy

### Security in Production

Before deploying to production:
1. Set a strong SECRET_KEY in environment variables
2. Use HTTPS for all connections
3. Configure proper MySQL user permissions (least privilege)
4. Disable debug mode
5. Use a production WSGI server (gunicorn, uWSGI)
6. Implement rate limiting
7. Add logging and monitoring

## Next Steps

- Design and implement the chatbot interface
- Integrate a fine-tuned BERT model for NLP analysis
- Add email notifications
- Implement appointment reminders
- Add user analytics and reporting

## Support

For issues or questions, refer to the main README.md or contact the development team.

