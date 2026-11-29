import os, base64
from flask import Flask, render_template_string, request, redirect, session
from datetime import datetime, timedelta
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DATABASE_URL = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL') or os.environ.get('POSTGRES_URL_NON_POOLING') or os.environ.get('STORAGE_URL')
USE_POSTGRES = False
if DATABASE_URL:
    try:
        import psycopg2; USE_POSTGRES=True
        if DATABASE_URL.startswith("postgres://"): DATABASE_URL=DATABASE_URL.replace("postgres://","postgresql://",1)
    except: USE_POSTGRES=False

app = Flask(__name__)
app.secret_key = "zedmatch-v13-categories-photos"
SQLITE_DB="/tmp/zedmatch.db"

def get_conn():
    if USE_POSTGRES: return __import__('psycopg2').connect(DATABASE_URL)
    else: conn=sqlite3.connect(SQLITE_DB); conn.row_factory=sqlite3.Row; return conn

def init_db():
    conn=get_conn(); cur=conn.cursor()
    base="""CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, age INTEGER, gender TEXT, location TEXT, bio TEXT, whatsapp TEXT, photo TEXT, category TEXT, last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP, is_premium INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""" if USE_POSTGRES else """CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, age INTEGER, gender TEXT, location TEXT, bio TEXT, whatsapp TEXT, photo TEXT, category TEXT, last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP, is_premium INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""
    cur.execute(base)
    for col in ["whatsapp TEXT","photo TEXT","category TEXT"]:
        try: cur.execute(f"ALTER TABLE users ADD COLUMN {col}")
        except: pass
    conn.commit()
    try: conn.close()
    except: pass
init_db()

@app.before_request
def upd():
    if 'user_id' in session:
        try: conn=get_conn(); cur=conn.cursor(); now=datetime.now().isoformat(); cur.execute("UPDATE users SET last_seen = %s WHERE id = %s" % ("%s","%s") if USE_POSTGRES else "UPDATE users SET last_seen = ? WHERE id = ?", (now, session['user_id']) if USE_POSTGRES else (now, session['user_id'])); conn.commit(); conn.close()
        except: pass

def is_online(s):
    try: return datetime.now() - datetime.fromisoformat(str(s).split('.')[0]) < timedelta(minutes=5)
    except: return False

def fetch_all(q,p=()):
    conn=get_conn(); cur=conn.cursor()
    if USE_POSTGRES: cur.execute(q.replace("?","%s"),p); cols=[d[0] for d in cur.description]; rows=[dict(zip(cols,r)) for r in cur.fetchall()]
    else: cur.execute(q,p); rows=[dict(r) for r in cur.fetchall()]
    conn.close(); return rows

def fetch_one(q,p=()):
    conn=get_conn(); cur=conn.cursor()
    if USE_POSTGRES: cur.execute(q.replace("?","%s"),p); row=cur.fetchone(); cols=[d[0] for d in cur.description] if row else []; res=dict(zip(cols,row)) if row else None
    else: cur.execute(q,p); r=cur.fetchone(); res=dict(r) if r else None
    conn.close(); return res

def execute(q,p=()):
    conn=get_conn(); cur=conn.cursor(); cur.execute(q.replace("?","%s") if USE_POSTGRES else q,p); conn.commit(); conn.close()

CATEGORIES = {
"divorced": "💔 Divorced Looking For Love",
"hiv": "❤️+ HIV Positive Match",
"interracial": "🌍 Inter racial Match",
"hookup": "🔥 One Time Hook Up",
"christian": "✝️ Christian Looking For Fellow Christian",
"single_parent": "👶 Single Parent Looking For Love",
"widowed": "🕊️ Widowed Looking For Love"
}

BASE="""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:Arial;background:#fff0f5;margin:0}
header{background:#e91e63;color:white;padding:15px;text-align:center}
.card{background:white;margin:10px;padding:15px;border-radius:12px;box-shadow:0 2px 8px #ccc;display:flex;gap:12px;align-items:center}
.card img{width:75px;height:75px;border-radius:50%;object-fit:cover;background:#eee;border:2px solid #e91e63}
.btn{background:#e91e63;color:white;padding:10px 15px;border:none;border-radius:20px;cursor:pointer;text-decoration:none;display:inline-block;margin:3px}
.btn-wa{background:#25D366} .online{color:green;font-weight:bold} .offline{color:gray}
nav a{margin:0 6px;color:white;text-decoration:none;font-size:14px}
.badge{background:gold;color:black;padding:2px 6px;border-radius:10px;font-size:11px}
.info{flex:1}
.cat{background:#ffe6ee;padding:3px 8px;border-radius:12px;font-size:12px;margin:2px;display:inline-block}
.cat-filter{overflow-x:auto;white-space:nowrap;padding:10px 0}
.cat-filter a{background:white;border:2px solid #e91e63;color:#e91e63;padding:6px 12px;border-radius:20px;margin:3px;text-decoration:none;display:inline-block;font-size:13px}
.cat-filter a.active{background:#e91e63;color:white}
.join-header{background:linear-gradient(90deg,#9c0d45,#e91e63,#ff8a00);color:white;padding:12px;text-align:center;font-weight:bold;letter-spacing:1px}
.radio-group{background:white;border-radius:15px;overflow:hidden;margin:10px 0;box-shadow:0 2px 10px #ddd}
.radio-item{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;border-bottom:1px solid #f0f0f0;cursor:pointer}
.radio-item:last-child{border:none}
.radio-item input{width:22px;height:22px;accent-color:#e91e63}
</style></head><body>
<header><h2>❤️ ZedMatch Zambia 🇿🇲</h2><nav><a href="/">Home</a> <a href="/online">Online</a> <a href="/terms">Terms</a> <a href="/contact">Contact</a> <a href="/payment">Pay K50</a> <a href="/admin">Admin</a>
{% if session.user_id %}<a href="/logout">Logout</a>{% else %}<a href="/login">Login</a>{% endif %}</nav></header>
<div>{{content|safe}}</div>
<footer style="text-align:center;padding:20px;background:#333;color:white">WhatsApp: 0979593755 | support@zedmatch.co.zm<br>© 2026 ZedMatch Zambia</footer></body></html>"""

@app.route("/")
def home():
    cat_filter = request.args.get('cat')
    if cat_filter: users=fetch_all("SELECT * FROM users WHERE category=? ORDER BY last_seen DESC LIMIT 50", (cat_filter,))
    else: users=fetch_all("SELECT * FROM users ORDER BY last_seen DESC LIMIT 40")
    filter_html="<div class='cat-filter' style='padding:10px'><a href='/' class='{}'>All</a>".format('active' if not cat_filter else '')
    for k,v in CATEGORIES.items(): filter_html+=f"<a href='/?cat={k}' class='{'active' if cat_filter==k else ''}'>{v}</a>"
    filter_html+="</div>"
    html=filter_html+"<div style='padding:0 15px'><h3>Find Love in Zambia 🇿🇲</h3></div>"
    for u in users:
        s='<span class="online">● Online</span>' if is_online(str(u.get('last_seen'))) else '<span class="offline">● Offline</span>'
        prem='<span class=badge>⭐ Premium</span>' if u.get('is_premium') else ''
        cat_label = CATEGORIES.get(u.get('category'), u.get('category') or '')
        cat_html = f"<span class='cat'>{cat_label}</span><br>" if cat_label else ""
        photo = u.get('photo') or f"https://ui-avatars.com/api/?name={u['name']}&background=e91e63&color=fff"
        # handle base64
        if photo and len(photo) > 500: photo_display = photo
        else: photo_display = photo
        wa = u.get('whatsapp','')
        wa_btn = f"<a class='btn btn-wa' href='https://wa.me/{wa}?text=Hi {u['name']}, I saw you on ZedMatch! ❤️' target='_blank'>💬 WhatsApp</a>" if wa else ""
        html+=f"<div class='card' style='margin:10px 15px'><img src='{photo_display}'><div class='info'><b>{u['name']}</b> {prem} ({u.get('age')}) - {u.get('location')}<br>{cat_html}{s}<br><small>{u.get('bio') or ''}</small><br>{wa_btn}</div></div>"
    html+="<div style='padding:15px'><a class='btn' href='/register'>Join Now Free</a> <a class='btn' href='/online'>🟢 Online Now</a></div>"
    return render_template_string(BASE, content=html)

@app.route("/online")
def online_page():
    users=fetch_all("SELECT * FROM users ORDER BY last_seen DESC")
    html="<div style='padding:15px'><h3>🟢 Online Now</h3></div>"; c=0
    for u in users:
        if is_online(str(u.get('last_seen'))):
            c+=1; photo = u.get('photo') or f"https://ui-avatars.com/api/?name={u['name']}&background=e91e63&color=fff"
            wa = u.get('whatsapp','')
            wa_btn = f"<a class='btn btn-wa' href='https://wa.me/{wa}?text=Hi {u['name']}! Online on ZedMatch ❤️' target='_blank'>💬 Chat</a>" if wa else ""
            cat_label = CATEGORIES.get(u.get('category'),'')
            html+=f"<div class='card' style='margin:10px 15px'><img src='{photo}'><div class='info'><b>{u['name']}</b> {cat_label} - {u.get('location')} <span class='online'>● ONLINE</span><br>{wa_btn}</div></div>"
    html+=f"<div style='padding:15px'><p><b>{c} online now</b></p></div>" if c else "<div style='padding:15px'><p>No one online now.</p></div>"
    return render_template_string(BASE, content=html)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        try:
            name=request.form['name']; email=request.form['email']; pwd=generate_password_hash(request.form['password'])
            category=request.form.get('category','')
            whatsapp=request.form.get('whatsapp','')
            # Photo handling - base64
            photo_url = request.form.get('photo_url','')
            photo_file = request.files.get('photo_file')
            final_photo = photo_url
            if photo_file and photo_file.filename:
                data = photo_file.read()
                if len(data) > 0:
                    b64 = base64.b64encode(data).decode('utf-8')
                    mime = photo_file.mimetype or 'image/jpeg'
                    final_photo = f"data:{mime};base64,{b64}"
            if not final_photo:
                final_photo = f"https://ui-avatars.com/api/?name={name}&background=e91e63&color=fff"
            execute("INSERT INTO users (name,email,password,age,location,gender,bio,whatsapp,photo,category,last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (name,email,pwd,request.form['age'],request.form['location'],request.form['gender'],request.form['bio'],whatsapp,final_photo,category,datetime.now().isoformat()))
            return redirect("/login")
        except Exception as e: return render_template_string(BASE, content=f"<div style='padding:15px'><p style='color:red'>Error: {e}</p><a href='/register'>Try Again</a></div>")
    # GET form like your screenshot
    form="""
    <div class="join-header">❤️ ZEDMATCH - JOIN ❤️</div>
    <form method=post enctype=multipart/form-data style="padding:0">
    <div style="padding:15px">
    <label style="font-weight:bold;margin:15px 0 5px;display:block">❤️ WHAT ARE YOU LOOKING FOR?</label>
    <div class="radio-group">
      <label class="radio-item"><span>❤️ WHAT ARE YOU LOOKING FOR? (General)</span><input type="radio" name="category" value="" checked></label>
      <label class="radio-item"><span>💔 Divorced Looking For Love</span><input type="radio" name="category" value="divorced"></label>
      <label class="radio-item"><span>❤️+ HIV Positive Match</span><input type="radio" name="category" value="hiv"></label>
      <label class="radio-item"><span>🌍 Inter racial Match</span><input type="radio" name="category" value="interracial"></label>
      <label class="radio-item"><span>🔥 One Time Hook Up</span><input type="radio" name="category" value="hookup"></label>
      <label class="radio-item"><span>✝️ Christian Looking For Fellow Christian</span><input type="radio" name="category" value="christian"></label>
      <label class="radio-item"><span>👶 Single Parent Looking For Love</span><input type="radio" name="category" value="single_parent"></label>
      <label class="radio-item"><span>🕊️ Widowed Looking For Love</span><input type="radio" name="category" value="widowed"></label>
    </div>
    Name:<input name=name required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    Email:<input name=email type=email required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    Password:<input name=password type=password required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    Age:<input name=age type=number min=18 max=80 required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    Gender:<select name=gender style='width:100%;padding:12px;border-radius:8px;margin:8px 0'><option>Male</option><option>Female</option></select><br>
    Location (e.g Lusaka):<input name=location required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    WhatsApp (26097...):<input name=whatsapp placeholder='260979593755' required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    Bio:<textarea name=bio placeholder='I am looking for...' style='width:100%;padding:12px;border-radius:8px;margin:8px 0'></textarea><br>
    <label>Profile Photo - Choose File:</label><br>
    <input type=file name=photo_file accept=image/* style='width:100%;padding:10px;margin:8px 0'><br>
    <small>Or Photo URL (optional):</small>
    <input name=photo_url placeholder='https://... leave blank for auto' style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    <button class=btn style='width:100%;padding:14px;font-size:16px;margin-top:10px'>Create Account - 18+ Only</button>
    </div>
    </form>
    """
    return render_template_string(BASE, content=form)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=fetch_one("SELECT * FROM users WHERE email=?",(request.form['email'],))
        if u and check_password_hash(u['password'], request.form['password']):
            session['user_id']=u['id']; return redirect("/")
        return render_template_string(BASE, content="<div style='padding:15px'><p style='color:red'>Wrong login</p><a href='/login' class=btn>Try Again</a></div>")
    return render_template_string(BASE, content="<div style='padding:15px'><h3>Login</h3><form method=post>Email:<input name=email type=email required style='width:100%;padding:12px;border-radius:8px'><br><br>Password:<input name=password type=password required style='width:100%;padding:12px;border-radius:8px'><br><br><button class=btn style='width:100%;padding:12px'>Login</button></form></div>")

@app.route("/logout")
def logout(): session.clear(); return redirect("/")

@app.route("/terms")
def terms():
    return render_template_string(BASE, content="""
    <div style='padding:15px'><div class='card' style='display:block'><div class='info' style='line-height:1.6'>
    <h1>ZedMatch - Terms & Conditions</h1><p><b>Last Updated: 29 Nov 2026</b></p>
    <h2 style='color:#e91e63'>1. Acceptance</h2><p>By using ZedMatch (www.zedmatch.co.zm), you agree to these Terms. You must be 18 years or older.</p>
    <h2 style='color:#e91e63'>2. Eligibility - 18+ Only</h2><p>ZedMatch is strictly for adults 18+. No minors allowed. We verify age on signup.</p>
    <h2 style='color:#e91e63'>3. Our Services</h2><p>ZedMatch provides dating matchmaking for: Divorced, Single Parents, Widowed, HIV+ Supportive Dating, Interracial, Christian, and Casual Dating (Hook Up) for consenting adults.</p>
    <h2 style='color:#e91e63'>4. User Conduct</h2><ul><li>No fake profiles, no scams</li><li>No nude photos in public profile (private chat allowed for consenting adults)</li><li>No harassment, no hate speech</li><li>Be respectful - especially in HIV+, Widowed, Single Parent categories</li><li>Hook Up category is for consenting adults only - no coercion</li></ul>
    <h2 style='color:#e91e63'>5. Payments & Subscriptions</h2><ul><li>Payments via MTN Money, Airtel Money, Zamtel Kwacha via our gateway partners (cGrate/NexaPay/Flutterwave)</li><li>Fee: K20 Basic, K50 Premium</li><li>All fees in Zambian Kwacha (ZMW)</li><li>No refunds after 24 hours, but you can cancel anytime</li><li>Mobile Money has no auto-debit - you approve each payment manually</li></ul>
    <h2 style='color:#e91e63'>6. Privacy</h2><p>Your profile is public to members. Private chats are private. We do NOT sell your data. We do NOT disclose your HIV status. You control what you share.</p>
    <h2 style='color:#e91e63'>7. Safety Disclaimer</h2><p>ZedMatch is a platform to meet people. Meet in public places. Tell a friend. We verify profiles but cannot guarantee identity. Use common sense. ZedMatch is not responsible for offline meetings.</p>
    <h2 style='color:#e91e63'>8. Termination</h2><p>We can ban you for: underage, scams, harassment, fake HIV status to deceive others.</p>
    <h2 style='color:#e91e63'>9. Zambian Law</h2><p>Governed by laws of Zambia. Disputes resolved in Lusaka.</p>
    <h2 style='color:#e91e63'>10. Contact</h2><p>Email: support@zedmatch.co.zm | WhatsApp: +260979593755</p>
    </div></div></div>""")

@app.route("/contact")
def contact(): return render_template_string(BASE, content="<div style='padding:15px'><h3>Contact Us</h3><div class=card><div class=info><p>WhatsApp: 0979593755</p><p>Email: support@zedmatch.co.zm</p><a class='btn btn-wa' href='https://wa.me/260979593755'>💬 Chat</a></div></div></div>")
@app.route("/payment")
def payment(): return render_template_string(BASE, content="<div style='padding:15px'><h3>Premium K50/month ⭐</h3><div class=card><div class=info><p>K20 Basic / K50 Premium - ZMW</p><p>MTN Money: *303# -> 0979593755</p><p>Airtel: *778# -> 0979593755</p><p>No auto-debit - Manual approval</p><a class='btn btn-wa' href='https://wa.me/260979593755?text=Hi, I paid Premium'>Send Proof</a></div></div></div>")
@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method=="POST" and request.form['password']=="zedmatch2026": session['is_admin']=True; return redirect("/admin/dashboard")
    return render_template_string(BASE, content="<div style='padding:15px'><h3>Admin Login</h3><form method=post>Password:<input name=password type=password required style='width:100%;padding:10px'><br><br><button class=btn>Login</button></form></div>")
@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get('is_admin'): return redirect("/admin")
    users=fetch_all("SELECT * FROM users ORDER BY id DESC")
    html=f"<div style='padding:15px'><h3>Admin - {len(users)} Members</h3>"
    for u in users:
        st="🟢 ONLINE" if is_online(str(u.get('last_seen'))) else "OFFLINE"
        html+=f"<div class=card><div class=info><b>{u['name']}</b> | {u.get('category')} | {u['email']} | {u.get('whatsapp')} | {st}<br><a href='/admin/delete/{u['id']}' onclick=\"return confirm('Delete?')\" style='color:red'>🗑️ DELETE</a></div></div>"
    html+="</div>"
    return render_template_string(BASE, content=html)
@app.route("/admin/delete/<int:user_id>")
def admin_delete(user_id):
    if not session.get('is_admin'): return redirect("/admin")
    execute("DELETE FROM users WHERE id=?",(user_id,)); return redirect("/admin/dashboard")
