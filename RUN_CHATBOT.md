# How to Run Mindaconnect with Chatbot

You need to run two separate servers: the **Flask Backend** and the **Rasa NLU Server**.

Since Rasa has specific dependency requirements, it is highly recommended to use a **separate virtual environment** for it, or install it in your `ai_env` if compatible (though it might conflict with some torch versions).

## 1. Setup Rasa (First Time Only)

Open a new terminal and run:

```powershell
# Create a new environment for Rasa (Recommended)
python -m venv rasa_env
.\rasa_env\Scripts\activate

# Install Rasa
pip install rasa

# Train the initial model
cd rasa
rasa train nlu
```

## 2. Run the Application

You will need **two** terminal windows open.

### Terminal 1: Rasa Server
This handles intent classification (detecting suicide risk, appointment requests, etc.).

```powershell
# Activate Rasa environment
.\rasa_env\Scripts\activate

# Go to rasa directory
cd rasa

# Run the API server with CORS enabled
rasa run --enable-api --cors "*" --port 5005
```

### Terminal 2: Flask App + AI Engine
This runs the website and the Llama-3 model.

```powershell
# Activate AI environment (where torch/llama are installed)
.\ai_env\Scripts\activate

# Run the Flask app
python run.py
```

## 3. Access the App
Open your browser and go to: `http://127.0.0.1:5000`

## Notes
- The Flask app expects Rasa to be running at `http://localhost:5005`.
- If Rasa is not running, the chatbot will still work using the Llama model, but intent detection (risk flags, booking shortcuts) will be disabled.
