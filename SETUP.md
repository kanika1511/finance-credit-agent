# Setup Guide — Finance Credit Follow-Up Email Agent

## Prerequisites

- Python 3.10 or higher installed
- A Google Gemini API key (free): https://aistudio.google.com/apikey

---

## Step-by-Step Setup

### 1. Open Terminal in Project Folder

```powershell
cd path\to\finance-credit-agent
```

### 2. Create Virtual Environment

```powershell
python -m venv venv
```

### 3. Install Dependencies

```powershell
.\venv\Scripts\pip.exe install -r requirements.txt
```

### 4. Add Your API Key

Open the `.env` file and paste your Gemini API key on line 4:

```
GOOGLE_API_KEY=AIzaSyYourActualKeyHere
```

Save the file.

---

## Running the Agent

### CLI Mode (generates emails + audit log)

```powershell
.\venv\Scripts\python.exe main.py
```

### Streamlit Dashboard (interactive UI)

```powershell
.\venv\Scripts\streamlit.exe run app.py
```

---

## Quick Reference

| Command | What it does |
|---------|-------------|
| `python -m venv venv` | Creates virtual environment |
| `.\venv\Scripts\pip.exe install -r requirements.txt` | Installs all packages |
| `.\venv\Scripts\python.exe main.py` | Runs the agent (CLI) |
| `.\venv\Scripts\python.exe main.py --mode smtp` | Runs with real email sending |
| `.\venv\Scripts\python.exe main.py --log-level DEBUG` | Runs with verbose logging |
| `.\venv\Scripts\streamlit.exe run app.py` | Opens the web dashboard |

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `GOOGLE_API_KEY not set` | Add your key to the `.env` file |
| `429 RESOURCE_EXHAUSTED` | Free tier quota used up — wait 1 minute or use a new API key |
| `Module not found` | Run `.\venv\Scripts\pip.exe install -r requirements.txt` again |
| `python not recognized` | Make sure Python 3.10+ is installed and added to PATH |
