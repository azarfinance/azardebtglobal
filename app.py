from flask import Flask, request, jsonify, session
from flask_cors import CORS
import pandas as pd
from datetime import datetime
import sqlite3

app = Flask(__name__)
app.secret_key = "azar_secret"
CORS(app, supports_credentials=True)

def db():
    return sqlite3.connect("db.sqlite")

def init():
    conn = db()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        email TEXT,
        password TEXT,
        role TEXT
    )
    """)

    c.execute("SELECT * FROM users WHERE email='admin@azar.com'")
    if not c.fetchone():
        c.execute("INSERT INTO users VALUES (NULL,'admin@azar.com','admin123','admin')")

    conn.commit()
    conn.close()

init()

@app.route('/signup', methods=['POST'])
def signup():
    data = request.json
    conn = db()
    c = conn.cursor()
    c.execute("INSERT INTO users VALUES (NULL,?,?,?)",
              (data['email'], data['password'], 'user'))
    conn.commit()
    conn.close()
    return jsonify({"msg":"created"})

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    conn = db()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=? AND password=?",
              (data['email'], data['password']))
    user = c.fetchone()

    if user:
        session['user'] = user[1]
        session['role'] = user[3]
        return jsonify({"role": user[3]})
    return jsonify({"error":"bad login"})

@app.route('/upload', methods=['POST'])
def upload():
    if 'user' not in session:
        return jsonify({"error":"login required"})

    file = request.files['file']
    df = pd.read_excel(file)

    total = df['Loan Amount'].sum()
    paid = df['Paid'].sum()
    outstanding = total - paid

    today = datetime.today()
    df['Due Date'] = pd.to_datetime(df['Due Date'])

    overdue = df[df['Due Date'] < today]
    overdue_amount = overdue['Loan Amount'].sum()

    par30 = (overdue_amount / total) * 100 if total > 0 else 0

    return jsonify({
        "total": round(float(total),2),
        "paid": round(float(paid),2),
        "outstanding": round(float(outstanding),2),
        "par30": round(float(par30),2)
    })

@app.route('/admin/users')
def users():
    if session.get('role') != 'admin':
        return jsonify({"error":"admin only"})

    conn = db()
    c = conn.cursor()
    c.execute("SELECT id,email,role FROM users")
    return jsonify(c.fetchall())

if __name__ == "__main__":
    app.run()