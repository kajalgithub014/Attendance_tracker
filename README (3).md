# 🕒 Attendance Management System

A Flask-based web application for tracking employee/user attendance with role-based access — admins can manage users and view everyone's attendance records, while regular users can clock in/out and view their own history.

## Features

- 🔐 **Authentication** with hashed passwords (via Werkzeug's `generate_password_hash` / `check_password_hash`)
- 👥 **Role-based access control** — separate `admin` and `user` roles with distinct dashboards and permissions
- ⏱️ **Clock In / Clock Out** — users mark their daily in-time and out-time, with total hours worked auto-calculated
- 📊 **Admin dashboard** — view all registered users and drill into any user's full attendance history
- ➕ **User management** — admin can create new user accounts
- ⚙️ **Admin settings** — admin can update their own username and password
- 🗃️ **SQLite-backed storage** — lightweight, file-based database (`attendance.db`), no external DB server required
- 🔔 **Flash messages** for user feedback (invalid login, duplicate username, missing fields, etc.)
- 🌱 **Auto-seeded default accounts** on first run for quick testing

## Tech Stack

- **Python 3** + **Flask** — web framework and routing
- **SQLite3** — embedded relational database
- **Werkzeug security** — password hashing
- **Jinja2 templates** (`templates/`) — HTML rendering (login, admin, user, create-user, admin-settings pages)

## Project Structure

```
attendance-system/
├── app.py               # Flask app — routes, auth, clock in/out logic, admin & user dashboards
├── database.py           # SQLite connection helper + table schema (users, attendance)
├── attendance.db          # SQLite database file (auto-created on first run)
├── templates/             # Jinja2 HTML templates (login.html, admin.html, user.html, create_user.html, admin_settings.html)
├── static/                 # Static assets (CSS/JS/images, if any)
└── __pycache__/            # Python bytecode cache (auto-generated, safe to ignore/delete)
```

> **Note:** The `templates/` and `static/` folders were included in the project but no file contents were provided here — you'll need to make sure your actual HTML templates (`login.html`, `admin.html`, `user.html`, `create_user.html`, `admin_settings.html`) are present in `templates/` for the app to run, since `app.py` renders all of these by name.

## Database Schema

**`users`**
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK, autoincrement | |
| `username` | TEXT, unique, not null | |
| `password` | TEXT, not null | stored as a Werkzeug password hash |
| `role` | TEXT, not null | `"admin"` or `"user"` |

**`attendance`**
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK, autoincrement | |
| `user_id` | INTEGER, not null | foreign key → `users.id` |
| `date` | TEXT, not null | `YYYY-MM-DD` |
| `in_time` | TEXT | `HH:MM:SS` |
| `out_time` | TEXT | `HH:MM:SS` |
| `total_hours` | REAL | computed as `(out_time - in_time)` in hours, rounded to 2 decimals |

Tables are created automatically on startup via `create_tables()` in `database.py` if they don't already exist.

## Setup

### 1. Install dependencies

```bash
pip install flask werkzeug
```

### 2. Run the app

```bash
python app.py
```

The app starts in debug mode at `http://127.0.0.1:5000`. The database file (`attendance.db`) and its tables are created automatically on first run if they don't already exist.

### 3. Default seeded accounts

On first run, two accounts are automatically created if they don't already exist:

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `john` | `user123` | user |

> ⚠️ **Change these default credentials** before deploying anywhere beyond local testing — see [Security Notes](#security-notes) below.

## Usage

### As a regular user
1. Log in at `/` with your username and password.
2. You're redirected to `/user`, your personal dashboard.
3. Click **In-Time** to clock in for the day, and **Out-Time** to clock out — total hours are calculated automatically.
4. View your full attendance history on the same page.

### As an admin
1. Log in with an admin account — you're redirected to `/admin`.
2. Browse the list of all users; select any user to view their attendance records.
3. Go to `/create_user` to add new user accounts.
4. Go to `/admin/settings` to update your own admin username/password.

## Routes

| Route | Method(s) | Access | Description |
|---|---|---|---|
| `/` | GET | public | Renders the login page |
| `/login` | GET, POST | public | Authenticates and starts a session |
| `/admin` | GET | admin only | Admin dashboard — list users, view selected user's attendance |
| `/admin/settings` | GET, POST | admin only | Update admin's own username/password |
| `/create_user` | GET, POST | admin only | Create a new regular user account |
| `/user` | GET | user only | User dashboard — clock in/out and view own records |
| `/in_time` | POST | logged-in users | Marks today's clock-in time |
| `/out_time` | POST | logged-in users | Marks today's clock-out time and computes total hours |
| `/logout` | GET | logged-in users | Clears the session |

## Security Notes

This project is functional but has a few things worth hardening before any real deployment:

- **Hardcoded secret key** — `app.secret_key` is currently a placeholder string (`"your_secret_key_change_this"`). Replace it with a securely generated random value, ideally loaded from an environment variable.
- **Default credentials** — the seeded `admin`/`john` accounts use simple, publicly-visible passwords. Change or remove them in any non-local environment.
- **Debug mode** — `app.run(debug=True)` should be disabled in production, as Flask's debugger can expose sensitive information and allow arbitrary code execution if reachable externally.
- **No password complexity/validation rules** — consider adding minimum length/complexity checks on account creation.
- **No CSRF protection** — forms don't currently use CSRF tokens; consider adding `Flask-WTF` or similar if exposed beyond a trusted local network.

## Possible Improvements

- Add CSV/Excel export of attendance records
- Add date-range filtering on the admin dashboard
- Add password reset / "forgot password" flow
- Add pagination for large attendance histories
- Deploy behind a proper WSGI server (e.g. Gunicorn) instead of Flask's built-in dev server
