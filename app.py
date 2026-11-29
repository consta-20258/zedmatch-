import os
from flask import Flask, render_template_string, request, redirect, session
from datetime import datetime, timedelta
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "zedmatch-secret-2026-zambia"
DB = "/tmp/zedmatch.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        age INTEGER,
        gender TEXT,
        location TEXT,
        bio TEXT,
        last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_premium INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()
    conn.close()

init_db()

@app.before_request
def update_last_seen():
    if 'user_id' in session:
        try:
            conn = get_db()
            conn.execute("UPDATE users SET last_seen = ? WHERE id = ?", (datetime.now().isoformat(), session['user_id']))
            conn.commit()
            conn.close()
        except: pass

def is_online(last_seen_str):
    if not last_seen_str: return False
    try:
        last = datetime.fromisoformat(str(last_seen_str).split('.')[0])
        return datetime.now() - last < timedelta(minutes=5)
    except:
        return False

BASE = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:Arial;background:#fff0f5;margin:0} header{background:#e91e63;color:white;padding:15px;text-align:center}
.card{background:white;margin:10px;padding:15px;border-radius:10px;box-shadow:0 2px 5px #ccc}
.btn{background:#e91e63;color:white;padding:10px 15px;border:none;border-radius:5px;cursor:pointer;text-decoration:none;display:inline-block}
.online{color:green;font-weight:bold} .offline{color:gray} nav a{margin:0 8px;color:white;text-decoration:none}
</style></head><body>
<header><h2>❤️ ZedMatch Zambia</h2>
<nav><a href="/">Home</a> <a href="/online">Online</a> <a href="/terms">Terms</a> <a href="/contact">Contact</a> <a href="/payment">Payment</a> <a href="/admin">Admin</a>
{% if session.user_id %}<a href="/logout">Logout</a>{% else %}<a href="/login">Login</a>{% endif %}
</nav></header><div style="padding:15px">{{content|safe}}</div>
<footer style="text-align:center;padding:20px;background:#333;color:white">WhatsApp: 0979593755 | zedmatch@co.zm<br>© 2026 ZedMatch</footer></body></html>
"""

@app.route("/")
def home():
    conn=get_db(); users=conn.execute("SELECT * FROM users ORDER BY last_seen DESC LIMIT 20").fetchall(); conn.close()
    html="<h3>Find Love in Zambia 🇿🇲</h3>"
    for u in users:
        s='<span class="online">● Online Now</span>' if is_online(str(u['last_seen'])) else '<span class="offline">● Offline</span>'
        html+=f"<div class='card'><b>{u['name']}</b> ({u['age']}) - {u['location']}<br>{s}<br>{u['bio'] or ''}</div>"
    html+="<br><a class='btn' href='/register'>Join Now</a> <a class='btn' href='/online'>See Online</a>"
    return render_template_string(BASE, content=html)

@app.route("/online")
def online_page():
    conn=get_db(); users=conn.execute("SELECT * FROM users ORDER BY last_seen DESC").fetchall(); conn.close()
    html="<h3>🟢 Online Now</h3>"; c=0
    for u in users:
        if is_online(str(u['last_seen'])):
            c+=1; html+=f"<div class='card'><b>{u['name']}</b> - {u['location']} <span class='online'>● ONLINE</span></div>"
    if c==0: html+="<p>No one online now.</p>"
    else: html+=f"<p>{c} online</p>"
    return render_template_string(BASE, content=html)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        try:
            name=request.form['name']; email=request.form['email']; pwd=generate_password_hash(request.form['password'])
            age=request.form['age']; location=request.form['location']; gender=request.form['gender']; bio=request.form['bio']
            conn=get_db()
            conn.execute("INSERT INTO users (name,email,password,age,location,gender,bio,last_seen) VALUES (?,?,?,?,?,?,?,?)",(name,email,pwd,age,location,gender,bio,datetime.now().isoformat()))
            conn.commit(); conn.close()
            return redirect("/login")
        except Exception as e:
            return render_template_string(BASE, content=f"<p>Error: {e}</p><a href='/register'>Try again</a>")
    return render_template_string(BASE, content="""
    <h3>Register</h3><form method="post">
    Name:<input name="name" required style="width:100%;padding:8px"><br><br>
    Email:<input name="email" type="email" required style="width:100%;padding:8px"><br><br>
    Password:<input name="password" type="password" required style="width:100%;padding:8px"><br><br>
    Age:<input name="age" type="number" required style="width:100%;padding:8px"><br><br>
    Gender:<select name="gender" style="width:100%;padding:8px"><option>Male</option><option>Female</option></select><br><br>
    Location:<input name="location" required style="width:100%;padding:8px"><br><br>
    Bio:<textarea name="bio" style="width:100%;padding:8px"></textarea><br><br>
    <button class="btn">Register</button></form>
    """)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        conn=get_db(); u=conn.execute("SELECT * FROM users WHERE email=?",(request.form['email'],)).fetchone(); conn.close()
        if u and check_password_hash(u['password'], request.form['password']):
            session['user_id']=u['id']; return redirect("/")
        return render_template_string(BASE, content="<p>Wrong login</p>")
    return render_template_string(BASE, content="<h3>Login</h3><form method=post>Email:<input name=email type=email required style='width:100%;padding:8px'><br><br>Password:<input name=password type=password required style='width:100%;padding:8px'><br><br><button class=btn>Login</button></form>")

@app.route("/logout")
def logout(): session.clear(); return redirect("/")

@app.route("/terms")
def terms(): return render_template_string(BASE, content="<h3>Terms</h3><div class=card><p>1. 18+ only</p><p>2. Be respectful</p><p>3. No fake profiles - admin can delete</p><p>4. K50 Premium non-refundable</p><p>5. Contact: 0979593755</p></div>")

@app.route("/contact")
def contact(): return render_template_string(BASE, content="<h3>Contact</h3><div class=card><p>WhatsApp: 0979593755</p><p>Email: zedmatch@co.zm</p><p>Lusaka, Zambia</p><a class=btn href='https://wa.me/260979593755'>WhatsApp Us</a></div>")

@app.route("/payment")
def payment(): return render_template_string(BASE, content="<h3>Payment - Premium K50</h3><div class=card><p><b>MTN:</b> *303# -> 0979593755</p><p><b>Airtel:</b> *778# -> 0979593755</p><p>After pay, WhatsApp proof to 0979593755</p><a class=btn href='https://wa.me/260979593755?text=Paid%20Premium'>Send Proof</a></div>")

@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method=="POST" and request.form['password']=="zedmatch2026":
        session['is_admin']=True; return redirect("/admin/dashboard")
    return render_template_string(BASE, content="<h3>Admin Login</h3><form method=post>Password:<input name=password type=password required style='width:100%;padding:8px'><br><br><button class=btn>Login</button><p>Default: zedmatch2026</p></form>")

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get('is_admin'): return redirect("/admin")
    conn=get_db(); users=conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall(); conn.close()
    html=f"<h3>Admin - {len(users)} Members</h3>"
    for u in users:
        st="ONLINE" if is_online(str(u['last_seen'])) else "OFFLINE"
        html+=f"<div class=card><b>{u['name']}</b> {u['email']} - {u['location']} - {st}<br><a href='/admin/delete/{u['id']}' onclick=\"return confirm('Delete?')\" style='color:red'>🗑️ Delete Permanently</a></div>"
    return render_template_string(BASE, content=html)

@app.route("/admin/delete/<int:user_id>")
def admin_delete(user_id):
    if not session.get('is_admin'): return redirect("/admin")
    conn=get_db(); conn.execute("DELETE FROM users WHERE id=?",(user_id,)); conn.commit(); conn.close()
    return redirect("/admin/dashboard")

if __name__=="__main__":
    app.run(debug=True)
