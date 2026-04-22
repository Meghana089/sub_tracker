# Subscription Tracker (Flask)

A Flask + HTML + CSS subscription tracker with user/admin login,
JSON file storage, automatic renewal countdown, and color-coded badges.

## Features
- Register / Login (users & admin)
- Add subscriptions: Service, Cost, Monthly/Annual, Renewal Date
- Auto-calculates **days left** until renewal
- 🟧 **UPCOMING RENEWAL** badge (≤ 7 days)
- 🟥 **RENEW NOW** badge (expired)
- 🟩 Active otherwise
- Card-layout dashboard for users
- Admin dashboard: see all users + all subscriptions
- Data stored in `subscriptions.json` and `users.json`
- JSON API: `GET /api/subscriptions`

## Default admin
- Email: `admin@example.com`
- Password: `admin123`

## Setup & Run

### 1. Install Python 3.9+
Check: `python --version`

### 2. (Recommended) Create a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\activate
```
**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
python app.py
```

### 5. Open in your browser
http://127.0.0.1:5000

## Folder structure
```
subtracker/
├── app.py
├── requirements.txt
├── README.md
├── subscriptions.json   (auto-created)
├── users.json           (auto-created)
├── static/
│   └── css/
│       └── style.css
└── templates/
    ├── base.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── add.html
    └── admin.html
```

## First steps
1. Log in as admin (`admin@example.com` / `admin123`) → see admin dashboard.
2. Or register a new user → add subscriptions → see countdown cards.

## Stop the server
Press `Ctrl + C` in the terminal.
