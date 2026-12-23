# IT Department Board v2 (Ubuntu)
Use a new folder. This version has a new database structure.

Terminal 1:
    cd backend
    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Terminal 2:
    cd frontend && npm install && npm run dev

Open http://localhost:5173. Add branches, vendors and users first, then inventory.
Network status: `python manage.py ping` (from backend, venv active).
Back up backend/db.sqlite3 and backend/private_files.
Before real company data: security review, HTTPS, DEBUG=0, SECRET_KEY, roles, backups.
