import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'change-me-to-a-random-string-31school'

def init_db():
    conn = sqlite3.connect('school.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS admissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_name TEXT NOT NULL,
        parent_phone TEXT NOT NULL,
        email TEXT,
        grade TEXT,
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )''')
    c.execute("SELECT id FROM users WHERE username = 'admin'")
    if not c.fetchone():
        c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                  ('admin', generate_password_hash('admin123')))
    conn.commit()
    conn.close()

init_db()

def get_db():
    conn = sqlite3.connect('school.db')
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录', 'warning')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/admission', methods=['GET', 'POST'])
def admission():
    if request.method == 'POST':
        student_name = request.form['student_name']
        parent_phone = request.form['parent_phone']
        email = request.form.get('email', '')
        grade = request.form.get('grade', '七年级')
        message = request.form.get('message', '')
        conn = get_db()
        conn.execute(
            "INSERT INTO admissions (student_name, parent_phone, email, grade, message) VALUES (?, ?, ?, ?, ?)",
            (student_name, parent_phone, email, grade, message)
        )
        conn.commit()
        conn.close()
        flash('报名成功！招生办会在3个工作日内与您联系。', 'success')
        return redirect(url_for('admission'))
    return render_template('admission.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash('登录成功', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('用户名或密码错误', 'danger')
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    conn = get_db()
    admissions = conn.execute("SELECT * FROM admissions ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template('admin/dashboard.html', admissions=admissions)

@app.route('/admin/delete/<int:admission_id>')
@login_required
def delete_admission(admission_id):
    conn = get_db()
    conn.execute("DELETE FROM admissions WHERE id = ?", (admission_id,))
    conn.commit()
    conn.close()
    flash('记录已删除', 'success')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)