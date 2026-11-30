import os, base64, json, csv, io
from flask import Flask, render_template_string, request, redirect, session, Response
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
app.secret_key = "zedmatch-v14-backup"
SQLITE_DB="/tmp/zedmatch.db"

def get_conn():
    if USE_POSTGRES: return __import__('psycopg2').connect(DATABASE_URL)
    else: conn=sqlite3.connect(SQLITE_DB); conn.row_factory=sqlite3.Row; return conn

def init_db():
    conn=get_conn(); cur=conn.cursor()
    if USE_POSTGRES:
        for q in ["ALTER TABLE users ADD COLUMN IF NOT EXISTS whatsapp TEXT","ALTER TABLE users ADD COLUMN IF NOT EXISTS photo TEXT","ALTER TABLE users ADD COLUMN IF NOT EXISTS category TEXT","ALTER TABLE users ADD COLUMN IF NOT EXISTS bio TEXT"]:
            try: cur.execute(q)
            except: pass
    else:
        cur.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, age INTEGER, gender TEXT, location TEXT, bio TEXT, whatsapp TEXT, photo TEXT, category TEXT, last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP, is_premium INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit(); conn.close()
init_db()

@app.before_request
def upd():
    if 'user_id' in session:
        try:
            conn=get_conn(); cur=conn.cursor(); now=datetime.now().isoformat()
            if USE_POSTGRES: cur.execute("UPDATE users SET last_seen = %s WHERE id = %s", (now, session['user_id']))
            else: cur.execute("UPDATE users SET last_seen = ? WHERE id = ?", (now, session['user_id']))
            conn.commit(); conn.close()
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

CATEGORIES = {"divorced":"💔 Divorced","hiv":"❤️+ HIV+ Match","interracial":"🌍 Inter racial","hookup":"🔥 Hook Up","christian":"✝️ Christian","single_parent":"👶 Single Parent","widowed":"🕊️ Widowed"}

BASE="""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>
body{font-family:Arial;background:#fff0f5;margin:0} header{background:#e91e63;color:white;padding:15px;text-align:center}
.card{background:white;margin:10px;padding:15px;border-radius:12px;box-shadow:0 2px 8px #ccc;display:flex;gap:12px;align-items:center}
.card img{width:75px;height:75px;border-radius:50%;object-fit:cover;border:2px solid #e91e63}
.btn{background:#e91e63;color:white;padding:10px 15px;border:none;border-radius:20px;cursor:pointer;text-decoration:none;display:inline-block;margin:3px}
.btn-wa{background:#25D366} .online{color:green;font-weight:bold} .offline{color:gray}
nav a{margin:0 6px;color:white;text-decoration:none;font-size:14px} .badge{background:gold;color:black;padding:2px 6px;border-radius:10px;font-size:11px}
.info{flex:1} .cat{background:#ffe6ee;padding:3px 8px;border-radius:12px;font-size:12px}
.cat-filter{overflow-x:auto;white-space:nowrap;padding:10px} .cat-filter a{background:white;border:2px solid #e91e63;color:#e91e63;padding:6px 12px;border-radius:20px;margin:3px;text-decoration:none;display:inline-block;font-size:13px}
.cat-filter a.active{background:#e91e63;color:white} .join-header{background:linear-gradient(90deg,#9c0d45,#e91e63,#ff8a00);color:white;padding:12px;text-align:center;font-weight:bold}
.radio-group{background:white;border-radius:15px;overflow:hidden;margin:10px 0;box-shadow:0 2px 10px #ddd} .radio-item{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;border-bottom:1px solid #f0f0f0}
.radio-item input{width:22px;height:22px;accent-color:#e91e63}
</style></head><body>
<header><h2>❤️ ZedMatch Zambia 🇿🇲</h2><nav><a href="/">Home</a> <a href="/online">Online</a> <a href="/terms">Terms</a> <a href="/contact">Contact</a> <a href="/payment">Pay K50</a> <a href="/admin">Admin</a> {% if session.user_id %}<a href="/logout">Logout</a>{% else %}<a href="/login">Login</a>{% endif %}</nav></header>
<div>{{content|safe}}</div>
<footer style="text-align:center;padding:20px;background:#333;color:white">WhatsApp: 0979593755 | support@zedmatch.co.zm<br>© 2026 ZedMatch Zambia</footer></body></html>"""

@app.route("/")
def home():
    cat=request.args.get('cat'); users=fetch_all("SELECT * FROM users WHERE category=? ORDER BY last_seen DESC LIMIT 50",(cat,)) if cat else fetch_all("SELECT * FROM users ORDER BY last_seen DESC LIMIT 40")
    fh="<div class='cat-filter'><a href='/' class='{}'>All</a>".format('active' if not cat else ''); 
    for k,v in CATEGORIES.items(): fh+=f"<a href='/?cat={k}' class='{'active' if cat==k else ''}'>{v}</a>"
    fh+="</div>"; html=fh+"<div style='padding:0 15px'><h3>Find Love in Zambia 🇿🇲</h3></div>"
    for u in users:
        s='<span class="online">● Online</span>' if is_online(str(u.get('last_seen'))) else '<span class="offline">● Offline</span>'
        prem='<span class=badge>⭐ Premium</span>' if u.get('is_premium') else ''; cat_label=CATEGORIES.get(u.get('category'),''); cat_html=f"<span class='cat'>{cat_label}</span><br>" if cat_label else ""
        photo=u.get('photo') or f"https://ui-avatars.com/api/?name={u['name']}&background=e91e63&color=fff"; wa=u.get('whatsapp','')
        wa_btn=f"<a class='btn btn-wa' href='https://wa.me/{wa}?text=Hi {u['name']}, I saw you on ZedMatch! ❤️' target='_blank'>💬 WhatsApp</a>" if wa else ""
        html+=f"<div class='card' style='margin:10px 15px'><img src='{photo}'><div class='info'><b>{u['name']}</b> {prem} ({u.get('age')}) - {u.get('location')}<br>{cat_html}{s}<br><small>{u.get('bio') or ''}</small><br>{wa_btn}</div></div>"
    html+="<div style='padding:15px'><a class='btn' href='/register'>Join Now Free</a> <a class='btn' href='/online'>🟢 Online Now</a></div>"; return render_template_string(BASE, content=html)

@app.route("/online")
def online_page():
    users=fetch_all("SELECT * FROM users ORDER BY last_seen DESC"); html="<div style='padding:15px'><h3>🟢 Online Now</h3></div>"; c=0
    for u in users:
        if is_online(str(u.get('last_seen'))):
            c+=1; photo=u.get('photo') or f"https://ui-avatars.com/api/?name={u['name']}&background=e91e63&color=fff"; wa=u.get('whatsapp','')
            wa_btn=f"<a class='btn btn-wa' href='https://wa.me/{wa}?text=Hi {u['name']}! Online on ZedMatch ❤️' target='_blank'>💬 Chat</a>" if wa else ""
            html+=f"<div class='card' style='margin:10px 15px'><img src='{photo}'><div class='info'><b>{u['name']}</b> - {u.get('location')} <span class='online'>● ONLINE</span><br>{wa_btn}</div></div>"
    html+=f"<div style='padding:15px'><p><b>{c} online now</b></p></div>" if c else "<div style='padding:15px'><p>No one online now.</p></div>"; return render_template_string(BASE, content=html)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        try:
            name=request.form['name']; email=request.form['email']; pwd=generate_password_hash(request.form['password']); category=request.form.get('category',''); whatsapp=request.form.get('whatsapp','')
            photo_url=request.form.get('photo_url',''); pf=request.files.get('photo_file'); final=photo_url
            if pf and pf.filename:
                d=pf.read(); 
                if len(d)>0: b64=base64.b64encode(d).decode('utf-8'); mime=pf.mimetype or 'image/jpeg'; final=f"data:{mime};base64,{b64}"
            if not final: final=f"https://ui-avatars.com/api/?name={name}&background=e91e63&color=fff"
            execute("INSERT INTO users (name,email,password,age,location,gender,bio,whatsapp,photo,category,last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",(name,email,pwd,request.form['age'],request.form['location'],request.form['gender'],request.form['bio'],whatsapp,final,category,datetime.now().isoformat()))
            return redirect("/login")
        except Exception as e: return render_template_string(BASE, content=f"<div style='padding:15px'><p style='color:red'>Error: {e}</p><a href='/register'>Try Again</a></div>")
    form="""<div class="join-header">❤️ ZEDMATCH - JOIN ❤️</div><form method=post enctype=multipart/form-data style="padding:0"><div style="padding:15px">
    <label style="font-weight:bold;margin:15px 0 5px;display:block">❤️ WHAT ARE YOU LOOKING FOR?</label><div class="radio-group">
      <label class="radio-item"><span>❤️ General</span><input type="radio" name="category" value="" checked></label>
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
    Location:<input name=location required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    WhatsApp (26097...):<input name=whatsapp placeholder='260979593755' required style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    Bio:<textarea name=bio style='width:100%;padding:12px;border-radius:8px;margin:8px 0'></textarea><br>
    Photo File:<input type=file name=photo_file accept=image/* style='width:100%;padding:10px;margin:8px 0'><br>
    Or Photo URL:<input name=photo_url placeholder='https://...' style='width:100%;padding:12px;border-radius:8px;border:1px solid #ccc;margin:8px 0'><br>
    <button class=btn style='width:100%;padding:14px;font-size:16px;margin-top:10px'>Create Account - 18+ Only</button></div></form>"""
    return render_template_string(BASE, content=form)

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=fetch_one("SELECT * FROM users WHERE email=?",(request.form['email'],))
        if u and check_password_hash(u['password'], request.form['password']): session['user_id']=u['id']; return redirect("/")
        return render_template_string(BASE, content="<div style='padding:15px'><p style='color:red'>Wrong login</p><a href='/login' class=btn>Try Again</a></div>")
    return render_template_string(BASE, content="<div style='padding:15px'><h3>Login</h3><form method=post>Email:<input name=email type=email required style='width:100%;padding:12px;border-radius:8px'><br><br>Password:<input name=password type=password required style='width:100%;padding:12px;border-radius:8px'><br><br><button class=btn style='width:100%;padding:12px'>Login</button></form></div>")

@app.route("/logout")
def logout(): session.clear(); return redirect("/")

@app.route("/terms")
def terms(): return render_template_string(BASE, content="<div style='padding:15px'><div class='card' style='display:block'><div class='info'><h1>Terms</h1><p>18+ Only, ZMW K20/K50, No auto-debit, Zambian Law. Contact: support@zedmatch.co.zm 0979593755</p></div></div></div>")

@app.route("/contact")
def contact(): return render_template_string(BASE, content="<div style='padding:15px'><h3>Contact Us</h3><div class=card><div class=info><p>WhatsApp: 0979593755</p><p>Email: support@zedmatch.co.zm</p><a class='btn btn-wa' href='https://wa.me/260979593755'>💬 Chat</a></div></div></div>")

@app.route("/payment")
def payment(): return render_template_string(BASE, content="<div style='padding:15px'><h3>Premium K50/month ⭐</h3><div class=card><div class=info><p>K20 Basic / K50 Premium - ZMW</p><p>MTN: *303# -> 0979593755</p><p>Airtel: *778# -> 0979593755</p><a class='btn btn-wa' href='https://wa.me/260979593755?text=Hi, I paid Premium'>Send Proof</a></div></div></div>")

@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method=="POST" and request.form['password']=="zedmatch2026": session['is_admin']=True; return redirect("/admin/dashboard")
    return render_template_string(BASE, content="<div style='padding:15px'><h3>Admin Login</h3><form method=post>Password:<input name=password type=password required style='width:100%;padding:10px'><br><br><button class=btn>Login</button></form></div>")

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get('is_admin'): return redirect("/admin")
    users=fetch_all("SELECT * FROM users ORDER BY id DESC")
    html=f"<div style='padding:15px'><h3>Admin - {len(users)} Members</h3><div style='margin:15px 0'><a href='/admin/backup/json' class=btn style='background:green'>📥 BACKUP JSON (All Users)</a> <a href='/admin/backup/csv' class=btn style='background:blue'>📥 BACKUP CSV (Excel)</a></div>"
    for u in users:
        st="🟢 ONLINE" if is_online(str(u.get('last_seen'))) else "OFFLINE"
        html+=f"<div class=card><div class=info><b>{u['name']}</b> | {u.get('category')} | {u['email']} | {u.get('whatsapp')} | {st}<br><a href='/admin/delete/{u['id']}' onclick=\"return confirm('Delete?')\" style='color:red'>🗑️ DELETE</a></div></div>"
    html+="</div>"; return render_template_string(BASE, content=html)

@app.route("/admin/backup/<fmt>")
def admin_backup(fmt):
    if not session.get('is_admin'): return redirect("/admin")
    users=fetch_all("SELECT * FROM users ORDER BY id DESC")
    # remove photo base64 to make file smaller? Keep but truncated? We'll keep full
    if fmt=="json":
        # Don't include huge base64 photos in JSON to keep file small - replace with length
        safe=[]
        for u in users:
            x=dict(u)
            if x.get('photo') and len(str(x.get('photo')))>500: x['photo']="[BASE64 PHOTO "+str(len(str(x.get('photo'))))+" chars]"
            safe.append(x)
        return Response(json.dumps(safe, indent=2, default=str), mimetype='application/json', headers={'Content-Disposition':'attachment; filename=zedmatch_backup.json'})
    else:
        output=io.StringIO(); 
        if users:
            # CSV without photos
            fieldnames=[k for k in users[0].keys() if k!='photo']
            writer=csv.DictWriter(output, fieldnames=fieldnames); writer.writeheader()
            for u in users:
                row={k:v for k,v in u.items() if k!='photo'}; writer.writerow(row)
        return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition':'attachment; filename=zedmatch_backup.csv'})

@app.route("/admin/delete/<int:user_id>")
def admin_delete(user_id):
    if not session.get('is_admin'): return redirect("/admin")
    execute("DELETE FROM users WHERE id=?",(user_id,)); return redirect("/admin/dashboard")
