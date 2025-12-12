# Multi-tenant Backend (FastAPI + MongoDB)

## Setup
1. Create virtual env:
   - `python -m venv venv`
   - `venv\Scripts\activate.bat`
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Ensure MongoDB is running at `mongodb://localhost:27017`
4. Start server:
   - `uvicorn app.main:app --reload`

Open `http://127.0.0.1:8000/docs` to use the interactive API docs.
