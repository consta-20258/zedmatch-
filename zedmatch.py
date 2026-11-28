import os, sqlite3, uuid
from flask import Flask, request, redirect, render_template_string, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "zedmatch-v4-final-2026"
UPLOAD = "uploads"
os.makedirs(UPLOAD, exist_ok=True)
DB = "zedmatch.db"

def get_db():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    db.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER, gender TEXT, province TEXT, tribe TEXT, looking_for TEXT, bio TEXT, photo TEXT, email TEXT UNIQUE, password TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS likes (id INTEGER PRIMARY KEY, liker INTEGER, liked INTEGER, UNIQUE(liker, liked))')
    db.execute('CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, sender INTEGER, receiver INTEGER, text TEXT, time TIMESTAMP DEFAULT CURRENT_TIMESTAMP)')
    db.commit()
init_db()

def current_user():
    if 'user_id' not in session: return None
    return get_db().execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()

@app.route("/uploads/<f>")
def up(f): return send_from_directory(UPLOAD, f)

@app.route("/")
def home():
    user = current_user()
    if not user: return redirect("/register")
    db = get_db()
    cat = request.args.get("cat", "")
    if cat:
        people = db.execute("SELECT * FROM users WHERE id != ? AND looking_for=? AND id NOT IN (SELECT liked FROM likes WHERE liker=?) ORDER BY RANDOM() LIMIT 20", (user['id'], cat, user['id'])).fetchall()
    else:
        people = db.execute("SELECT * FROM users WHERE id != ? AND id NOT IN (SELECT liked FROM likes WHERE liker=?) ORDER BY RANDOM() LIMIT 20", (user['id'], user['id'])).fetchall()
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
.card{background:#1e1e1e;margin:12px auto;border-radius:15px;overflow:hidden;max-width:400px;border:1px solid #2a2a2a}
.card img{width:100%;height:420px;object-fit:cover} .info{padding:13px}
.name{font-size:20px;font-weight:bold} .badge{display:inline-block;background:#FF0066;padding:3px 8px;border-radius:10px;font-size:10px;margin:4px 0}
.meta{color:#aaa;font-size:12px;margin:4px 0} .bio{margin:8px 0;color:#ddd;font-size:13px}
.btn{flex:1;padding:11px;border:none;border-radius:25px;font-weight:bold;font-size:14px;cursor:pointer}
.pass{background:#333;color:white} .like{background:linear-gradient(90deg,#FF0066,#FF4D00);color:white}
</style></head><body>
<div class="header"><div class="logo">❤️ ZEDMATCH</div><div style="font-size:10px">7 CATEGORIES - ZAMBIA 🇿🇲 18+ ONLY</div></div>
<div class="nav"><a href="/">🔥 Discover</a><a href="/matches">💬 Matches</a><a href="/profile">👤 Me</a><a href="/logout">Exit</a></div>
<div class="catbar">
<a href="/" class="{{'active' if not cat else ''}}">All</a>
<a href="/?cat=Divorced Looking For Love" class="{{'active' if cat=='Divorced Looking For Love' else ''}}">💔 Divorced</a>
<a href="/?cat=HIV Positive Match" class="{{'active' if cat=='HIV Positive Match' else ''}}">❤️+ HIV+ Match</a>
<a href="/?cat=Inter racial Match" class="{{'active' if cat=='Inter racial Match' else ''}}">🌍 Interracial</a>
<a href="/?cat=One Time Hook Up" class="{{'active' if cat=='One Time Hook Up' else ''}}">🔥 Hook Up</a>
<a href="/?cat=Christian Fellow Christian" class="{{'active' if cat=='Christian Fellow Christian' else ''}}">✝️ Christian</a>
<a href="/?cat=Single Parent Looking For Love" class="{{'active' if cat=='Single Parent Looking For Love' else ''}}">👶 Single Parent</a>
<a href="/?cat=Widowed Looking For Love" class="{{'active' if cat=='Widowed Looking For Love' else ''}}">🕊️ Widowed</a>
</div>
{% for p in people %}
<div class="card">
<img src="/uploads/{{p['photo']}}" onerror="this.src='https://via.placeholder.com/400'">
<div class="info">
<div class="name">{{p['name']}}, {{p['age']}}</div>
<div class="badge">{{p['looking_for']}}</div>
<div class="meta">📍 {{p['province']}} • {{p['tribe']}} • {{p['gender']}}</div>
<div class="bio">{{p['bio']}}</div>
<form method="post" action="/like" style="display:flex;gap:10px">
<input type="hidden" name="id" value="{{p['id']}}">
<button name="action" value="pass" class="btn pass">✕ PASS</button>
<button name="action" value="like" class="btn like">❤️ LIKE</button>
</form>
</div></div>
{% else %}
<div style="text-align:center;padding:50px;color:#aaa">No profiles in this category yet.<br>Be first! <a href="/" style="color:#FF0066">Show All</a></div>
{% endfor %}
</body></html>
""", people=people, cat=cat)

@app.route("/like", methods=["POST"])
def like():
    user = current_user()
    pid = int(request.form['id'])
    if request.form['action'] == "like":
        db = get_db()
        try: db.execute("INSERT INTO likes (liker, liked) VALUES (?,?)", (user['id'], pid)); db.commit()
        except: pass
        if db.execute("SELECT * FROM likes WHERE liker=? AND liked=?", (pid, user['id'])).fetchone():
            return "<h1 style='text-align:center;margin-top:80px;color:white;font-family:Arial'>🎉 IT'S A MATCH!<br><br><a href='/matches' style='background:#FF0066;color:white;padding:12px 25px;border-radius:25px;text-decoration:none'>Go Chat 💬</a> <a href='/' style='background:#333;color:white;padding:12px 25px;border-radius:25px;text-decoration:none;margin-left:10px'>Continue</a></h1>"
    return redirect("/")

@app.route("/matches")
def matches():
    user = current_user()
    if not user: return redirect("/login")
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
<div class="header">❤️ MATCHES</div><div class="nav"><a href="/">Discover</a><a href="/matches">Matches</a><a href="/profile">Me</a></div>
<div style="max-width:500px;margin:auto">
{% for p in matched %}
<div style="display:flex;align-items:center;background:#1e1e1e;margin:10px;padding:10px;border-radius:10px">
<img src="/uploads/{{p['photo']}}" style="width:60px;height:60px;border-radius:50%;object-fit:cover">
<div style="margin-left:12px;flex:1"><b>{{p['name']}}, {{p['age']}}</b><br><small style="color:#FF99AA">{{p['looking_for']}}</small><br><small style="color:#aaa">{{p['province']}}</small></div>
<a href="/chat/{{p['id']}}" style="background:#FF0066;color:white;padding:8px 15px;border-radius:20px;text-decoration:none">Chat</a>
</div>
{% else %}<div style="text-align:center;padding:40px;color:#aaa">No matches yet - Keep swiping!<br><br><a href="/" style="color:#FF0066">Discover</a></div>{% endfor %}
</div></body></html>
""", matched=matched)

@app.route("/chat/<int:uid>", methods=["GET","POST"])
def chat(uid):
    user = current_user()
    if not user: return redirect("/login")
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
<div class="header"><a href="/matches" style="color:white;text-decoration:none">← Back</a> 💬 {{other['name']}} - {{other['looking_for']}}</div>
<div class="chatbox"><div class="msgs">
{% for m in msgs %}<div class="msg {{'me' if m['sender']==user['id'] else 'them'}}">{{m['text']}}</div>{% endfor %}
</div>
<form method="post" style="display:flex;gap:8px;margin-top:10px"><input name="text" placeholder="Type message..." required style="flex:1;padding:12px;background:#2a2a2a;border:none;border-radius:20px;color:white"><button style="background:#FF0066;color:white;border:none;padding:10px 20px;border-radius:20px">Send</button></form>
</div></body></html>
""", other=other, msgs=msgs, user=user)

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
            db.execute("INSERT INTO users (name, age, gender, province, tribe, looking_for, bio, photo, email, password) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (name, age, request.form['gender'], request.form['province'], request.form['tribe'], request.form['looking_for'], request.form['bio'], fname, email, generate_password_hash(request.form['password'])))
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
<div class="header">❤️ ZEDMATCH - JOIN 🇿🇲</div>
<div class="form"><h2>Create Profile - 18+ Only</h2>
<form method="post" enctype="multipart/form-data">
<input name="name" placeholder="Full Name" required>
<input name="age" type="number" min="18" max="80" placeholder="Age 18+" required>
<select name="gender" required><option value="">Gender</option><option>Male</option><option>Female</option></select>
<select name="province" required><option value="">Province</option><option>Lusaka</option><option>Copperbelt</option><option>Central</option><option>Southern</option><option>Eastern</option><option>Western</option><option>Northern</option><option>North-Western</option><option>Luapula</option><option>Muchinga</option></select>
<select name="tribe"><option value="">Tribe / Language</option><option>Bemba</option><option>Nyanja</option><option>Tonga</option><option>Lozi</option><option>Chewa</option><option>Other</option></select>

<select name="looking_for" required style="border:2px solid #FF0066">
<option value="">❤️ WHAT ARE YOU LOOKING FOR?</option>
<option value="Divorced Looking For Love">💔 Divorced Looking For Love</option>
<option value="HIV Positive Match">❤️+ HIV Positive Match</option>
<option value="Inter racial Match">🌍 Inter racial Match</option>
<option value="One Time Hook Up">🔥 One Time Hook Up</option>
<option value="Christian Fellow Christian">✝️ Christian Looking For Fellow Christian</option>
<option value="Single Parent Looking For Love">👶 Single Parent Looking For Love</option>
<option value="Widowed Looking For Love">🕊️ Widowed Looking For Love</option>
</select>

<textarea name="bio" placeholder="About you... Be respectful"></textarea>
<label style="font-size:12px;color:#aaa">Profile Photo</label>
<input type="file" name="photo" accept="image/*" required>
<input name="email" type="email" placeholder="Email" required>
<input name="password" type="password" placeholder="Password" required>
<label style="font-size:11px"><input type="checkbox" required> I am 18+, respectful, consensual only</label>
<button>CREATE PROFILE ❤️</button>
<p style="text-align:center;margin-top:10px;font-size:13px">Have account? <a href="/login" style="color:#FF0066">Login</a></p>
</form></div></body></html>
"""

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        db=get_db(); u=db.execute("SELECT * FROM users WHERE email=?", (request.form['email'],)).fetchone()
        if u and check_password_hash(u['password'], request.form['password']):
            session['user_id']=u['id']; return redirect("/")
        return "Wrong password! <a href='/login'>Try again</a>"
    return """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial} .form{max-width:400px;margin:20px auto;background:#1e1e1e;padding:20px;border-radius:15px}
.form input{width:100%;padding:12px;margin:8px 0;background:#2a2a2a;border:none;border-radius:8px;color:white}
.form button{width:100%;padding:13px;background:linear-gradient(90deg,#FF0066,#FF4D00);border:none;border-radius:25px;color:white;font-weight:bold}
.header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px;text-align:center}
</style></head><body><div class="header">❤️ ZEDMATCH LOGIN</div>
<div class="form"><h2>Login</h2><form method="post">
<input name="email" placeholder="Email" required><input name="password" type="password" placeholder="Password" required>
<button>LOGIN</button><p style="text-align:center;margin-top:10px"><a href="/register" style="color:#FF0066">Register</a></p>
</form></div></body></html>"""

@app.route("/profile")
def profile():
    user=current_user()
    if not user: return redirect("/login")
    return render_template_string("""
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{background:#0f0f0f;color:white;font-family:Arial;text-align:center} .header{background:linear-gradient(90deg,#FF0066,#FF4D00);padding:15px}
.nav{display:flex;gap:8px;padding:10px;background:#1a1a1a;justify-content:center} .nav a{background:#2a2a2a;color:white;padding:8px 18px;border-radius:20px;text-decoration:none}
.form{max-width:400px;margin:20px auto;background:#1e1e1e;padding:20px;border-radius:15px}
</style></head><body>
<div class="header">❤️ ZEDMATCH</div>
<div class="nav"><a href="/">Discover</a><a href="/matches">Matches</a><a href="/profile">Me</a></div>
<div class="form">
<img src="/uploads/{{user['photo']}}" style="width:120px;height:120px;border-radius:50%;object-fit:cover">
<h2>{{user['name']}}, {{user['age']}}</h2>
<p style="background:#FF0066;padding:5px 10px;border-radius:10px;display:inline-block;font-size:12px">{{user['looking_for']}}</p>
<p style="color:#aaa">{{user['province']}} • {{user['tribe']}} • {{user['gender']}}</p>
<p style="margin:15px 0">{{user['bio']}}</p>
<a href="/logout" style="display:block;margin-top:20px;background:#333;padding:10px;border-radius:20px;color:white;text-decoration:none">Logout</a>
</div></body></html>
""", user=user)

@app.route("/logout")
def logout():
    session.clear(); return redirect("/login")

if __name__=="__main__":
    app.run(host="0.0.0.0", port=3001, debug=True)
