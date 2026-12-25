import os, re, sys, time, uuid, hashlib, secrets, sqlite3, getpass, datetime as dt
from functools import wraps
from flask import Flask, g, request, session, redirect, url_for, render_template, abort, flash, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from argon2 import PasswordHasher
from jinja2 import DictLoader
from templates import T

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.getenv("DATA_DIR", os.path.join(BASE, "data")); FILES = os.path.join(DATA, "files")
os.makedirs(FILES, exist_ok=True)
DB, HASH, KEY = (os.path.join(DATA, n) for n in ("hub.db", "admin.hash", "secret.key"))
WHATSAPP = "923338334093"
ALLOWED = set("zip 7z rar tar gz exe msi msix apk jar deb pdf txt py ps1 bat sh".split())
FIELDS = "name category short description version requirements install changelog license status".split()
if not os.path.exists(KEY):
    with open(KEY, "w") as f: f.write(secrets.token_hex(32))

app = Flask(__name__)
app.jinja_loader = DictLoader(T)
app.config.update(SECRET_KEY=os.getenv("SECRET_KEY") or open(KEY).read(), MAX_CONTENT_LENGTH=int(os.getenv("MAX_MB","90"))*1024*1024,
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
    SESSION_COOKIE_SECURE=os.getenv("HTTPS") == "1",
    PERMANENT_SESSION_LIFETIME=dt.timedelta(hours=1))
ph, attempts, asked = PasswordHasher(), {}, {}
MAGIC = {"zip": b"PK", "apk": b"PK", "7z": b"7z\xbc\xaf", "exe": b"MZ", "msi": b"\xd0\xcf\x11\xe0", "pdf": b"%PDF",
    "rar": b"Rar!", "gz": b"\x1f\x8b", "jar": b"PK", "msix": b"PK", "deb": b"!<arch>"}
if os.getenv("HTTPS") == "1":
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close(_):
    if "db" in g: g.db.close()

with sqlite3.connect(DB) as c:
    c.execute("CREATE TABLE IF NOT EXISTS tools(id INTEGER PRIMARY KEY," + ",".join(f"{f} TEXT DEFAULT ''" for f in FIELDS) +
              ",stored TEXT,filename TEXT,size INTEGER,sha256 TEXT,downloads INTEGER DEFAULT 0,updated TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS audit(at TEXT,action TEXT)")

def log(a): db().execute("INSERT INTO audit VALUES(?,?)", (dt.datetime.now().isoformat(" ", "seconds"), a))

def csrf():
    session.setdefault("csrf", secrets.token_hex(16)); return session["csrf"]
app.jinja_env.globals.update(csrf=csrf, wa=WHATSAPP)

@app.before_request
def guard():
    if request.method == "POST" and request.path != "/api/ask":
        if not secrets.compare_digest(request.form.get("csrf", "").encode(), session.get("csrf", "-").encode()):
            abort(400)

@app.after_request
def headers(r):
    r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "same-origin"
    if os.getenv("HTTPS") == "1": r.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.path.startswith("/admin"): r.headers["Cache-Control"] = "no-store"
    return r

@app.errorhandler(413)
def too_big(_): return "File is larger than the upload limit.", 413

def password_hash():
    value = os.getenv("ADMIN_PASSWORD_HASH")
    if value: return value
    try:
        with open(HASH, "r", encoding="utf-8") as f: return f.read()
    except OSError: return ""

def stamp():
    value = password_hash()
    return hashlib.sha256(value.encode()).hexdigest() if value else None

def save_password(p):
    with open(HASH, "w") as f: f.write(ph.hash(p))

def admin(f):
    @wraps(f)
    def w(*a, **k):
        if not stamp() or session.get("owner") != stamp(): return redirect(url_for("login"))
        return f(*a, **k)
    return w

def visible(tid):
    return db().execute("SELECT * FROM tools WHERE id=? AND status IN('published','coming')", (tid,)).fetchone() or abort(404)

@app.get("/")
def home():
    q, cat = request.args.get("q", "")[:80], request.args.get("cat", "")
    sql, p = "SELECT * FROM tools WHERE status=? AND (name LIKE ? OR short LIKE ?)", [f"%{q}%", f"%{q}%"]
    if cat: sql += " AND category=?"; p.append(cat)
    get = lambda s: db().execute(sql + " ORDER BY updated DESC", [s] + p).fetchall()
    cats = [r[0] for r in db().execute("SELECT DISTINCT category FROM tools WHERE status!='draft' AND category!=''")]
    return render_template("home.html", tools=get("published"), coming=get("coming"), cats=cats, q=q, cat=cat)

@app.get("/tool/<int:tid>")
def tool(tid): return render_template("tool.html", t=visible(tid))

@app.get("/download/<int:tid>")
def download(tid):
    t = visible(tid)
    if t["status"] != "published" or not t["stored"]: abort(404)
    if "Range" not in request.headers:
        db().execute("UPDATE tools SET downloads=downloads+1 WHERE id=?", (tid,)); db().commit()
    r = send_from_directory(FILES, t["stored"], as_attachment=True, download_name=t["filename"], conditional=True)
    r.headers["Cache-Control"] = "no-store"
    return r

@app.post("/api/ask")
def ask():
    ip, now = request.remote_addr, time.time()
    if len(asked) > 5000: asked.clear()
    asked[ip] = [x for x in asked.get(ip, []) if now - x < 60]
    if len(asked[ip]) >= 20: return jsonify(a="Too many questions. Please wait a minute."), 429
    asked[ip].append(now)
    body = request.get_json(silent=True)
    q = str(body.get("q", "") if isinstance(body, dict) else "")[:300].lower()
    rows = db().execute("SELECT * FROM tools WHERE status IN('published','coming')").fetchall()
    has = lambda *w: any(x in q for x in w)
    names = lambda s: ", ".join(r["name"] for r in rows if r["status"] == s) or "none yet"
    contact = f"You can message the owner on WhatsApp: +{WHATSAPP}."
    t = next((r for r in sorted(rows, key=lambda r: -len(r["name"])) if r["name"].lower() in q), None)
    if t:
        if t["status"] == "coming": a = f"{t['name']} is coming soon. {t['short']}"
        elif has("install", "setup"): a = t["install"] or "No installation steps have been added. " + contact
        elif has("require", "system", "windows", "linux", "android"): a = t["requirements"] or "Requirements are not listed. " + contact
        elif has("version", "update", "change"): a = f"Version {t['version'] or 'not listed'}. {t['changelog']}"
        else: a = f"{t['name']}: {t['short']} Open its page to download it."
    elif has("coming", "upcoming", "soon", "future"): a = "Coming soon: " + names("coming")
    elif has("contact", "whatsapp", "number", "owner"): a = contact
    elif has("download", "install"): a = "Open a tool, press Download, then follow its installation steps."
    elif has("tool", "available", "list", "software"): a = "Available now: " + names("published")
    else: a = "I can answer about available tools, coming tools, downloads and requirements. " + contact
    return jsonify(a=a)

@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip, now = request.remote_addr, time.time()
        attempts[ip] = [x for x in attempts.get(ip, []) if now - x < 900]
        if len(attempts[ip]) >= 5: flash("Too many attempts. Try again in 15 minutes.")
        else:
            try:
                ph.verify(password_hash(), request.form.get("password", ""))
                session.clear(); session.permanent = True; session["owner"] = stamp()
                return redirect(url_for("dashboard"))
            except Exception:
                attempts[ip].append(now); flash("Wrong password, or no password has been set.")
    return render_template("login.html")

@app.post("/admin/logout")
def logout(): session.clear(); return redirect("/")

@app.get("/admin")
@admin
def dashboard():
    return render_template("admin.html", tools=db().execute("SELECT * FROM tools ORDER BY updated DESC").fetchall(),
        logs=db().execute("SELECT * FROM audit ORDER BY rowid DESC LIMIT 10").fetchall())

@app.route("/admin/tool", methods=["GET", "POST"])
@app.route("/admin/tool/<int:tid>", methods=["GET", "POST"])
@admin
def edit(tid=None):
    t = db().execute("SELECT * FROM tools WHERE id=?", (tid,)).fetchone() if tid else None
    if tid and not t: abort(404)
    if request.method == "POST":
        d = {f: request.form.get(f, "").strip() for f in FIELDS}
        if d["status"] not in ("draft", "published", "coming"): d["status"] = "draft"
        up, old = request.files.get("file"), None
        if up and up.filename:
            ext = up.filename.rsplit(".", 1)[-1].lower(); name = secure_filename(up.filename)
            if not name.lower().endswith("." + ext): name = "tool." + ext
            if ext not in ALLOWED: flash("That file type is not allowed."); return redirect(request.path)
            head = up.stream.read(8); up.stream.seek(0)
            if ext in MAGIC and not head.startswith(MAGIC[ext]): flash("The file content does not match its type."); return redirect(request.path)
            d.update(stored=uuid.uuid4().hex, filename=name)
            path = os.path.join(FILES, d["stored"]); up.save(path)
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
            d.update(size=os.path.getsize(path), sha256=h.hexdigest()); old = t and t["stored"]
        if not d["name"] or (d["status"] == "published" and not (d.get("stored") or (t and t["stored"]))):
            if d.get("stored"): os.remove(os.path.join(FILES, d["stored"]))
            flash("A name is required, and a published tool needs a file."); return redirect(request.path)
        d["updated"] = dt.datetime.now().isoformat(" ", "seconds")
        if t: db().execute(f"UPDATE tools SET {','.join(k + '=?' for k in d)} WHERE id=?", [*d.values(), tid])
        else: db().execute(f"INSERT INTO tools({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))
        log(f"{'Edited' if t else 'Added'} {d['name']} ({d['status']})"); db().commit()
        if old: os.remove(os.path.join(FILES, old))
        return redirect(url_for("dashboard"))
    return render_template("edit.html", t=t)

@app.post("/admin/delete/<int:tid>")
@admin
def delete(tid):
    t = db().execute("SELECT * FROM tools WHERE id=?", (tid,)).fetchone() or abort(404)
    if request.form.get("confirm") != "yes": flash("Tick the box to confirm deletion."); return redirect(url_for("dashboard"))
    db().execute("DELETE FROM tools WHERE id=?", (tid,)); log(f"Deleted {t['name']}"); db().commit()
    if t["stored"]: os.remove(os.path.join(FILES, t["stored"]))
    return redirect(url_for("dashboard"))

@app.route("/admin/password", methods=["GET", "POST"])
@admin
def password():
    if request.method == "POST":
        ip, now, f = request.remote_addr, time.time(), request.form
        attempts[ip] = [x for x in attempts.get(ip, []) if now - x < 900]
        new = f.get("new", "")
        try:
            if len(attempts[ip]) >= 5: raise ValueError
            ph.verify(password_hash(), f.get("current", ""))
        except Exception:
            attempts[ip].append(now); flash("Current password is wrong, or too many attempts.")
        else:
            if len(new) < 12 or new != f.get("confirm"): flash("Use 12+ characters and type the new password twice.")
            else:
                save_password(new); session["owner"] = stamp(); log("Changed password"); db().commit()
                flash("Password changed."); return redirect(url_for("dashboard"))
    return render_template("password.html")

@app.get("/admin/backup")
@admin
def backup():
    name = "backup.db"
    src, dst = sqlite3.connect(DB), sqlite3.connect(os.path.join(DATA, name))
    src.backup(dst); src.close(); dst.close()
    return send_from_directory(DATA, name, as_attachment=True, download_name=f"hub-{dt.date.today()}.db")

if __name__ == "__main__":
    if sys.argv[1:] == ["set-password"]:
        p = getpass.getpass("New admin password (12+ characters): ")
        if len(p) < 12: sys.exit("Too short.")
        save_password(p)
        print("Password saved.")
    else:
        from waitress import serve
        print("Open http://127.0.0.1:5000")
        serve(app, host="127.0.0.1", port=5000, max_request_body_size=app.config["MAX_CONTENT_LENGTH"])
