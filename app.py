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
    except: USE_POSTGRES = False

app = Flask(__name__)
app.secret_key = "zedmatch-secret-2026-zambia-permanent"
SQLITE_DB = "/tmp/zedmatch.db"

def get_conn():
    if USE_POSTGRES: return __import__('psycopg2').connect(DATABASE_URL)
    else:
        conn = sqlite3.connect(SQLITE_DB); conn.row_factory = sqlite3.Row; return conn

def init_db():
    conn = get_conn(); cur = conn.cursor()
    base = """CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, age INTEGER, gender TEXT, location TEXT, bio TEXT, whatsapp TEXT, photo TEXT, last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP, is_premium INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""" if USE_POSTGRES else """CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, age INTEGER, gender TEXT, location TEXT, bio TEXT, whatsapp TEXT, photo TEXT, last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP, is_premium INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""
    cur.execute(base)
    for col in ["whatsapp TEXT", "photo TEXT"]:
        try: cur.execute(f"ALTER TABLE users ADD COLUMN {col}")
        except: pass
    conn.commit()
    try: conn.close()
    except: pass

init_db()

@app.before_request
def update_last_seen():
    if 'user_id' in session:
        try:
            conn = get_conn(); cur = conn.cursor(); now = datetime.now().isoformat()
            if USE_POSTGRES: cur.execute("UPDATE users SET last_seen = %s WHERE id = %s", (now, session['user_id']))
            else: cur.execute("UPDATE users SET last_seen = ? WHERE id = ?", (now, session['user_id']))
            conn.commit(); conn.close()
        except: pass

def is_online(s):
    if not s: return False
    try: return datetime.now() - datetime.fromisoformat(str(s).split('.')[0]) < timedelta(minutes=5)
    except: return False

def fetch_all(query, params=()):
    conn=get_conn(); cur=conn.cursor()
    if USE_POSTGRES:
        cur.execute(query.replace("?", "%s"), params); cols=[d[0] for d in cur.description]; rows=[dict(zip(cols,r)) for r in cur.fetchall()]
    else: cur.execute(query, params); rows=[dict(r) for r in cur.fetchall()]
    conn.close(); return rows

def fetch_one(query, params=()):
    conn=get_conn(); cur=conn.cursor()
    if USE_POSTGRES:
        cur.execute(query.replace("?", "%s"), params); row=cur.fetchone()
        if not row: conn.close(); return None
        cols=[d[0] for d in cur.description]; result=dict(zip(cols,row))
    else: cur.execute(query, params); r=cur.fetchone(); result=dict(r) if r else None
    conn.close(); return result

def execute(query, params=()):
    conn=get_conn(); cur=conn.cursor(); cur.execute(query.replace("?", "%s") if USE_POSTGRES else query, params); conn.commit(); conn.close()

BASE = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{font-family:Arial;background:#fff0f5;margin:0} header{background:#e91e63;color:white;padding:15px;text-align:center}
.card{background:white;margin:10px;padding:15px;border-radius:12px;box-shadow:0 2px 8px #ccc;display:flex;gap:12px;align-items:center}
.card img{width:70px;height:70px;border-radius:50%;object-fit:cover;background:#eee}
.btn{background:#e91e63;color:white;padding:10px 15px;border:none;border-radius:20px;cursor:pointer;text-decoration:none;display:inline-block;margin:3px}
.btn-wa{background:#25D366} .online{color:green;font-weight:bold} .offline{color:gray} nav a{margin:0 7px;color:white;text-decoration:none;font-size:15px}
.badge{background:gold;color:black;padding:2px 6px;border-radius:10px;font-size:11px} .info{flex:1}
.terms h2{color:#e91e63;margin-top:20px} .terms{line-height:1.6}</style></head><body>
<header><h2>❤️ ZedMatch Zambia 🇿🇲</h2><nav><a href="/">Home</a> <a href="/online">Online</a> <a href="/terms">Terms</a> <a href="/contact">Contact</a> <a href="/payment">Payment</a> <a href="/admin">Admin</a>
{% if session.user_id %}<a href="/logout">Logout</a>{% else %}<a href="/login">Login</a>{% endif %}</nav></header>
<div style="padding:15px">{{content|safe}}</div>
<footer style="text-align:center;padding:20px;background:#333;color:white">WhatsApp: 0979593755 | support@zedmatch.co.zm<br>© 2026 ZedMatch Zambia - Find Your Love</footer></body></html>"""

@app.route("/")
def home():
    users=fetch_all("SELECT * FROM users ORDER BY last_seen DESC LIMIT 30")
    html="<h3>Find Love in Zambia 🇿🇲</h3><p>Divorced • Single Parents • Widowed • HIV+ Supportive • Christian • Interracial</p>"
    for u in users:
        s='<span class="online">● Online Now</span>' if is_online(str(u.get('last_seen'))) else '<span class="offline">● Offline</span>'
        prem='<span class=badge>⭐ Premium</span>' if u.get('is_premium') else ''
        photo = u.get('photo') or f"https://ui-avatars.com/api/?name={u['name']}&background=e91e63&color=fff"
        wa = u.get('whatsapp','')
        wa_btn = f"<a class='btn btn-wa' href='https://wa.me/{wa}?text=Hi {u['name']}, I saw you on ZedMatch! ❤️' target='_blank'>💬 WhatsApp</a>" if wa else ""
        html+=f"<div class='card'><img src='{photo}'><div class='info'><b>{u['name']}</b> {prem} ({u.get('age')}) - {u.get('location')}<br>{s}<br><small>{u.get('bio') or ''}</small><br>{wa_btn}</div></div>"
    html+="<br><a class='btn' href='/register'>Join Now Free</a> <a class='btn' href='/online'>🟢 Who's Online</a>"
    return render_template_string(BASE, content=html)

@app.route("/online")
def online_page():
    users=fetch_all("SELECT * FROM users ORDER BY last_seen DESC")
    html="<h3>🟢 Online Now</h3>"; c=0
    for u in users:
        if is_online(str(u.get('last_seen'))):
            c+=1; photo = u.get('photo') or f"https://ui-avatars.com/api/?name={u['name']}&background=e91e63&color=fff"
            wa = u.get('whatsapp','')
            wa_btn = f"<a class='btn btn-wa' href='https://wa.me/{wa}?text=Hi {u['name']}! Saw you online on ZedMatch ❤️' target='_blank'>💬 Chat</a>" if wa else ""
            html+=f"<div class='card'><img src='{photo}'><div class='info'><b>{u['name']}</b> - {u.get('location')} <span class='online'>● ONLINE</span><br>{wa_btn}</div></div>"
    html+=f"<p><b>{c} online now</b></p>" if c else "<p>No one online now.</p>"
    return render_template_string(BASE, content=html)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        try:
            name=request.form['name']; email=request.form['email']; pwd=generate_password_hash(request.form['password'])
            execute("INSERT INTO users (name,email,password,age,location,gender,bio,whatsapp,photo,last_seen) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (name,email,pwd,request.form['age'],request.form['location'],request.form['gender'],request.form['bio'],request.form['whatsapp'],request.form['photo'],datetime.now().isoformat()))
            return redirect("/login")
        except Exception as e: return render_template_string(BASE, content=f"<p style='color:red'>Error: {e}</p><a href='/register'>Try Again</a>")
    return render_template_string(BASE, content="""
    <h3>Join ZedMatch Free ❤️</h3><form method=post>
    Name:<input name=name required style='width:100%;padding:10px;border-radius:8px;border:1px solid #ccc'><br><br>
    Email:<input name=email type=email required style='width:100%;padding:10px;border-radius:8px;border:1px solid #ccc'><br><br>
    Password:<input name=password type=password required style='width:100%;padding:10px;border-radius:8px;border:1px solid #ccc'><br><br>
    Age:<input name=age type=number min=18 required style='width:100%;padding:10px;border-radius:8px;border:1px solid #ccc'><br><br>
    Gender:<select name=gender style='width:100%;padding:10px;border-radius:8px'><option>Male</option><option>Female</option></select><br><br>
    Location:<input name=location required style='width:100%;padding:10px;border-radius:8px;border:1px solid #ccc'><br><br>
    WhatsApp (26097...):<input name=whatsapp placeholder='260979593755' required style='width:100%;padding:10px;border-radius:8px;border:1px solid #ccc'><br><br>
    Photo URL (optional):<input name=photo placeholder='https://... or leave blank' style='width:100%;padding:10px;border-radius:8px;border:1px solid #ccc'><br><br>
    Bio:<textarea name=bio placeholder='I am looking for...' style='width:100%;padding:10px;border-radius:8px'></textarea><br><br>
    <button class=btn style='width:100%;padding:12px'>Create Account - 18+ Only</button></form>""")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=fetch_one("SELECT * FROM users WHERE email=?",(request.form['email'],))
        if u and check_password_hash(u['password'], request.form['password']):
            session['user_id']=u['id']; return redirect("/")
        return render_template_string(BASE, content="<p style='color:red'>Wrong login</p><a href='/login' class=btn>Try Again</a>")
    return render_template_string(BASE, content="<h3>Login</h3><form method=post>Email:<input name=email type=email required style='width:100%;padding:10px;border-radius:8px'><br><br>Password:<input name=password type=password required style='width:100%;padding:10px;border-radius:8px'><br><br><button class=btn style='width:100%'>Login</button></form>")

@app.route("/logout")
def logout(): session.clear(); return redirect("/")

@app.route("/terms")
def terms():
    terms_html = """
    <div class='card terms'><div class='info'>
    <h1>ZedMatch - Terms & Conditions</h1>
    <p><b>Last Updated: 29 Nov 2026</b></p>

    <h2>1. Acceptance</h2>
    <p>By using ZedMatch (www.zedmatch.co.zm), you agree to these Terms. You must be 18 years or older.</p>

    <h2>2. Eligibility - 18+ Only</h2>
    <p>ZedMatch is strictly for adults 18+. No minors allowed. We verify age on signup.</p>

    <h2>3. Our Services</h2>
    <p>ZedMatch provides dating matchmaking for: Divorced, Single Parents, Widowed, HIV+ Supportive Dating, Interracial, Christian, and Casual Dating (Hook Up) for consenting adults.</p>

    <h2>4. User Conduct</h2>
    <ul>
    <li>No fake profiles, no scams</li>
    <li>No nude photos in public profile (private chat allowed for consenting adults)</li>
    <li>No harassment, no hate speech</li>
    <li>Be respectful - especially in HIV+, Widowed, Single Parent categories</li>
    <li>Hook Up category is for consenting adults only - no coercion</li>
    </ul>

    <h2>5. Payments & Subscriptions</h2>
    <ul>
    <li>Payments via MTN Money, Airtel Money, Zamtel Kwacha via our gateway partners (cGrate/NexaPay/Flutterwave)</li>
    <li>Fee: K20 Basic, K50 Premium</li>
    <li>All fees in Zambian Kwacha (ZMW)</li>
    <li>No refunds after 24 hours, but you can cancel anytime</li>
    <li>Mobile Money has no auto-debit - you approve each payment manually</li>
    </ul>

    <h2>6. Privacy</h2>
    <p>Your profile is public to members. Private chats are private. We do NOT sell your data. We do NOT disclose your HIV status. You control what you share.</p>

    <h2>7. Safety Disclaimer</h2>
    <p>ZedMatch is a platform to meet people. Meet in public places. Tell a friend. We verify profiles but cannot guarantee identity. Use common sense. ZedMatch is not responsible for offline meetings.</p>

    <h2>8. Termination</h2>
    <p>We can ban you for: underage, scams, harassment, fake HIV status to deceive others.</p>

    <h2>9. Zambian Law</h2>
    <p>Governed by laws of Zambia. Disputes resolved in Lusaka.</p>

    <h2>10. Contact</h2>
    <p>Email: support@zedmatch.co.zm | WhatsApp: +260979593755 | zedmatch.co.zm</p>
    </div></div>
    """
    return render_template_string(BASE, content=terms_html)

@app.route("/contact")
def contact(): return render_template_string(BASE, content="<h3>Contact Us</h3><div class=card><div class=info><p>WhatsApp: 0979593755</p><p>Email: support@zedmatch.co.zm</p><a class='btn btn-wa' href='https://wa.me/260979593755'>💬 Chat on WhatsApp</a></div></div>")
@app.route("/payment")
def payment(): return render_template_string(BASE, content="<h3>Premium K50/month ⭐</h3><div class=card><div class=info><p>K20 Basic / K50 Premium - in ZMW</p><p>MTN Money: *303# -> 0979593755</p><p>Airtel Money: *778# -> 0979593755</p><p>Manual approval - No auto-debit - Cancel anytime</p><a class='btn btn-wa' href='https://wa.me/260979593755?text=Hi, I paid Premium for ZedMatch'>Send Proof on WhatsApp</a></div></div>")
@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method=="POST" and request.form['password']=="zedmatch2026":
        session['is_admin']=True; return redirect("/admin/dashboard")
    return render_template_string(BASE, content="<h3>Admin Login</h3><form method=post>Password:<input name=password type=password required style='width:100%;padding:10px'><br><br><button class=btn>Login</button></form>")
@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get('is_admin'): return redirect("/admin")
    users=fetch_all("SELECT * FROM users ORDER BY id DESC")
    html=f"<h3>Admin - {len(users)} Members (Permanent)</h3>"
    for u in users:
        st="🟢 ONLINE" if is_online(str(u.get('last_seen'))) else "OFFLINE"
        html+=f"<div class=card><div class=info><b>{u['name']}</b> {u['email']} | {u.get('whatsapp')} | {st}<br><a href='/admin/delete/{u['id']}' onclick=\"return confirm('Delete?')\" style='color:red'>🗑️ DELETE</a></div></div>"
    return render_template_string(BASE, content=html)
@app.route("/admin/delete/<int:user_id>")
def admin_delete(user_id):
    if not session.get('is_admin'): return redirect("/admin")
    execute("DELETE FROM users WHERE id=?",(user_id,)); return redirect("/admin/dashboard")
