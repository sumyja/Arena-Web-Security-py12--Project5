import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

DB_NAME = 'freelance.db'

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

class Database:
    @staticmethod
    def init_db():
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                name TEXT
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                company TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                client_id INTEGER NOT NULL,
                budget REAL NOT NULL DEFAULT 0.0,
                paid_amount REAL NOT NULL DEFAULT 0.0,
                deadline DATE NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
            )
        ''')

        conn.commit()

        # Seed sample data if database is empty
        cursor.execute("SELECT COUNT(*) as count FROM users")
        if cursor.fetchone()['count'] == 0:
            Database.seed_sample_data(conn)

        conn.close()

    @staticmethod
    def seed_sample_data(conn):
        cursor = conn.cursor()

        # Default user: admin / admin123
        hashed = generate_password_hash('admin123')
        cursor.execute("INSERT INTO users (username, password, name) VALUES (?, ?, ?)",
                       ('admin', hashed, 'Chadni'))

        # Clients
        clients_data = [
            ('Acme Corp', 'contact@acme.com', '+1 555-0100', 'Acme Corporation', 'Key enterprise partner'),
            ('TechStart Inc', 'hello@techstart.io', '+1 555-0145', 'TechStart Studio', 'Fast-growing startup client'),
            ('Green Valley Organics', 'info@greenvalley.org', '+1 555-0189', 'Green Valley Foods', 'Local retail business'),
            ('Blue Wave Agency', 'team@bluewave.net', '+1 555-0212', 'Blue Wave Media', 'Digital marketing agency')
        ]
        cursor.executemany("INSERT INTO clients (name, email, phone, company, notes) VALUES (?, ?, ?, ?, ?)", clients_data)

        # Projects
        projects_data = [
            ('E-Commerce Website Redesign', 1, 6500.00, 6500.00, '2026-10-15', 'Completed', 'Full redesign and checkout optimization.'),
            ('Mobile App API Development', 2, 9200.00, 4600.00, '2026-12-01', 'In Progress', 'Build REST endpoints for iOS and Android apps.'),
            ('Company Brand Guidelines', 4, 3400.00, 3400.00, '2026-11-05', 'Completed', 'Logo guidelines, typography, and color schemes.'),
            ('Inventory Management Portal', 3, 7800.00, 2000.00, '2026-12-25', 'In Progress', 'Internal portal for managing stock and suppliers.'),
            ('SEO & Content Strategy', 1, 2400.00, 0.00, '2027-01-15', 'Pending', 'Keyword research and blog content calendar.'),
            ('Payment Gateway Integration', 2, 4500.00, 0.00, '2027-01-20', 'Pending', 'Add Stripe and PayPal payment support.')
        ]
        cursor.executemany('''
            INSERT INTO projects (title, client_id, budget, paid_amount, deadline, status, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', projects_data)

        conn.commit()

    # --- User Methods ---
    @staticmethod
    def get_user_by_username(username):
        conn = get_connection()
        user = conn.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (username.strip(),)).fetchone()
        conn.close()
        return user

    @staticmethod
    def create_user(username, password, name=""):
        conn = get_connection()
        cursor = conn.cursor()
        hashed = generate_password_hash(password)
        try:
            cursor.execute("INSERT INTO users (username, password, name) VALUES (?, ?, ?)",
                           (username.strip(), hashed, name.strip()))
            conn.commit()
            uid = cursor.lastrowid
            conn.close()
            return uid, None
        except sqlite3.IntegrityError:
            conn.close()
            return None, "Username is already taken."

    # --- Client Methods ---
    @staticmethod
    def get_clients(search=None):
        conn = get_connection()
        query = '''
            SELECT c.*, 
                   COUNT(p.id) as project_count,
                   SUM(CASE WHEN p.status = 'Completed' THEN 1 ELSE 0 END) as completed_count,
                   COALESCE(SUM(p.budget), 0.0) as total_budget
            FROM clients c
            LEFT JOIN projects p ON c.id = p.client_id
        '''
        params = []
        if search:
            query += ' WHERE c.name LIKE ? OR c.company LIKE ? OR c.email LIKE ?'
            q = f"%{search.strip()}%"
            params.extend([q, q, q])

        query += ' GROUP BY c.id ORDER BY c.name ASC'
        clients = conn.execute(query, params).fetchall()
        conn.close()
        return clients

    @staticmethod
    def get_client(client_id):
        conn = get_connection()
        client = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
        conn.close()
        return client

    @staticmethod
    def add_client(name, email, phone, company, notes):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO clients (name, email, phone, company, notes)
            VALUES (?, ?, ?, ?, ?)
        ''', (name.strip(), email.strip(), phone.strip() if phone else None, company.strip() if company else None, notes.strip() if notes else None))
        conn.commit()
        cid = cursor.lastrowid
        conn.close()
        return cid

    @staticmethod
    def update_client(client_id, name, email, phone, company, notes):
        conn = get_connection()
        conn.execute('''
            UPDATE clients
            SET name = ?, email = ?, phone = ?, company = ?, notes = ?
            WHERE id = ?
        ''', (name.strip(), email.strip(), phone.strip() if phone else None, company.strip() if company else None, notes.strip() if notes else None, client_id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete_client(client_id):
        conn = get_connection()
        conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
        conn.commit()
        conn.close()

    @staticmethod
    def get_client_projects(client_id):
        conn = get_connection()
        projects = conn.execute('''
            SELECT * FROM projects 
            WHERE client_id = ? 
            ORDER BY deadline ASC
        ''', (client_id,)).fetchall()
        conn.close()
        return projects

    # --- Project Methods ---
    @staticmethod
    def get_projects(search=None, status=None, client_id=None):
        conn = get_connection()
        query = '''
            SELECT p.*, c.name as client_name, c.company as client_company
            FROM projects p
            JOIN clients c ON p.client_id = c.id
            WHERE 1=1
        '''
        params = []
        if search:
            query += ' AND (p.title LIKE ? OR p.description LIKE ? OR c.name LIKE ?)'
            q = f"%{search.strip()}%"
            params.extend([q, q, q])

        if status and status != 'All':
            query += ' AND p.status = ?'
            params.append(status)

        if client_id:
            query += ' AND p.client_id = ?'
            params.append(client_id)

        query += ' ORDER BY p.deadline ASC'
        projects = conn.execute(query, params).fetchall()
        conn.close()
        return projects

    @staticmethod
    def get_project(project_id):
        conn = get_connection()
        project = conn.execute('''
            SELECT p.*, c.name as client_name, c.company as client_company, c.email as client_email, c.phone as client_phone
            FROM projects p
            JOIN clients c ON p.client_id = c.id
            WHERE p.id = ?
        ''', (project_id,)).fetchone()
        conn.close()
        return project

    @staticmethod
    def add_project(title, client_id, budget, paid_amount, deadline, status, description):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO projects (title, client_id, budget, paid_amount, deadline, status, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (title.strip(), int(client_id), float(budget), float(paid_amount), deadline.strip(), status.strip(), description.strip() if description else None))
        conn.commit()
        pid = cursor.lastrowid
        conn.close()
        return pid

    @staticmethod
    def update_project(project_id, title, client_id, budget, paid_amount, deadline, status, description):
        conn = get_connection()
        conn.execute('''
            UPDATE projects
            SET title = ?, client_id = ?, budget = ?, paid_amount = ?, deadline = ?, status = ?, description = ?
            WHERE id = ?
        ''', (title.strip(), int(client_id), float(budget), float(paid_amount), deadline.strip(), status.strip(), description.strip() if description else None, project_id))
        conn.commit()
        conn.close()

    @staticmethod
    def update_project_status(project_id, status):
        conn = get_connection()
        conn.execute("UPDATE projects SET status = ? WHERE id = ?", (status, project_id))
        conn.commit()
        conn.close()

    @staticmethod
    def delete_project(project_id):
        conn = get_connection()
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
        conn.close()

    # --- Dashboard Calculations ---
    @staticmethod
    def get_dashboard_stats():
        conn = get_connection()

        # Clients count
        total_clients = conn.execute("SELECT COUNT(*) as count FROM clients").fetchone()['count']

        # Project counts & sums
        stats_row = conn.execute('''
            SELECT 
                COUNT(*) as total_projects,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) as completed_projects,
                SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) as in_progress_projects,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) as pending_projects,
                COALESCE(SUM(budget), 0.0) as total_project_value,
                COALESCE(SUM(CASE WHEN status = 'Completed' THEN budget ELSE 0 END), 0.0) as completed_project_value,
                COALESCE(SUM(paid_amount), 0.0) as total_paid
            FROM projects
        ''').fetchone()

        total_projects = stats_row['total_projects'] or 0
        completed_projects = stats_row['completed_projects'] or 0
        in_progress_projects = stats_row['in_progress_projects'] or 0
        pending_projects = stats_row['pending_projects'] or 0
        total_value = stats_row['total_project_value'] or 0.0
        completed_value = stats_row['completed_project_value'] or 0.0
        total_paid = stats_row['total_paid'] or 0.0
        remaining_balance = total_value - total_paid

        # Recent 5 projects
        recent_projects = conn.execute('''
            SELECT p.*, c.name as client_name
            FROM projects p
            JOIN clients c ON p.client_id = c.id
            ORDER BY p.id DESC
            LIMIT 5
        ''').fetchall()

        # Upcoming 5 pending/active deadlines
        upcoming_deadlines = conn.execute('''
            SELECT p.*, c.name as client_name
            FROM projects p
            JOIN clients c ON p.client_id = c.id
            WHERE p.status != 'Completed'
            ORDER BY p.deadline ASC
            LIMIT 5
        ''').fetchall()

        conn.close()

        return {
            'total_clients': total_clients,
            'total_projects': total_projects,
            'completed_projects': completed_projects,
            'in_progress_projects': in_progress_projects,
            'pending_projects': pending_projects,
            'total_project_value': total_value,
            'completed_project_value': completed_value,
            'total_paid': total_paid,
            'remaining_balance': remaining_balance,
            'recent_projects': recent_projects,
            'upcoming_deadlines': upcoming_deadlines
        }
