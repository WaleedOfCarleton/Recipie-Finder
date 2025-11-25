Recipe Recommendation System - Setup Guide
===========================================

1. Create Virtual Environment
-----------------------------
python -m venv venv

2. Activate Virtual Environment
-------------------------------
Windows:
    venv\Scripts\activate

Mac/Linux:
    source venv/bin/activate

3. Install Dependencies
-----------------------
pip install -r requirements.txt

4. Prepare Data
---------------
- Place all dataset files inside the backend/data directory.
- Ensure cleaned recipe and interaction datasets exist.

5. Train Models (Optional)
---------------------------
ensure you are in the backend directory
python engine/model_generation.py

6. Run Server
-------------
uvicorn main:app --reload

7. Frontend Usage
-----------------
- Open index.html in browser
- Interact with chat
- History stored in data/user_history.json

8. Notes
--------
- Ensure model files exist inside backend/models directory.
- Debug logs saved automatically.