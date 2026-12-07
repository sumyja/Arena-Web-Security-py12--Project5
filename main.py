import os
import csv
import io
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, Response
from werkzeug.security import check_password_hash
from database import Database

app = Flask(__name__)
app.secret_key = 'freelance_secret_key_123'

# Initialize database tables and demo seed
Database.init_db()

# --- Auth Decorator ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Template Filters ---
@app.template_filter('currency')
def currency_filter(val):
    try:
        return f"${float(val):,.2f}"
    except (ValueError, TypeError):
        return "$0.00"

@app.template_filter('date_format')
def date_format_filter(val):
    if not val:
        return ""
    try:
        d = datetime.strptime(str(val).split(' ')[0], '%Y-%m-%d')
        return d.strftime('%b %d, %Y')
    except Exception:
        return str(val)

# --- Auth Routes ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        # Fast demo sign-in option
        if request.form.get('action') == 'demo':
            user = Database.get_user_by_username('admin')
            if user:
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['name'] = user['name'] or user['username']
                flash('Signed in as demo user.', 'success')
                return redirect(url_for('dashboard'))

        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html', username=username)

        user = Database.get_user_by_username(username)
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['name'] = user['name'] or user['username']
            flash(f'Welcome back, {session["name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        name = request.form.get('name', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        errors = []
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters.')
        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html', username=username, name=name)

        user_id, err = Database.create_user(username, password, name)
        if err:
            flash(err, 'danger')
            return render_template('register.html', username=username, name=name)

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# --- Dashboard Route ---
@app.route('/')
@login_required
def dashboard():
    stats = Database.get_dashboard_stats()
    return render_template('index.html', stats=stats)

# --- Client Routes ---
@app.route('/clients')
@login_required
def clients_list():
    search = request.args.get('search', '').strip()
    clients = Database.get_clients(search=search)
    return render_template('clients.html', clients=clients, search=search)

@app.route('/clients/add', methods=['GET', 'POST'])
@login_required
def client_add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        company = request.form.get('company', '').strip()
        notes = request.form.get('notes', '').strip()

        errors = []
        if not name:
            errors.append('Client name is required.')
        if not email:
            errors.append('Client email is required.')
        elif '@' not in email or '.' not in email:
            errors.append('Please provide a valid email address.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('client_form.html', form=request.form, is_edit=False)

        cid = Database.add_client(name, email, phone, company, notes)
        flash(f'Client "{name}" added successfully.', 'success')
        return redirect(url_for('client_detail', client_id=cid))

    return render_template('client_form.html', form={}, is_edit=False)

@app.route('/clients/<int:client_id>')
@login_required
def client_detail(client_id):
    client = Database.get_client(client_id)
    if not client:
        flash('Client not found.', 'warning')
        return redirect(url_for('clients_list'))

    projects = Database.get_client_projects(client_id)
    total_val = sum(p['budget'] for p in projects)
    total_paid = sum(p['paid_amount'] for p in projects)
    balance = total_val - total_paid

    return render_template('client_detail.html', client=client, projects=projects, total_val=total_val, total_paid=total_paid, balance=balance)

@app.route('/clients/<int:client_id>/edit', methods=['GET', 'POST'])
@login_required
def client_edit(client_id):
    client = Database.get_client(client_id)
    if not client:
        flash('Client not found.', 'warning')
        return redirect(url_for('clients_list'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        company = request.form.get('company', '').strip()
        notes = request.form.get('notes', '').strip()

        errors = []
        if not name:
            errors.append('Client name is required.')
        if not email:
            errors.append('Client email is required.')
        elif '@' not in email or '.' not in email:
            errors.append('Please provide a valid email address.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('client_form.html', form=request.form, is_edit=True, client=client)

        Database.update_client(client_id, name, email, phone, company, notes)
        flash(f'Client "{name}" updated.', 'success')
        return redirect(url_for('client_detail', client_id=client_id))

    return render_template('client_form.html', form=client, is_edit=True, client=client)

@app.route('/clients/<int:client_id>/delete', methods=['POST'])
@login_required
def client_delete(client_id):
    client = Database.get_client(client_id)
    if client:
        Database.delete_client(client_id)
        flash(f'Client "{client["name"]}" deleted.', 'success')
    return redirect(url_for('clients_list'))

@app.route('/clients/export')
@login_required
def clients_export():
    clients = Database.get_clients()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Name', 'Company', 'Email', 'Phone', 'Projects', 'Total Budget ($)', 'Notes'])
    for c in clients:
        writer.writerow([c['id'], c['name'], c['company'] or '', c['email'], c['phone'] or '', c['project_count'], f"{c['total_budget']:.2f}", c['notes'] or ''])

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=clients.csv'}
    )

# --- Project Routes ---
@app.route('/projects')
@login_required
def projects_list():
    search = request.args.get('search', '').strip()
    status = request.args.get('status', 'All').strip()
    client_id = request.args.get('client_id', '').strip()
    cid = int(client_id) if client_id.isdigit() else None

    projects = Database.get_projects(search=search, status=status, client_id=cid)
    all_clients = Database.get_clients()

    return render_template('projects.html', projects=projects, clients=all_clients, search=search, status=status, selected_client_id=cid)

@app.route('/projects/add', methods=['GET', 'POST'])
@login_required
def project_add():
    clients = Database.get_clients()
    if not clients:
        flash('Please create at least one client before adding projects.', 'warning')
        return redirect(url_for('client_add'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        client_id = request.form.get('client_id', '').strip()
        budget_str = request.form.get('budget', '0').strip()
        paid_str = request.form.get('paid_amount', '0').strip()
        deadline = request.form.get('deadline', '').strip()
        status = request.form.get('status', 'Pending').strip()
        description = request.form.get('description', '').strip()

        errors = []
        if not title:
            errors.append('Project title is required.')
        if not client_id or not client_id.isdigit():
            errors.append('Please select a client.')

        try:
            budget = float(budget_str)
            if budget < 0:
                errors.append('Budget cannot be negative.')
        except ValueError:
            errors.append('Please enter a valid numeric budget.')

        try:
            paid_amount = float(paid_str) if paid_str else 0.0
            if paid_amount < 0:
                errors.append('Paid amount cannot be negative.')
        except ValueError:
            errors.append('Please enter a valid numeric paid amount.')

        if not deadline:
            errors.append('Deadline is required.')
        else:
            try:
                datetime.strptime(deadline, '%Y-%m-%d')
            except ValueError:
                errors.append('Deadline format must be YYYY-MM-DD.')

        if status not in ('Pending', 'In Progress', 'Completed'):
            errors.append('Invalid project status.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('project_form.html', form=request.form, clients=clients, is_edit=False)

        pid = Database.add_project(title, client_id, budget, paid_amount, deadline, status, description)
        flash(f'Project "{title}" created.', 'success')
        return redirect(url_for('project_detail', project_id=pid))

    preselected_client = request.args.get('client_id', '')
    default_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('project_form.html', form={'client_id': preselected_client, 'deadline': default_date, 'budget': '0.00', 'paid_amount': '0.00', 'status': 'Pending'}, clients=clients, is_edit=False)

@app.route('/projects/<int:project_id>')
@login_required
def project_detail(project_id):
    project = Database.get_project(project_id)
    if not project:
        flash('Project not found.', 'warning')
        return redirect(url_for('projects_list'))

    budget = project['budget'] or 0.0
    paid = project['paid_amount'] or 0.0
    balance = max(0.0, budget - paid)
    progress_pct = round((paid / budget * 100), 1) if budget > 0 else 0.0

    return render_template('project_detail.html', project=project, balance=balance, progress_pct=min(progress_pct, 100.0))

@app.route('/projects/<int:project_id>/edit', methods=['GET', 'POST'])
@login_required
def project_edit(project_id):
    project = Database.get_project(project_id)
    if not project:
        flash('Project not found.', 'warning')
        return redirect(url_for('projects_list'))

    clients = Database.get_clients()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        client_id = request.form.get('client_id', '').strip()
        budget_str = request.form.get('budget', '0').strip()
        paid_str = request.form.get('paid_amount', '0').strip()
        deadline = request.form.get('deadline', '').strip()
        status = request.form.get('status', 'Pending').strip()
        description = request.form.get('description', '').strip()

        errors = []
        if not title:
            errors.append('Project title is required.')
        if not client_id or not client_id.isdigit():
            errors.append('Please select a client.')

        try:
            budget = float(budget_str)
            if budget < 0:
                errors.append('Budget cannot be negative.')
        except ValueError:
            errors.append('Please enter a valid numeric budget.')

        try:
            paid_amount = float(paid_str) if paid_str else 0.0
            if paid_amount < 0:
                errors.append('Paid amount cannot be negative.')
        except ValueError:
            errors.append('Please enter a valid numeric paid amount.')

        if not deadline:
            errors.append('Deadline is required.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('project_form.html', form=request.form, clients=clients, is_edit=True, project=project)

        Database.update_project(project_id, title, client_id, budget, paid_amount, deadline, status, description)
        flash(f'Project "{title}" updated.', 'success')
        return redirect(url_for('project_detail', project_id=project_id))

    return render_template('project_form.html', form=project, clients=clients, is_edit=True, project=project)

@app.route('/projects/<int:project_id>/status', methods=['POST'])
@login_required
def project_status_update(project_id):
    new_status = request.form.get('status')
    if new_status in ('Pending', 'In Progress', 'Completed'):
        Database.update_project_status(project_id, new_status)
        flash(f'Status changed to {new_status}.', 'success')
    return redirect(request.referrer or url_for('projects_list'))

@app.route('/projects/<int:project_id>/delete', methods=['POST'])
@login_required
def project_delete(project_id):
    project = Database.get_project(project_id)
    if project:
        Database.delete_project(project_id)
        flash(f'Project "{project["title"]}" deleted.', 'success')
    return redirect(url_for('projects_list'))

@app.route('/projects/export')
@login_required
def projects_export():
    search = request.args.get('search', '').strip()
    status = request.args.get('status', 'All').strip()
    client_id = request.args.get('client_id', '').strip()
    cid = int(client_id) if client_id.isdigit() else None

    projects = Database.get_projects(search=search, status=status, client_id=cid)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Title', 'Client', 'Budget ($)', 'Paid ($)', 'Remaining ($)', 'Deadline', 'Status', 'Description'])
    for p in projects:
        budget = p['budget'] or 0.0
        paid = p['paid_amount'] or 0.0
        rem = max(0.0, budget - paid)
        writer.writerow([p['id'], p['title'], p['client_name'], f"{budget:.2f}", f"{paid:.2f}", f"{rem:.2f}", p['deadline'], p['status'], p['description'] or ''])

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=projects.csv'}
    )

if __name__ == '__main__':
    app.run(debug=True, port=5000)
