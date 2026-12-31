import json
import os
import threading
from functools import wraps
from pathlib import Path
from flask import Flask, jsonify, render_template, request, session
from flask_sock import Sock

from auth import list_users, now_utc, register_user, verify_user
from crypto_lab import decrypt_payload, encrypt_message, flip_bit_test
from db import get_conn, init_db

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DB_PATH = Path(os.environ.get("DB_PATH", str(ROOT_DIR / "data" / "chat.db")))
CERT_PATH = Path(os.environ.get("CERT_PATH", str(ROOT_DIR / "certs" / "server.crt")))
KEY_PATH = Path(os.environ.get("KEY_PATH", str(ROOT_DIR / "certs" / "server.key")))

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["SECRET_KEY"] = os.environ.get("CHAT_SECRET_KEY") or os.urandom(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "1") == "1"

sock = Sock(app)
clients = {}
lock = threading.Lock()
core_suite = "AES-GCM"

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return jsonify({"error": "Non authentifié"}), 401
        return fn(*args, **kwargs)
    return wrapper

def broadcast_raw(payload: dict):
    raw = json.dumps(payload)
    with lock:
        dead = []
        for ws in list(clients.keys()):
            try:
                ws.send(raw)
            except Exception:
                dead.append(ws)
        for ws in dead:
            clients.pop(ws, None)

def send_targeted(payload: dict, sender: str, recipient: str):
    raw = json.dumps(payload)
    with lock:
        dead = []
        for ws, user in list(clients.items()):
            allow = (recipient == "ALL") or (user.lower() == sender.lower()) or (user.lower() == recipient.lower())
            if not allow:
                continue
            try:
                ws.send(raw)
            except Exception:
                dead.append(ws)
        for ws in dead:
            clients.pop(ws, None)

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/register")
def api_register():
    data = request.get_json(silent=True) or {}
    u = (data.get("username") or "").strip()
    p = data.get("password") or ""
    if len(u) < 3 or len(p) < 8:
        return jsonify({"error": "Pseudo >= 3 et mot de passe >= 8"}), 400
    ok, err = register_user(DB_PATH, u, p)
    if not ok:
        return jsonify({"error": err}), 409
    session.clear()
    session["user"] = u
    return jsonify({"username": u, "suite": core_suite}), 201

@app.post("/api/login")
def api_login():
    data = request.get_json(silent=True) or {}
    user = verify_user(DB_PATH, (data.get("username") or "").strip(), data.get("password") or "")
    if not user:
        return jsonify({"error": "Identifiants invalides"}), 401
    session.clear()
    session["user"] = user
    return jsonify({"username": user, "suite": core_suite})

@app.post("/api/logout")
def api_logout():
    session.clear()
    return jsonify({"ok": True})

@app.get("/api/me")
@login_required
def api_me():
    return jsonify({"username": session["user"], "suite": core_suite})

@app.post("/api/crypto/mode")
@login_required
def api_crypto_mode():
    global core_suite
    data = request.get_json(silent=True) or {}
    suite = (data.get("suite") or "").upper()
    if suite not in ("AES-GCM", "DES-LAB"):
        return jsonify({"error": "Suite invalide"}), 400
    with lock:
        core_suite = suite
    broadcast_raw({"type": "suite", "suite": core_suite})
    return jsonify({"suite": core_suite})

@app.get("/api/users")
@login_required
def api_users():
    q = request.args.get("q", "")
    return jsonify({"users": list_users(DB_PATH, exclude_user=session["user"], query=q)})

@app.get("/api/conversations")
@login_required
def api_conversations():
    me = session["user"]
    with get_conn(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT sender, recipient, suite, content, created_at
            FROM messages
            WHERE recipient != 'ALL' AND (sender = ? COLLATE NOCASE OR recipient = ? COLLATE NOCASE)
            ORDER BY id DESC
            """,
            (me, me),
        ).fetchall()
    seen = {}
    for r in rows:
        peer = r["recipient"] if r["sender"].lower() == me.lower() else r["sender"]
        if peer.lower() not in seen:
            seen[peer.lower()] = {"peer": peer, "label": peer, "preview": r["content"], "suite": r["suite"]}
    return jsonify({"conversations": list(seen.values())})

@app.get("/api/messages")
@login_required
def api_messages():
    me = session["user"]
    peer = (request.args.get("with") or "ALL").strip()
    with get_conn(DB_PATH) as conn:
        if peer == "ALL":
            rows = conn.execute(
                "SELECT sender, recipient, suite, content, created_at FROM messages WHERE recipient = 'ALL' ORDER BY id DESC LIMIT 80"
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT sender, recipient, suite, content, created_at
                FROM messages
                WHERE (sender = ? COLLATE NOCASE AND recipient = ? COLLATE NOCASE)
                   OR (sender = ? COLLATE NOCASE AND recipient = ? COLLATE NOCASE)
                ORDER BY id DESC LIMIT 80
                """,
                (me, peer, peer, me),
            ).fetchall()
    return jsonify({"messages": [dict(r) for r in reversed(rows)]})

@app.post("/api/crypto/bitflip-test")
@login_required
def api_bitflip():
    data = request.get_json(silent=True) or {}
    res = flip_bit_test(
        plaintext=str(data.get("plaintext") or "test"),
        suite=str(data.get("suite") or core_suite),
        byte_index=int(data.get("byte_index") or 0),
        bit_mask=int(data.get("bit_mask") or 1),
    )
    return jsonify(res)

@sock.route("/ws")
def ws_chat(ws):
    username = session.get("user")
    if not username:
        ws.close(reason=1008)
        return
    with lock:
        clients[ws] = username
    broadcast_raw({"type": "sys", "text": f"{username} connecté"})
    try:
        while True:
            raw = ws.receive()
            if raw is None:
                break
            data = json.loads(raw)
            if data.get("type") != "msg":
                continue
            content = (data.get("content") or "").strip()[:1000]
            if not content:
                continue
            recipient = (data.get("recipient") or "ALL").strip() or "ALL"
            suite = core_suite
            pkg = encrypt_message(content, suite)
            ok, plain = decrypt_payload(pkg)
            if not ok:
                continue
            ts = now_utc()
            with get_conn(DB_PATH) as conn:
                conn.execute(
                    "INSERT INTO messages (sender, recipient, suite, content, created_at) VALUES (?, ?, ?, ?, ?)",
                    (username, recipient, suite, plain, ts),
                )
                conn.commit()
            send_targeted(
                {"type": "msg", "sender": username, "recipient": recipient, "suite": suite, "content": plain, "time": ts},
                username,
                recipient,
            )
    finally:
        with lock:
            clients.pop(ws, None)
        broadcast_raw({"type": "sys", "text": f"{username} déconnecté"})

if __name__ == "__main__":
    init_db(DB_PATH)
    ssl_ctx = (str(CERT_PATH), str(KEY_PATH)) if (CERT_PATH.exists() and KEY_PATH.exists()) else None
    app.run(host="0.0.0.0", port=8444, ssl_context=ssl_ctx, debug=False)
