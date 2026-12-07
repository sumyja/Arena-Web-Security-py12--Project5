# Freelance Project & Client Manager

A web application built with Flask and SQLite to help freelancers manage clients, track project deadlines, monitor budgets, and view project statuses.

## Features

- **Dashboard Overview**: Displays total clients, total projects, completed projects, total project value ($), completed project value ($), collected payments, and remaining balance. Includes a visual project status breakdown chart and upcoming deadlines tracker.
- **Client Management**: Full CRUD support (Add, View, Edit, Delete). View each client's profile with all associated projects and financial summary. Search clients by name, company, or email.
- **Project Management**: Create and assign projects to clients with budget, payment tracking, deadline, and status (`Pending`, `In Progress`, `Completed`). Update status directly from the list, filter by status or client, and search projects.
- **Database (SQLite)**: Stores users, clients, and projects with foreign keys. Sample data is automatically seeded on first launch.
- **Form Validation**: Validates user inputs (required fields, email format, non-negative budget/payments, valid dates) and displays error messages.
- **Authentication**: Simple session-based login and registration system with password hashing (`werkzeug.security`). Includes a quick 1-click demo login option.
- **CSV Export**: Export projects and clients data directly to CSV format.

## Project Structure

```
project5/
├── main.py             # Main entry point: Flask app, routes, and authentication
├── database.py         # SQLite database management class and helper methods
├── static/
│   ├── css/style.css   # Custom CSS styling
│   └── js/main.js      # Chart.js initialization
├── templates/          # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── clients.html
│   ├── client_form.html
│   ├── client_detail.html
│   ├── projects.html
│   ├── project_form.html
│   ├── project_detail.html
│   ├── login.html
│   └── register.html
├── requirements.txt    # Project dependencies
└── README.md           # Documentation
```

## How to Run

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Flask application**:
   ```bash
   python main.py
   ```

3. **Open the browser**:
   Go to [http://127.0.0.1:5000](http://127.0.0.1:5000)

4. **Login**:
   - Use the **1-Click Demo Login** button on the sign-in page, or
   - Enter credentials:
     - **Username**: `admin`
     - **Password**: `admin123`
   - Or click "Register" to create a new user account.
