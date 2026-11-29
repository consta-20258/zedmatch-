import os
from flask import Flask, render_template_string, request, redirect, session
from datetime import datetime, timedelta
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE_URL = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL') or os.environ.get('POSTGRES_URL_NON_POOLING') or os.environ.get('STORAGE_URL')
USE_POSTGRES = False
if DATABASE_URL:
    try:
        import psycopg2
        USE_POSTGRES = True
        if DATABASE_URL.startswith("postgres://"):
            DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    except:
        USE_POSTGRES = False

app = Flask(__name__)
app.secret_key = "zedmatch-secret-2026-zambia-permanent"
SQLITE_DB = "/tmp/zedmatch.db"

def get_conn():
    if USE_POSTGRES:
        conn = __import__('psycopg2').connect(DATABASE_URL)
        return conn
    else:
        conn = sqlite3.connect(SQLITE_DB)
        conn.row_factory = sqlite3.Row
        return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    if USE_POSTGRES:
        cur.execute("""CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL, age INTEGER, gender TEXT, location TEXT,
            bio TEXT, last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_premium INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    else:
        cur.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL, age INTEGER, gender TEXT, location TEXT,
            bio TEXT, last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_premium INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit()
    try: conn.close()
    except: pass

init_db()

@app.before_request
def update_last_seen():
    if 'user_id' in session:
        try:
            conn = get_conn(); cur = conn.cursor()
            now = datetime.now().isoformat()
            if USE_POSTGRES: cur.execute("UPDATE users SET last_seen = %s WHERE id = %s", (now, session['user_id']))
            else: cur.execute("UPDATE users SET last_seen = ? WHERE id = ?", (now, session['user_id']))
            conn.commit(); conn.close()
        except: pass

def is_online(s):
    if not s: return False
    try:
        last = datetime.fromisoformat(str(s).split('.')[0])
        return datetime.now() - last < timedelta(minutes=5)
    except: return False

def fetch_all(query, params=()):
    conn=get_conn(); cur=conn.cursor()
    if USE_POSTGRES:
        cur.execute(query.replace("?", "%s"), params)
        cols=[d[0] for d in cur.description]
        rows=[dict(zip(cols,r)) for r in cur.fetchall()]
    else:
        cur.execute(query, params)
        rows=[dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def fetch_one(query, params=()):
    conn=get_conn(); cur=conn.cursor()
    if USE_POSTGRES:
        cur.execute(query.replace("?", "%s"), params)
        row=cur.fetchone()
        if not row: 
            conn.close(); return None
        cols=[d[0] for d in cur.description]
        result=dict(zip(cols,row))
    else:
        cur.execute(query, params)
        r=cur.fetchone()
        result=dict(r) if r else None
    conn.close()
    return result

def execute(query, params=()):
    conn=get_conn(); cur=conn.cursor()
    cur.execute(query.replace("?", "%s") if USE_POSTGRES else query, params)
    conn.commit(); conn.close()

BASE = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{font-family:Arial;background:#fff0f5;margin:0} header{background:#e91e63;color:white;padding:15px;text-align:center}
.card{background:white;margin:10px;padding:15px;border-radius:10px;box-shadow:0 2px 5px #ccc}
.btn{background:#e91e63;color:white;padding:10px 15px;border:none;border-radius:5px;cursor:pointer;text-decoration:none;display:inline-block}
.online{color:green;font-weight:bold} .offline{color:gray} nav a{margin:0 8px;color:white;text-decoration:none}
.badge{background:gold;color:black;padding:2px 6px;border-radius:10px;font-size:12px}</style></head><body>
<header><h2>❤️ ZedMatch Zambia 🇿🇲</h2><nav><a href="/">Home</a> <a href="/online">Online</a> <a href="/terms">Terms</a> <a href="/contact">Contact</a> <a href="/payment">Payment</a> <a href="/admin">Admin</a>
{% if session.user_id %}<a href="/logout">Logout</a>{% else %}<a href="/login">Login</a>{% endif %}</nav></header>
<div style="padding:15px">{% if dbtype %}<div style="background:{{'#d4edda' if 'PERMANENT' in dbtype else '#fff3cd'}};padding:8px;border-radius:5px;text-align:center">DB: {{dbtype}} {{'✅ Permanent - Never Deletes' if 'PERMANENT' in dbtype else '⚠️ Temporary'}}</div>{% endif %}{{content|safe}}</div>
<footer style="text-align:center;padding:20px;background:#333;color:white">WhatsApp: 0979593755 | zedmatch@co.zm<br>© 2026 ZedMatch - {{dbtype}}</footer></body></html>"""

@app.route("/")
def home():
    users=fetch_all("SELECT * FROM users ORDER BY last_seen DESC LIMIT 20")
    html="<h3>Find Love in Zambia 🇿🇲</h3>"
    for u in users:
        s='<span class="online">● Online Now</span>' if is_online(str(u.get('last_seen'))) else '<span class="offline">● Offline</span>'
        prem='<span class=badge>⭐ Premium</span>' if u.get('is_premium') else ''
        html+=f"<div class='card'><b>{u['name']}</b> {prem} ({u.get('age')}) - {u.get('location')}<br>{s}<br>{u.get('bio') or ''}</div>"
    html+="<br><a class='btn' href='/register'>Join Now</a> <a class='btn' href='/online'>🟢 Online Now</a>"
    return render_template_string(BASE, content=html, dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")

@app.route("/online")
def online_page():
    users=fetch_all("SELECT * FROM users ORDER BY last_seen DESC")
    html="<h3>🟢 Online Now</h3>"; c=0
    for u in users:
        if is_online(str(u.get('last_seen'))):
            c+=1; html+=f"<div class='card'><b>{u['name']}</b> - {u.get('location')} <span class='online'>● ONLINE</span></div>"
    html+=f"<p>{c} online now</p>" if c else "<p>No one online now.</p>"
    return render_template_string(BASE, content=html, dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        try:
            name=request.form['name']; email=request.form['email']; pwd=generate_password_hash(request.form['password'])
            execute("INSERT INTO users (name,email,password,age,location,gender,bio,last_seen) VALUES (?,?,?,?,?,?,?,?)",
                    (name,email,pwd,request.form['age'],request.form['location'],request.form['gender'],request.form['bio'],datetime.now().isoformat()))
            return redirect("/login")
        except Exception as e:
            return render_template_string(BASE, content=f"<p>Error: {e}</p>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")
    return render_template_string(BASE, content="<h3>Register</h3><form method=post>Name:<input name=name required style='width:100%;padding:8px'><br><br>Email:<input name=email type=email required style='width:100%;padding:8px'><br><br>Password:<input name=password type=password required style='width:100%;padding:8px'><br><br>Age:<input name=age type=number required style='width:100%;padding:8px'><br><br>Gender:<select name=gender style='width:100%;padding:8px'><option>Male</option><option>Female</option></select><br><br>Location:<input name=location required style='width:100%;padding:8px'><br><br>Bio:<textarea name=bio style='width:100%;padding:8px'></textarea><br><br><button class=btn>Register</button></form>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=fetch_one("SELECT * FROM users WHERE email=?",(request.form['email'],))
        if u and check_password_hash(u['password'], request.form['password']):
            session['user_id']=u['id']; return redirect("/")
        return render_template_string(BASE, content="<p>Wrong login</p>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")
    return render_template_string(BASE, content="<h3>Login</h3><form method=post>Email:<input name=email type=email required style='width:100%;padding:8px'><br><br>Password:<input name=password type=password required style='width:100%;padding:8px'><br><br><button class=btn>Login</button></form>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")

@app.route("/logout")
def logout(): session.clear(); return redirect("/")
@app.route("/terms")
def terms(): return render_template_string(BASE, content="<h3>Terms</h3><div class=card><p>18+ only, Be respectful, No fake profiles, K50 non-refundable, Data saved permanently</p></div>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")
@app.route("/contact")
def contact(): return render_template_string(BASE, content="<h3>Contact</h3><div class=card><p>WhatsApp: 0979593755</p><p>zedmatch@co.zm</p><a class=btn href='https://wa.me/260979593755'>WhatsApp</a></div>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")
@app.route("/payment")
def payment(): return render_template_string(BASE, content="<h3>Premium K50</h3><div class=card><p>MTN *303# -> 0979593755</p><p>Airtel *778# -> 0979593755</p><a class=btn href='https://wa.me/260979593755?text=Paid Premium'>Send Proof</a></div>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")
@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method=="POST" and request.form['password']=="zedmatch2026":
        session['is_admin']=True; return redirect("/admin/dashboard")
    return render_template_string(BASE, content="<h3>Admin</h3><form method=post>Password:<input name=password type=password required style='width:100%;padding:8px'><br><br><button class=btn>Login</button><p>zedmatch2026</p></form>", dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")
@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get('is_admin'): return redirect("/admin")
    users=fetch_all("SELECT * FROM users ORDER BY id DESC")
    html=f"<h3>Admin - {len(users)} Members - {'PERMANENT DB ✅' if USE_POSTGRES else 'TEMP'}</h3>"
    for u in users:
        st="🟢 ONLINE" if is_online(str(u.get('last_seen'))) else "OFFLINE"
        html+=f"<div class=card><b>{u['name']}</b> {u['email']} - {st}<br><a href='/admin/delete/{u['id']}' onclick=\"return confirm('Delete {u['name']}?')\" style='color:red'>🗑️ DELETE PERMANENTLY</a></div>"
    return render_template_string(BASE, content=html, dbtype="PERMANENT POSTGRES ✅" if USE_POSTGRES else "TEMPORARY SQLITE")
@app.route("/admin/delete/<int:user_id>")
def admin_delete(user_id):
    if not session.get('is_admin'): return redirect("/admin")
    execute("DELETE FROM users WHERE id=?",(user_id,))
    return redirect("/admin/dashboard")
