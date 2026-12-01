"""AirHand management panel. Intended for access through a local SSH tunnel.

The relay, not the browser, authenticates device identities. Admin changes are
transactional; credentials and pairing codes are never written to access logs.
"""
import base64
import hashlib
import hmac
import html
import os
import re
import secrets
import socketserver
import stat
import threading
import sqlite3
import time
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
import domain_tls
import access_policy

SCHEMA = Path(__file__).with_name("schema.sql")
if not SCHEMA.exists():
    SCHEMA = Path(__file__).resolve().parents[1] / "server/src/managed_schema.sql"

DEVICE_ID = re.compile(r"[0-9a-f]{64}")
CONTROL = re.compile(r"[1-9][0-9]{5}")
PAIRING = re.compile(r"[0-9]{6}")


def db_open(path):
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=5000")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    return db


def initialize(path):
    path = Path(path)
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with closing(db_open(path)) as db:
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
        db.executescript(access_policy.SCHEMA)
    os.chmod(path, 0o600)


def update_device(db, fields):
    """Only call after authenticating the administrator and validating CSRF."""
    device_id = fields["device_id"]
    revision = int(fields["revision"])
    label = fields.get("label", "").strip()
    if not DEVICE_ID.fullmatch(device_id) or len(label) > 80:
        raise ValueError("Invalid device or label")
    action = fields.get("action")
    if action not in ("assign", "disable"):
        raise ValueError("Invalid operation")
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("SELECT * FROM devices WHERE id=?", (device_id,)).fetchone()
        if row is None:
            raise ValueError("Device no longer exists")
        if revision != row["revision"]:
            raise ValueError("Another administrator changed this device. Reload and retry.")
        if action == "disable":
            code, pairing, enabled = row["control_code"], row["pairing_code"], 0
            label = row["label"]
        else:
            entered_code = fields.get("control_code", "")
            if not CONTROL.fullmatch(entered_code):
                raise ValueError("Control code must be six digits, starting with 1–9.")
            code = int(entered_code)
            entered_pairing = fields.get("pairing_code", "")
            if entered_pairing and not PAIRING.fullmatch(entered_pairing):
                raise ValueError("Pairing code must contain exactly six digits.")
            pairing = entered_pairing or row["pairing_code"]
            if not pairing:
                raise ValueError("A pairing code is required for a new device.")
            if code != row["control_code"]:
                if not entered_pairing or entered_pairing == row["pairing_code"]:
                    raise ValueError("Changing the control code requires a new pairing code.")
                # Never reuse a previous code, including for the same device:
                # old controller references must not silently become valid again.
                try:
                    db.execute("INSERT INTO used_control_codes(code,device_id) VALUES(?,?)", (code, device_id))
                except sqlite3.IntegrityError:
                    raise ValueError("This control code is already assigned or retired.") from None
            enabled = 1
        if (code, pairing, enabled, label) == (row["control_code"], row["pairing_code"], row["enabled"], row["label"]):
            db.execute("ROLLBACK")
            return False
        next_revision = revision + 1
        db.execute("""UPDATE devices SET control_code=?, pairing_code=?, enabled=?,
                      label=?, revision=?, applied_revision=-1, last_online=NULL WHERE id=?""",
                   (code, pairing, enabled, label, next_revision, device_id))
        db.execute("INSERT INTO audit(at,device_id,action,old_code,new_code,revision) VALUES(?,?,?,?,?,?)",
                   (int(time.time()), device_id, action, row["control_code"], code, next_revision))
        db.execute("COMMIT")
        return True
    except Exception:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def page(db, csrf, notice="", tls_dir=None, base="", source=None):
    now = int(time.time())
    rows = db.execute("SELECT * FROM devices ORDER BY first_seen DESC LIMIT 1000").fetchall()
    history = db.execute("SELECT * FROM audit ORDER BY seq DESC LIMIT 100").fetchall()
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AirHand | Device Management</title>
<style>
body{font:15px system-ui,sans-serif;max-width:1180px;margin:36px auto;padding:0 18px;color:#17233a;background:#f6f8fb}
h1{font-size:26px;margin:0}h2{font-size:18px;margin-top:30px}
.sub{color:#576579;margin:8px 0 24px}.card{background:white;border:1px solid #dfe5ec;border-radius:10px;padding:18px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
label{display:block;color:#445267;font-size:12px}textarea,input{box-sizing:border-box;width:100%;padding:9px;border:1px solid #c5ceda;border-radius:6px;margin-top:4px}
button{border:0;border-radius:6px;background:#075985;color:white;padding:10px 15px;cursor:pointer;margin:8px 6px 0 0}
button.danger{background:#9f1239}.meta{color:#586477;font-size:13px;overflow-wrap:anywhere}
code{font-size:12px}table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:9px;border-bottom:1px solid #e1e6ed}
.notice{color:#9f1239}.status{font-weight:600}
</style><main><h1>AirHand — Device Management</h1>
<p class="sub">Administrator-only code assignment. Confirm a device's enrollment ID locally before approval.
Existing sharing permissions and end-to-end authentication still apply.</p>''']
    if notice:
        parts.append(f'<p class="notice">{esc(notice)}</p>')
    admin_path, networks, revision = access_policy.load(db)
    net_text = esc("\n".join(networks))
    parts.append(f'''<h2>Admin access</h2><section class="card">
<p class="meta">Public access is denied unless the client IP matches this list. An empty list blocks all public access. Local SSH recovery remains available with the admin password.</p>
<p class="meta">Current connection: {esc(source or "Local recovery")} · Public path: <code>{esc(admin_path)}</code></p>
<form method="post" action="{esc(base)}/access">
<input type="hidden" name="csrf" value="{esc(csrf)}"><input type="hidden" name="revision" value="{revision}">
<label>Custom admin path<input name="admin_path" required maxlength="160" value="{esc(admin_path)}"></label>
<label>Allowed IP addresses / CIDR / ranges<textarea name="networks" rows="6" maxlength="16384" placeholder="203.0.113.10&#10;198.51.100.0/24&#10;2001:db8::/48">{net_text}</textarea></label>
<p class="meta">One entry per line; commas also accepted. Examples: 192.0.2.10-192.0.2.20 or 2001:db8::1. Entries are normalized to CIDR.</p>
<button type="submit">Save access policy</button></form></section>''')
    if tls_dir is not None:
        tls = domain_tls.status(tls_dir)
        parts.append(f'''<h2>Domain &amp; SSL</h2><section class="card">
<p class="meta">SSL status: <strong>{esc(tls["state"])}</strong><br>
Certificate expiration: {esc(tls["expires"] or "—")}</p>
<form method="post" action="{esc(base)}/domain">
<input type="hidden" name="csrf" value="{esc(csrf)}">
<label>Management domain<input name="domain" maxlength="253" required placeholder="airhand.example.com" value="{esc(tls["domain"])}"></label>
<p class="meta">Point the DNS record to this server and open TCP 80/443. A public certificate will be requested and renewed automatically. Keep the local SSH tunnel available while changing domains.</p>
<button type="submit">Save domain &amp; issue SSL</button></form></section>''')
    parts.append(f"<h2>Devices ({len(rows)})</h2>")
    for r in rows:
        recent = r["last_online"] is not None and r["last_online"] >= now - 12
        applied = r["applied_revision"] == r["revision"]
        status = "Pending approval" if r["control_code"] is None else (
            "Disabled" if not r["enabled"] else ("Online · applied" if recent and applied else "Offline / awaiting policy"))
        parts.append(f'''<section class="card"><strong>{esc(r["label"] or r["reported_name"] or "Unnamed device")}</strong>
<span class="status"> — {esc(status)}</span>
<p class="meta">Reported name: {esc(r["reported_name"])} · {esc(r["os"])} · {esc(r["ip"])} · Last seen: {esc(time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(r["last_seen"])))}
<br>Enrollment ID: <code>{esc(r["id"])}</code><br>Policy revision: {r["revision"]} · Applied: {r["applied_revision"]}</p>
<form method="post" action="{esc(base)}/device">
<input type="hidden" name="csrf" value="{esc(csrf)}"><input type="hidden" name="device_id" value="{esc(r["id"])}">
<input type="hidden" name="revision" value="{r["revision"]}">
<div class="grid"><label>Admin label<input name="label" maxlength="80" value="{esc(r["label"])}"></label>
<label>Control code<input name="control_code" inputmode="numeric" pattern="[1-9][0-9]{{5}}" maxlength="6" value="{esc(r["control_code"])}"></label>
<label>New pairing code<input type="password" name="pairing_code" inputmode="numeric" pattern="[0-9]{{6}}" maxlength="6" autocomplete="new-password" placeholder="{'Leave blank to keep' if r["pairing_code"] else 'Required'}"></label></div>
<button name="action" value="assign">Assign / Enable</button>
<button class="danger" name="action" value="disable" formnovalidate>Disable</button></form></section>''')
    if not rows:
        parts.append('<p class="sub">No devices enrolled. Start an authorized managed client to create a pending record.</p>')
    parts.append("<h2>Audit history</h2><table><thead><tr><th>UTC</th><th>Device</th><th>Action</th><th>Old / new code</th><th>Revision</th></tr></thead><tbody>")
    for r in history:
        parts.append(f'<tr><td>{esc(time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(r["at"])))}</td><td><code>{esc(r["device_id"][:16])}</code></td><td>{esc(r["action"])}</td><td>{esc(r["old_code"])} / {esc(r["new_code"])}</td><td>{r["revision"]}</td></tr>')
    parts.append("</tbody></table></main></html>")
    return "".join(parts).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    server_version = "AirHandAdmin"
    sys_version = ""

    def log_message(self, fmt, *args):
        # Never log query strings, headers, request bodies, passwords or codes.
        return

    def send_common(self, code, body=b"", content_type="text/html; charset=utf-8", extra=()):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def authorized(self):
        try:
            auth = self.headers.get("Authorization", "")
            scheme, encoded = auth.split(" ", 1)
            raw = base64.b64decode(encoded, validate=True)
            actual = hashlib.sha256(raw).digest()
            valid = scheme.lower() == "basic" and hmac.compare_digest(actual, self.server.auth_hash)
        except (ValueError, TypeError):
            valid = False
        if not valid:
            time.sleep(0.5)
            self.send_common(401, b"Administrator authentication required", "text/plain", (("WWW-Authenticate", 'Basic realm="AirHand Management", charset="UTF-8"'),))
        return valid

    def route(self, method):
        # Only the filesystem-protected Unix listener is public. Headers from
        # the recovery TCP listener never affect identity or authorization.
        public = getattr(self.server, "public", False)
        self.base, self.source = "", None
        if public:
            values = self.headers.get_all("X-AirHand-Client-IP") or []
            if len(values) != 1:
                self.send_common(403, b"Forbidden", "text/plain")
                return None
            self.source = values[0]
            try:
                with closing(db_open(self.server.db_path)) as db:
                    self.base, networks, _ = access_policy.load(db)
            except (sqlite3.Error, ValueError, TypeError):
                self.send_common(503, b"Access policy unavailable", "text/plain")
                return None
            if not access_policy.allowed(networks, self.source):
                self.send_common(403, b"Forbidden", "text/plain")
                return None
        routes = {self.base or "/": "home"} if method == "GET" else {
            self.base + "/device": "device", self.base + "/domain": "domain",
            self.base + "/access": "access",
        }
        route = routes.get(self.path)
        if route is None:
            self.send_common(404, b"Not found", "text/plain")
            return None
        return route if self.authorized() else None

    def do_GET(self):
        if self.route("GET") is None:
            return
        try:
            with closing(db_open(self.server.db_path)) as db:
                self.send_common(200, page(db, self.server.csrf, tls_dir=getattr(self.server, "tls_dir", None), base=self.base, source=self.source))
        except sqlite3.Error:
            self.send_common(503, b"Management database unavailable", "text/plain")

    def do_POST(self):
        route = self.route("POST")
        if route is None:
            return
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            self.send_common(415, b"Unsupported content type", "text/plain")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                raise ValueError("Invalid request size")
            params = parse_qs(self.rfile.read(size).decode("utf-8"), keep_blank_values=True, max_num_fields=8, strict_parsing=True)
            if any(len(v) != 1 for v in params.values()):
                raise ValueError("Duplicate form field")
            fields = {k: v[0] for k, v in params.items()}
            if not hmac.compare_digest(fields.pop("csrf", ""), self.server.csrf):
                self.send_common(403, b"Invalid CSRF token", "text/plain")
                return
            if route == "domain":
                if set(fields) != {"domain"}:
                    raise ValueError("Invalid domain request")
                domain_tls.save_domain(getattr(self.server, "tls_dir", "/nonexistent"), fields["domain"])
            elif route == "access":
                with closing(db_open(self.server.db_path)) as db:
                    new_path = access_policy.save(db, fields, self.source)
                if self.source is not None:
                    self.base = new_path
            else:
                with closing(db_open(self.server.db_path)) as db:
                    update_device(db, fields)
            self.send_common(303, extra=(("Location", self.base or "/"),))
        except (ValueError, KeyError) as e:
            # Error messages must not echo any submitted field value.
            if route in ("domain", "access"):
                with closing(db_open(self.server.db_path)) as db:
                    self.send_common(400, page(db, self.server.csrf, "Invalid domain or HTTPS proxy not enabled." if route == "domain" else "Invalid access policy, stale revision, or your current IP would be blocked. Check the entries or use SSH recovery.", tls_dir=getattr(self.server, "tls_dir", None), base=self.base, source=self.source))
                return
            with closing(db_open(self.server.db_path)) as db:
                self.send_common(400, page(db, self.server.csrf, "Invalid or conflicting assignment. Reload, check the device and choose unused codes." if not isinstance(e, ValueError) else str(e) if str(e).startswith(("Control code", "Pairing code", "A pairing", "Changing", "This control", "Another administrator", "Device no", "Invalid device", "Invalid operation")) else "Invalid request.", tls_dir=getattr(self.server, "tls_dir", None), base=self.base, source=self.source))
        except sqlite3.Error:
            self.send_common(503, b"Management database unavailable", "text/plain")


def main():
    os.umask(0o077)
    password = os.environ.get("AIRHAND_ADMIN_PASSWORD", "")
    if len(password) < 16:
        raise SystemExit("Set AIRHAND_ADMIN_PASSWORD to a strong password of at least 16 characters")
    path = os.environ.get("AIRHAND_MANAGED_DB", "/managed/devices.db")
    initialize(path)
    server = ThreadingHTTPServer(("0.0.0.0", 8081), Handler)
    server.db_path = path
    server.auth_hash = hashlib.sha256(("admin:" + password).encode()).digest()
    server.csrf = secrets.token_urlsafe(32)
    server.tls_dir = os.environ.get("AIRHAND_TLS_DIR", "/tls")
    public_socket = os.environ.get("AIRHAND_PUBLIC_SOCKET", "")
    public = None
    if public_socket:
        sock = Path(public_socket)
        sock.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        sock.parent.chmod(0o700)
        if sock.exists():
            if not stat.S_ISSOCK(sock.lstat().st_mode):
                raise SystemExit("Public admin socket path is not a socket")
            sock.unlink()
        class PublicServer(socketserver.ThreadingUnixStreamServer):
            daemon_threads = True
        public = PublicServer(str(sock), Handler)
        sock.chmod(0o600)
        public.public = True
        for attr in ("db_path", "auth_hash", "csrf", "tls_dir"):
            setattr(public, attr, getattr(server, attr))
        threading.Thread(target=public.serve_forever, daemon=True).start()
    print("AirHand recovery panel listening on container port 8081; publish only to loopback", flush=True)
    try:
        server.serve_forever()
    finally:
        if public is not None:
            public.shutdown()
            public.server_close()
            Path(public_socket).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
