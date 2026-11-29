import os
from flask import Flask, render_template_string, request, redirect, session, url_for
from datetime import datetime, timedelta
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "zedmatch-secret-2026-zambia"
DB = "zedmatch.db"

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
        conn = get_db()
        conn.execute("UPDATE users SET last_seen = ? WHERE id = ?", (datetime.now(), session['user_id']))
        conn.commit()
        conn.close()

def is_online(last_seen_str):
    try:
        if not last_seen_str: return False
        last = datetime.fromisoformat(last_seen_str) if 'T' in str(last_seen_str) else datetime.strptime(str(last_seen_str).split('.')[0], "%Y-%m-%d %H:%M:%S")
    except:
        try:
            last = datetime.strptime(str(last_seen_str).split('.')[0], "%Y-%m-%d %H:%M:%S")
        except:
            return False
    return datetime.now() - last < timedelta(minutes=5)

BASE_HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:Arial;background:#fff0f5;margin:0;padding:0}
header{background:#e91e63;color:white;padding:15px;text-align:center}
a{color:#e91e63;text-decoration:none}
.card{background:white;margin:10px;padding:15px;border-radius:10px;box-shadow:0 2px 5px #ccc}
.btn{background:#e91e63;color:white;padding:10px 15px;border:none;border-radius:5px;cursor:pointer}
.online{color:green;font-weight:bold} .offline{color:gray}
nav a{margin:0 10px;color:white}
</style></head><body>
<header>
<h2>❤️ ZedMatch Zambia</h2>
<nav>
<a href="/">Home</a>
<a href="/online">Online Now</a>
<a href="/terms">Terms</a>
<a href="/contact">Contact</a>
<a href="/payment">Payment</a>
<a href="/admin">Admin</a>
{% if session.user_id %}<a href="/logout">Logout</a>{% else %}<a href="/login">Login</a>{% endif %}
</nav>
</header>
<div style="padding:15px">
{{content|safe}}
</div>
<footer style="text-align:center;padding:20px;background:#333;color:white">
WhatsApp: 0979593755 | Email: zedmatch@co.zm<br>© 2026 ZedMatch Zambia
</footer>
</body></html>
"""

@app.route("/")
def home():
    conn = get_db()
    users = conn.execute("SELECT * FROM users ORDER BY last_seen DESC LIMIT 20").fetchall()
    conn.close()
    html = "<h3>Find Love in Zambia 🇿🇲</h3>"
    for u in users:
        online = is_online(str(u['last_seen']))
        status = '<span class="online">● Online Now</span>' if online else '<span class="offline">● Offline</span>'
        html += f"<div class='card'><b>{u['name']}</b> ({u['age']}) - {u['location']}<br>{status}<br>{u['bio'] or ''}</div>"
    html += "<br><a class='btn' href='/register'>Join Now</a> <a class='btn' href='/online'>See Who is Online</a>"
    return render_template_string(BASE_HTML, content=html)

@app.route("/online")
def online_page():
    conn = get_db()
    users = conn.execute("SELECT * FROM users ORDER BY last_seen DESC").fetchall()
    conn.close()
    html = "<h3>🟢 Members Online Now</h3>"
    count=0
    for u in users:
        if is_online(str(u['last_seen'])):
            count+=1
            html += f"<div class='card'><b>{u['name']}</b> - {u['location']} <span class='online'>● ONLINE</span><br>Last seen: Just now</div>"
    if count==0:
        html += "<p>No one online now. Be the first!</p>"
    else:
        html += f"<p>{count} members online</p>"
    return render_template_string(BASE_HTML, content=html)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form['name']; email=request.form['email']; pwd=generate_password_hash(request.form['password'])
        age=request.form['age']; location=request.form['location']; gender=request.form['gender']; bio=request.form['bio']
        try:
            conn=get_db()
            conn.execute("INSERT INTO users (name,email,password,age,location,gender,bio,last_seen) VALUES (?,?,?,?,?,?,?,?)",
                         (name,email,pwd,age,location,gender,bio,datetime.now()))
            conn.commit(); conn.close()
            return redirect("/login")
        except Exception as e:
            return render_template_string(BASE_HTML, content=f"<p>Error: {e}</p><a href='/register'>Try again</a>")
    html="""
    <h3>Register - ZedMatch</h3>
    <form method="post">
    Name: <input name="name" required style="width:100%;padding:8px"><br><br>
    Email: <input name="email" type="email" required style="width:100%;padding:8px"><br><br>
    Password: <input name="password" type="password" required style="width:100%;padding:8px"><br><br>
    Age: <input name="age" type="number" required style="width:100%;padding:8px"><br><br>
    Gender: <select name="gender" style="width:100%;padding:8px"><option>Male</option><option>Female</option></select><br><br>
    Location: <input name="location" placeholder="Lusaka, Ndola..." required style="width:100%;padding:8px"><br><br>
    Bio: <textarea name="bio" style="width:100%;padding:8px"></textarea><br><br>
    <button class="btn">Register</button>
    </form>
    """
    return render_template_string(BASE_HTML, content=html)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form['email']; pwd=request.form['password']
        conn=get_db()
        u=conn.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
        conn.close()
        if u and check_password_hash(u['password'], pwd):
            session['user_id']=u['id']; session['user_name']=u['name']
            return redirect("/")
        return render_template_string(BASE_HTML, content="<p>Wrong login</p><a href='/login'>Try again</a>")
    html="""
    <h3>Login</h3>
    <form method="post">
    Email: <input name="email" type="email" required style="width:100%;padding:8px"><br><br>
    Password: <input name="password" type="password" required style="width:100%;padding:8px"><br><br>
    <button class="btn">Login</button>
    </form>
    """
    return render_template_string(BASE_HTML, content=html)

@app.route("/logout")
def logout():
    session.clear(); return redirect("/")

@app.route("/terms")
def terms():
    html="""
    <h3>Terms & Conditions - ZedMatch Zambia</h3>
    <div class="card">
    <p>1. You must be 18+ to join.</p>
    <p>2. Be respectful to other members.</p>
    <p>3. No fake profiles - admin can delete.</p>
    <p>4. Payments for Premium are non-refundable.</p>
    <p>5. Your data is saved securely.</p>
    <p>6. Contact: 0979593755 / zedmatch@co.zm</p>
    <p>7. ZedMatch is for serious relationships in Zambia.</p>
    </div>
    """
    return render_template_string(BASE_HTML, content=html)

@app.route("/contact")
def contact():
    html="""
    <h3>Contact Us</h3>
    <div class="card">
    <p><b>WhatsApp:</b> 0979593755</p>
    <p><b>Email:</b> zedmatch@co.zm</p>
    <p><b>Location:</b> Lusaka, Zambia</p>
    <p>We reply within 24 hours!</p>
    <a class="btn" href="https://wa.me/260979593755">Chat on WhatsApp</a>
    </div>
    """
    return render_template_string(BASE_HTML, content=html)

@app.route("/payment")
def payment():
    html="""
    <h3>Payment Options - Become Premium</h3>
    <div class="card">
    <h4>Premium Benefits:</h4>
    <p>✓ See who likes you<br>✓ Chat unlimited<br>✓ Show as Online first<br>✓ Verified badge</p>
    <h4>MTN Mobile Money:</h4>
    <p>Dial *303# -> Send to 0979593755<br>Amount: K50/month</p>
    <h4>Airtel Money:</h4>
    <p>Dial *778# -> Send to 0979593755<br>Amount: K50/month</p>
    <p>After payment, WhatsApp proof to 0979593755</p>
    <a class="btn" href="https://wa.me/260979593755?text=I%20paid%20for%20ZedMatch%20Premium">Send Payment Proof</a>
    </div>
    """
    return render_template_string(BASE_HTML, content=html)

@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method=="POST":
        if request.form['password']=="zedmatch2026":
            session['is_admin']=True
            return redirect("/admin/dashboard")
        return render_template_string(BASE_HTML, content="<p>Wrong admin password</p>")
    html="""
    <h3>Admin Login</h3>
    <form method="post">
    Password: <input name="password" type="password" required style="width:100%;padding:8px"><br><br>
    <button class="btn">Login as Admin</button>
    <p>Default: zedmatch2026</p>
    </form>
    """
    return render_template_string(BASE_HTML, content=html)

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get('is_admin'):
        return redirect("/admin")
    conn=get_db()
    users=conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
    conn.close()
    html=f"<h3>Admin Dashboard - {len(users)} Members</h3>"
    for u in users:
        online = is_online(str(u['last_seen']))
        status = "ONLINE" if online else "OFFLINE"
        html+=f"<div class='card'><b>{u['name']}</b> ({u['email']}) - {u['location']} - {status}<br>Last: {u['last_seen']}<br><a href='/admin/delete/{u['id']}' onclick=\"return confirm('DELETE {u['name']} permanently?')\" style='color:red'>🗑️ Permanently Delete</a></div>"
    return render_template_string(BASE_HTML, content=html)

@app.route("/admin/delete/<int:user_id>")
def admin_delete(user_id):
    if not session.get('is_admin'):
        return redirect("/admin")
    conn=get_db()
    conn.execute("DELETE FROM users WHERE id=?",(user_id,))
    conn.commit(); conn.close()
    return redirect("/admin/dashboard")

if __name__=="__main__":
    app.run(debug=True)
