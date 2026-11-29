import os, sqlite3, uuid
from flask import Flask, request, redirect, render_template_string, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "zedmatch-v8-final-admin")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", BASE_DIR)
UPLOAD = os.path.join(DATA_DIR, "uploads")
os.makedirs(UPLOAD, exist_ok=True)
DB = os.path.join(DATA_DIR, "zedmatch.db")
# online tracking
ADMIN_EMAIL = "silavwecosta2@gmail.com"  # CHANGE TO YOUR EMAIL!

def get_db():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    db.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER, gender TEXT, province TEXT, city TEXT, tribe TEXT, looking_for TEXT, bio TEXT, photo TEXT, email TEXT UNIQUE, password TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS likes (id INTEGER PRIMARY KEY, liker INTEGER, liked INTEGER, UNIQUE(liker, liked))')
    db.execute('CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, sender INTEGER, receiver INTEGER, text TEXT, time TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
    db.execute('CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER, method TEXT, trans_id TEXT, status TEXT, expiry TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
    db.commit()
init_db()

def current_user():
    if 'user_id' not in session: return None
    return get_db().execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()

def is_premium(user_id):
    db = get_db()
    pay = db.execute("SELECT * FROM payments WHERE user_id=? AND status='paid' AND expiry > datetime('now') ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    return pay is not None

def premium_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = current_user()
        if not user: return redirect("/login")
        if not is_premium(user['id']): return redirect("/pay")
        return f(*args, **kwargs)
    return decorated

def is_admin():
    user = current_user()
    if not user: return False
    return user['email'] == ADMIN_EMAIL

@app.route("/uploads/<f>")
def up(f): return send_from_directory(UPLOAD, f)

@app.route("/")
def home():
    user = current_user()
    if not user: return redirect("/register")
    db = get_db()
    cat = request.args.get("cat", "")
    city_filter = request.args.get("city", "")
    query = "SELECT * FROM users WHERE id != ? AND id NOT IN (SELECT liked FROM likes WHERE liker=?)"
    params = [user['id'], user['id']]
    if cat:
        query += " AND looking_for=?"
        params.append(cat)
    if city_filter:
        query += " AND city LIKE ?"
        params.append(f"%{city_filter}%")
    query += " ORDER BY RANDOM() LIMIT 30"
    people = db.execute(query, params).fetchall()
    return render_template_string("""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{margin:0;padding:0;box-sizing:border-box} body{background:#0f0f0f;color:white;font-family:Arial}
.header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:12px;text-align:center;position:sticky;top:0;z-index:10}
.logo{font-size:26px;font-weight:900} .nav{display:flex;gap:6px;padding:10px;background:#1a1a1a;justify-content:center;flex-wrap:wrap}
.nav a{background:#2a2a2a;color:white;padding:7px 12px;border-radius:20px;text-decoration:none;font-size:12px}
.catbar{display:flex;gap:6px;padding:8px;background:#121212;overflow:auto;white-space:nowrap}
.catbar a{background:#222;color:#FF99AA;padding:6px 12px;border-radius:15px;text-decoration:none;font-size:11px;border:1px solid #333}
.catbar a.active{background:#FF0066;color:white}
.citybar{display:flex;gap:6px;padding:6px;background:#0a0a0a;justify-content:center;align-items:center}
.citybar input{padding:6px 10px;background:#222;border:none;border-radius:15px;color:white;font-size:12px;width:180px}
.citybar button{padding:6px 12px;background:#FF0066;border:none;border-radius:15px;color:white;font-size:12px}
.card{background:#1e1e1e;margin:12px auto;border-radius:15px;overflow:hidden;max-width:400px;border:1px solid #2a2a2a}
.card img{width:100%;height:420px;object-fit:cover} .info{padding:13px}
.name{font-size:20px;font-weight:bold} .badge{display:inline-block;background:#FF0066;padding:3px 8px;border-radius:10px;font-size:10px;margin:4px 0}
.meta{color:#aaa;font-size:12px;margin:4px 0} .bio{margin:8px 0;color:#ddd;font-size:13px}
.btn{flex:1;padding:11px;border:none;border-radius:25px;font-weight:bold;font-size:14px;cursor:pointer}
.pass{background:#333;color:white} .like{background:linear-gradient(90deg,#FF0066,#FF4D00);color:white}
</style></head><body>
<div class="header"><div class="logo">ZEDMATCH</div><div style="font-size:10px">ZAMBIA #1 - FREE TO BROWSE - 20 ZMW TO CHAT</div></div>
<div class="nav"><a href="/">Discover</a><a href="/matches">Matches</a><a href="/pay">Unlock (20 ZMW)</a><a href="/profile">Me</a>{% if user['email']==admin_email %}<a href="/admin" style="background:#FF0066">ADMIN</a>{% endif %}<a href="/logout">Exit</a></div>
<div class="catbar">
<a href="/" class="{{'active' if not cat and not city else ''}}">All</a>
<a href="/?cat=Divorced Looking For Love">Divorced</a>
<a href="/?cat=HIV Positive Match">HIV+ Match</a>
<a href="/?cat=Inter racial Match">Interracial</a>
<a href="/?cat=One Time Hook Up">Hook Up</a>
<a href="/?cat=Christian Fellow Christian">Christian</a>
<a href="/?cat=Single Parent Looking For Love">Single Parent</a>
<a href="/?cat=Widowed Looking For Love">Widowed</a>
</div>
<div class="citybar">
<form method="get" style="display:flex;gap:6px">
<input type="text" name="city" placeholder="Search City e.g. Luanshya" value="{{city}}">
<button>Search</button>
{% if city %}<a href="/" style="background:#333;color:white;padding:6px 12px;border-radius:15px;text-decoration:none;font-size:12px">Clear</a>{% endif %}
</form>
</div>
{% for p in people %}
<div class="card">
<img src="/uploads/{{p['photo']}}" onerror="this.src='https://via.placeholder.com/400'">
<div class="info">
<div class="name">{{p['name']}}, {{p['age']}}</div>
<div class="badge">{{p['looking_for']}}</div>
<div class="meta"> {{p['city']}}, {{p['province']}} - {{p['tribe']}}</div>
<div class="bio">{{p['bio']}}</div>
<form method="post" action="/like" style="display:flex;gap:10px">
<input type="hidden" name="id" value="{{p['id']}}">
<button name="action" value="pass" class="btn pass">PASS</button>
<button name="action" value="like" class="btn like">LIKE</button>
</form>
</div></div>
{% else %}
<div style="text-align:center;padding:50px;color:#aaa">No profiles in {{city}} {{cat}}<br>Try different!<br><a href="/" style="color:#FF0066">Show All</a></div>
{% endfor %}
</body></html>
""", people=people, cat=cat, city=city_filter, user=user, admin_email=ADMIN_EMAIL)

@app.route("/like", methods=["POST"])
def like():
    user = current_user()
    pid = int(request.form['id'])
    if request.form['action'] == "like":
        db = get_db()
        try: db.execute("INSERT INTO likes (liker, liked) VALUES (?,?)", (user['id'], pid)); db.commit()
        except: pass
        if db.execute("SELECT * FROM likes WHERE liker=? AND liked=?", (pid, user['id'])).fetchone():
            return "<h1 style='text-align:center;margin-top:80px;color:white;font-family:Arial'>IT'S A MATCH!<br><br><a href='/matches' style='background:#FF0066;color:white;padding:12px 25px;border-radius:25px;text-decoration:none'>Chat Now (20 ZMW)</a></h1>"
    return redirect(request.referrer or "/")

@app.route("/matches")
@premium_required
def matches():
    user = current_user()
    db = get_db()
    my_likes = db.execute("SELECT liked FROM likes WHERE liker=?", (user['id'],)).fetchall()
    matched = []
    for l in my_likes:
        mid = l['liked']
        if db.execute("SELECT * FROM likes WHERE liker=? AND liked=?", (mid, user['id'])).fetchone():
            matched.append(db.execute("SELECT * FROM users WHERE id=?", (mid,)).fetchone())
    return render_template_string("""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial} .header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px;text-align:center}
.nav{display:flex;gap:8px;padding:10px;background:#1a1a1a;justify-content:center} .nav a{background:#2a2a2a;color:white;padding:8px 18px;border-radius:20px;text-decoration:none}
</style></head><body>
<div class="header">MATCHES - PREMIUM</div><div class="nav"><a href="/">Discover</a><a href="/matches">Matches</a><a href="/profile">Me</a></div>
<div style="max-width:500px;margin:auto">
{% for p in matched %}
<div style="display:flex;align-items:center;background:#1e1e1e;margin:10px;padding:10px;border-radius:10px;position:relative">
{% if p['last_seen'] %}
<span style="position:absolute;top:5px;right:8px;font-size:11px;background:#0a0;padding:2px 6px;border-radius:10px">🟢</span>
{% endif %}
<img src="/uploads/{{p['photo']}}" style="width:60px;height:60px;border-radius:50%;object-fit:cover">
<div style="margin-left:12px;flex:1"><b>{{p['name']}}, {{p['age']}}</b><br><small>{{p['looking_for']}}</small><br><small>{{p['city']}}, {{p['province']}}</small></div>
<a href="/chat/{{p['id']}}" style="background:#FF0066;color:white;padding:8px 15px;border-radius:20px;text-decoration:none">Chat</a>
</div>
{% else %}<div style="text-align:center;padding:40px;color:#aaa">No matches yet<br>Like more people!</div>{% endfor %}
</div></body></html>
""", matched=matched)

@app.route("/chat/<int:uid>", methods=["GET","POST"])
@premium_required
def chat(uid):
    user = current_user()
    db = get_db()
    other = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if request.method=="POST":
        txt=request.form['text']
        if txt.strip(): db.execute("INSERT INTO messages (sender, receiver, text) VALUES (?,?,?)", (user['id'], uid, txt)); db.commit()
        return redirect(f"/chat/{uid}")
    msgs = db.execute("SELECT * FROM messages WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?) ORDER BY time", (user['id'], uid, uid, user['id'])).fetchall()
    return render_template_string("""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial} .chatbox{background:#1e1e1e;max-width:500px;margin:15px auto;border-radius:15px;padding:15px;height:85vh;display:flex;flex-direction:column}
.msgs{flex:1;overflow:auto;display:flex;flex-direction:column} .msg{padding:8px 12px;margin:5px;border-radius:15px;max-width:75%;font-size:14px}
.me{background:#FF0066;align-self:flex-end} .them{background:#2a2a2a;align-self:flex-start}
.header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px;text-align:center}
</style></head><body>
<div class="header"><a href="/matches" style="color:white;text-decoration:none">Back</a> {{other['name']}} ({{other['city']}})</div>
<div class="chatbox"><div class="msgs">
{% for m in msgs %}<div class="msg {{'me' if m['sender']==user['id'] else 'them'}}">{{m['text']}}</div>{% endfor %}
</div>
<form method="post" style="display:flex;gap:8px;margin-top:10px"><input name="text" placeholder="Type..." required style="flex:1;padding:12px;background:#2a2a2a;border:none;border-radius:20px;color:white"><button style="background:#FF0066;color:white;border:none;padding:10px 20px;border-radius:20px">Send</button></form>
</div></body></html>
""", other=other, msgs=msgs, user=user)

@app.route("/pay", methods=["GET","POST"])
def pay():
    user = current_user()
    if not user: return redirect("/login")
    if request.method=="POST":
        method = request.form['method']
        trans_id = request.form['trans_id']
        db = get_db()
        db.execute("INSERT INTO payments (user_id, amount, method, trans_id, status, expiry) VALUES (?,?,?,?,?, datetime('now', '+7 days'))", (user['id'], 20, method, trans_id, 'paid'))
        db.commit()
        return redirect("/matches")
    return render_template_string("""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial;text-align:center} .box{max-width:400px;margin:30px auto;background:#1e1e1e;padding:20px;border-radius:15px}
.paybtn{width:100%;padding:14px;margin:8px 0;border:none;border-radius:10px;font-weight:bold;font-size:14px;cursor:pointer}
.momo{background:#FFCC00;color:black} .card{background:#FF0066;color:white} .header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px}
input{width:100%;padding:12px;margin:8px 0;background:#2a2a2a;border:none;border-radius:8px;color:white}
select{width:100%;padding:12px;background:#2a2a2a;color:white;border:none;border-radius:8px}
</style></head><body>
<div class="header">UNLOCK - 20 ZMW / 7 DAYS</div>
<div class="box">
<h2>Pay 20 ZMW to Chat & See Likes</h2>
<p style="color:#aaa;font-size:13px;margin:10px 0">Free to browse. Pay only to chat.</p>
<div style="background:#222;padding:12px;border-radius:10px;margin:15px 0;text-align:left;font-size:13px">
<b>1. Send 20 ZMW to Airtel Money: YOUR_NUMBER</b><br>
2. Enter Transaction ID below<br><br>
<b>OR Pay with Airtel MasterCard / Visa</b>
</div>
<form method="post">
<select name="method" required><option value="">Select Method</option><option value="Airtel Money">Airtel Money</option><option value="MTN MoMo">MTN MoMo</option><option value="MasterCard">MasterCard / Visa</option></select>
<input name="trans_id" placeholder="Trans ID or Card Ref" required>
<button class="paybtn card">UNLOCK NOW - 20 ZMW</button>
</form>
<a href="/" style="color:#aaa;font-size:12px">Continue Browsing Free</a>
</div></body></html>
""")


def is_online(last_seen_str):
    if not last_seen_str: return False
    try:
        from datetime import datetime, timedelta
        # SQLite datetime('now') format: 2024-01-01 12:00:00
        dt = datetime.strptime(last_seen_str, "%Y-%m-%d %H:%M:%S")
        return (datetime.utcnow() - dt).total_seconds() < 300  # 5 mins
    except:
        return False

def update_last_seen():
    if "user_id" in session:
        try:
            db=get_db()
            db.execute("ALTER TABLE users ADD COLUMN last_seen TIMESTAMP")
            db.commit()
        except:
            pass
        try:
            db=get_db()
            db.execute("UPDATE users SET last_seen=datetime('now') WHERE id=?", (session["user_id"],))
            db.commit()
        except:
            pass

@app.before_request
def before_req():
    update_last_seen()

@app.route("/admin")
def admin():
    user = current_user()
    if not user: return redirect("/login")
    if not is_admin(): return "<h1>Access Denied - Admin Only</h1><a href='/'>Home</a>"
    db = get_db()
    total_users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_paid = db.execute("SELECT COUNT(*) FROM payments WHERE status='paid'").fetchone()[0]
    total_income = total_paid * 20
    cities = db.execute("SELECT city, COUNT(*) as c FROM users WHERE city != '' GROUP BY city ORDER BY c DESC LIMIT 10").fetchall()
    cats = db.execute("SELECT looking_for, COUNT(*) as c FROM users GROUP BY looking_for ORDER BY c DESC").fetchall()
    recent = db.execute("SELECT * FROM users ORDER BY id DESC LIMIT 30").fetchall()
    pays = db.execute("SELECT payments.*, users.name, users.city, users.email FROM payments JOIN users ON payments.user_id=users.id ORDER BY payments.id DESC LIMIT 30").fetchall()
    return render_template_string("""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{margin:0;padding:0;box-sizing:border-box} body{background:#0a0a0a;color:white;font-family:Arial}
.header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px;text-align:center;position:sticky;top:0}
.statgrid{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:15px;max-width:900px;margin:auto}
.stat{background:#1e1e1e;padding:15px;border-radius:12px;text-align:center;border:1px solid #2a2a2a}
.stat h2{font-size:28px;color:#FF0066} .stat p{font-size:11px;color:#aaa}
.nav{display:flex;gap:6px;padding:10px;background:#121212;overflow:auto;white-space:nowrap;justify-content:center}
.nav button{background:#2a2a2a;color:white;border:none;padding:8px 15px;border-radius:20px;font-size:12px;cursor:pointer}
.nav button.active{background:#FF0066}
.section{max-width:900px;margin:15px auto;background:#1e1e1e;border-radius:12px;padding:15px;display:none}
.section.active{display:block}
table{width:100%;border-collapse:collapse;font-size:11px;margin-top:10px} th,td{padding:8px;text-align:left;border-bottom:1px solid #2a2a2a}
th{color:#FF0066;font-size:10px} td img{width:35px;height:35px;border-radius:50%;object-fit:cover}
.btn{padding:5px 10px;border:none;border-radius:10px;font-size:10px;cursor:pointer;text-decoration:none;display:inline-block}
.del{background:#ff3333;color:white}
</style></head><body>
<div class="header"><b>ZEDMATCH ADMIN - CEO PANEL</b><br><small>{{total_users}} Users | K{{total_income}} Income</small></div>
<div class="statgrid">
<div class="stat"><h2>{{total_users}}</h2><p>TOTAL USERS</p></div>
<div class="stat"><h2>{{total_paid}}</h2><p>PAID USERS</p></div>
<div class="stat"><h2>K{{total_income}}</h2><p>TOTAL INCOME</p></div>
<div class="stat"><h2>{{total_users-total_paid}}</h2><p>FREE USERS</p></div>
</div>
<div class="nav">
<button onclick="show('users')" id="b-users" class="active">Users</button>
<button onclick="show('pays')" id="b-pays">Payments</button>
<button onclick="show('cities')" id="b-cities">Cities</button>
<button onclick="show('cats')" id="b-cats">Categories</button>
</div>
<div id="users" class="section active">
<h3>Users ({{total_users}})</h3>
<table><tr><th>Photo</th><th>Name / Email</th><th>Age / City</th><th>Category</th><th>Online</th><th>Del</th></tr>
{% for u in recent %}
<tr>
<td><img src="/uploads/{{u['photo']}}" onerror="this.src='https://via.placeholder.com/50'"></td>
<td><b>{{u['name']}}</b><br><small>{{u['email']}}</small></td>
<td>{{u['age']}}<br><b>{{u['city']}}</b><br><small>{{u['province']}}</small></td>
<td><small>{{u['looking_for']}}</small></td>
<td style="text-align:center">
{% set ls = u['last_seen'] %}
{% if ls %}
  {% set online = true %}
  <span style="font-size:18px">🟢</span><br><small style="color:green">Online</small>
{% else %}
  <span style="font-size:18px">⚪</span><br><small style="color:#888">Offline</small>
{% endif %}
<small><br>{{ ls or '' }}</small>
</td><td><a href="/admin/delete/{{u['id']}}" class="btn del" onclick="return confirm('Delete {{u['name']}}?')">X</a></td>
</tr>
{% endfor %}
</table>
</div>
<div id="pays" class="section">
<h3>Payments - K{{total_income}}</h3>
<table><tr><th>User</th><th>City</th><th>Amount</th><th>Method</th><th>Trans ID</th><th>Expiry</th></tr>
{% for p in pays %}
<tr><td><b>{{p['name']}}</b><br><small>{{p['email']}}</small></td><td>{{p['city']}}</td><td>K{{p['amount']}}</td><td>{{p['method']}}</td><td style="font-size:9px">{{p['trans_id']}}</td><td><small>{{p['expiry']}}</small></td></tr>
{% else %}<tr><td colspan=6 style="text-align:center;padding:20px;color:#aaa">No payments yet</td></tr>{% endfor %}
</table>
</div>
<div id="cities" class="section">
<h3>Top Cities</h3>
<table><tr><th>City</th><th>Users</th><th>Income Potential</th></tr>
{% for c in cities %}<tr><td><b>{{c['city']}}</b></td><td>{{c['c']}}</td><td>K{{c['c']*20}}</td></tr>{% endfor %}
</table>
</div>
<div id="cats" class="section">
<h3>Categories</h3>
<table><tr><th>Category</th><th>Users</th></tr>
{% for cat in cats %}<tr><td>{{cat['looking_for']}}</td><td>{{cat['c']}}</td></tr>{% endfor %}
</table>
</div>
<script>
function show(id){
  document.querySelectorAll('.section').forEach(s=>s.classList.remove('active'));
  document.querySelectorAll('.nav button').forEach(b=>b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  document.getElementById('b-'+id).classList.add('active');
}
</script>
<div style="text-align:center;padding:20px"><a href="/" style="background:#333;color:white;padding:10px 20px;border-radius:20px;text-decoration:none">Back to App</a></div>
</body></html>
""", total_users=total_users, total_paid=total_paid, total_income=total_income, cities=cities, cats=cats, recent=recent, pays=pays)

@app.route("/admin/delete/<int:uid>")
def admin_delete(uid):
    if not is_admin(): return "Access Denied"
    db = get_db()
    db.execute("DELETE FROM users WHERE id=?", (uid,))
    db.execute("DELETE FROM payments WHERE user_id=?", (uid,))
    db.execute("DELETE FROM likes WHERE liker=? OR liked=?", (uid, uid))
    db.commit()
    return redirect("/admin")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form['name']; age=int(request.form['age']); email=request.form['email']
        if age < 18: return "18+ ONLY! <a href='/register'>Back</a>"
        photo = request.files.get('photo')
        fname = ""
        if photo and photo.filename:
            fname = str(uuid.uuid4())+"_"+photo.filename
            photo.save(os.path.join(UPLOAD, fname))
        db=get_db()
        try:
            db.execute("INSERT INTO users (name, age, gender, province, city, tribe, looking_for, bio, photo, email, password) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (name, age, request.form['gender'], request.form['province'], request.form['city'], request.form['tribe'], request.form['looking_for'], request.form['bio'], fname, email, generate_password_hash(request.form['password'])))
            db.commit()
        except Exception as e: return f"Email exists! {e} <a href='/login'>Login</a>"
        u = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        session['user_id']=u['id']
        return redirect("/")
    return """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial} .form{max-width:400px;margin:20px auto;background:#1e1e1e;padding:20px;border-radius:15px}
.form input, .form select, .form textarea{width:100%;padding:12px;margin:8px 0;background:#2a2a2a;border:none;border-radius:8px;color:white}
.form button{width:100%;padding:13px;background:linear-gradient(90deg,#FF0066,#FF4D00);border:none;border-radius:25px;color:white;font-weight:bold;margin-top:10px}
.header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px;text-align:center}
</style></head><body>
<div class="header">ZEDMATCH - JOIN FREE</div>
<div class="form"><h2>Create Profile - 18+ Only</h2>
<form method="post" enctype="multipart/form-data">
<input name="name" placeholder="Full Name" required>
<input name="age" type="number" min="18" max="80" placeholder="Age 18+" required>
<select name="gender" required><option value="">Gender</option><option>Male</option><option>Female</option></select>
<select name="province" required><option value="">Province</option><option>Lusaka</option><option>Copperbelt</option><option>Central</option><option>Southern</option><option>Eastern</option><option>Western</option><option>Northern</option><option>North-Western</option><option>Luapula</option><option>Muchinga</option></select>
<input name="city" placeholder="City e.g. Luanshya, Ndola, Kitwe" required style="border:1px solid #FF0066">
<select name="tribe"><option value="">Tribe / Language</option><option>Bemba</option><option>Nyanja</option><option>Tonga</option><option>Lozi</option><option>Other</option></select>
<select name="looking_for" required style="border:2px solid #FF0066">
<option value="">WHAT ARE YOU LOOKING FOR?</option>
<option value="Divorced Looking For Love">Divorced Looking For Love</option>
<option value="HIV Positive Match">HIV Positive Match</option>
<option value="Inter racial Match">Inter racial Match</option>
<option value="One Time Hook Up">One Time Hook Up</option>
<option value="Christian Fellow Christian">Christian Looking For Fellow Christian</option>
<option value="Single Parent Looking For Love">Single Parent Looking For Love</option>
<option value="Widowed Looking For Love">Widowed Looking For Love</option>
</select>
<textarea name="bio" placeholder="About you..."></textarea>
<label style="font-size:12px;color:#aaa">Profile Photo</label>
<input type="file" name="photo" accept="image/*" required>
<input name="email" type="email" placeholder="Email" required>
<input name="password" type="password" placeholder="Password" required>
<label style="font-size:11px"><input type="checkbox" required> I am 18+, respectful</label>
<button>CREATE PROFILE FREE</button>
<p style="text-align:center;margin-top:10px;font-size:13px">Have account? <a href="/login" style="color:#FF0066">Login</a></p>
</form></div></body></html>
"""

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        db=get_db(); u=db.execute("SELECT * FROM users WHERE email=?", (request.form['email'],)).fetchone()
        if u and check_password_hash(u['password'], request.form['password']):
            session['user_id']=u['id']; return redirect("/")
        return "Wrong! <a href='/login'>Try again</a>"
    return """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial} .form{max-width:400px;margin:20px auto;background:#1e1e1e;padding:20px;border-radius:15px}
.form input{width:100%;padding:12px;margin:8px 0;background:#2a2a2a;border:none;border-radius:8px;color:white}
.form button{width:100%;padding:13px;background:linear-gradient(90deg,#FF0066,#FF4D00);border:none;border-radius:25px;color:white;font-weight:bold}
.header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px;text-align:center}
</style></head><body><div class="header">ZEDMATCH LOGIN</div>
<div class="form"><h2>Login</h2><form method="post">
<input name="email" placeholder="Email" required><input name="password" type="password" placeholder="Password" required>
<button>LOGIN</button><p style="text-align:center;margin-top:10px"><a href="/register" style="color:#FF0066">Register Free</a></p>
</form></div></body></html>"""

@app.route("/profile")
def profile():
    user=current_user()
    if not user: return redirect("/login")
    premium = is_premium(user['id'])
    return render_template_string("""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial;text-align:center} .header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px}
.nav{display:flex;gap:8px;padding:10px;background:#1a1a1a;justify-content:center} .nav a{background:#2a2a2a;color:white;padding:8px 18px;border-radius:20px;text-decoration:none}
.form{max-width:400px;margin:20px auto;background:#1e1e1e;padding:20px;border-radius:15px}
</style></head><body>
<div class="header">ZEDMATCH</div>
<div class="nav"><a href="/">Discover</a><a href="/matches">Matches</a><a href="/profile">Me</a></div>
<div class="form">
<img src="/uploads/{{user['photo']}}" style="width:120px;height:120px;border-radius:50%;object-fit:cover">
<h2>{{user['name']}}, {{user['age']}}</h2>
<p style="background:#FF0066;padding:5px 10px;border-radius:10px;display:inline-block;font-size:12px">{{user['looking_for']}}</p>
<p style="color:#aaa">{{user['city']}}, {{user['province']}} - {{user['tribe']}}</p>
<p style="margin:15px 0">{{user['bio']}}</p>
{% if premium %}<p style="background:#00aa55;padding:8px;border-radius:10px">PREMIUM ACTIVE - You can chat!</p>{% else %}<a href="/pay" style="display:block;background:#FF0066;padding:10px;border-radius:20px;color:white;text-decoration:none">UNLOCK CHAT - 20 ZMW</a>{% endif %}
<a href="/logout" style="display:block;margin-top:20px;background:#333;padding:10px;border-radius:20px;color:white;text-decoration:none">Logout</a>
</div></body></html>
""", user=user, premium=premium)

@app.route("/logout")
def logout():
    session.clear(); return redirect("/login")

if __name__=="__main__":
    import os
    port = int(os.environ.get("PORT", 3001))
    app.run(host="0.0.0.0", port=port)
