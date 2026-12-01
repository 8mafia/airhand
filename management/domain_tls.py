"""Validated, declarative HTTPS configuration; no shell or Docker access."""
import ipaddress
import json
import os
import re
import socket
import ssl
import tempfile
from pathlib import Path

LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")

def normalize_domain(value):
    name = value.strip().lower().removesuffix(".")
    if len(name) > 253 or not all(LABEL.fullmatch(p) for p in name.split(".")) or "." not in name:
        raise ValueError("Enter a public DNS hostname without scheme, port or path.")
    if not name.split(".")[-1][0].isalpha() or name.endswith((".localhost", ".local", ".internal", ".invalid", ".test", ".example", ".onion", ".home.arpa")):
        raise ValueError("A public DNS hostname is required.")
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return name
    raise ValueError("A hostname, not an IP address, is required.")

def requested(directory):
    try:
        return normalize_domain((Path(directory) / "domain").read_text(encoding="ascii"))
    except (OSError, ValueError):
        return ""

def save_domain(directory, value):
    directory = Path(directory)
    name = normalize_domain(value)
    if not directory.is_dir():
        raise ValueError("HTTPS proxy is not enabled. Start the optional HTTPS deployment first.")
    if requested(directory) == name:
        return name
    fd, temp = tempfile.mkstemp(prefix=".domain-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(name + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, directory / "domain")
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return name

def status(directory):
    if not Path(directory).is_dir():
        return {"domain": "", "state": "HTTPS proxy not enabled", "expires": ""}
    name = requested(directory)
    if not name:
        return {"domain": "", "state": "Not configured", "expires": ""}
    try:
        result = json.loads((Path(directory) / "status.json").read_text())
    except (OSError, ValueError):
        result = {}
    if result.get("domain") != name:
        return {"domain": name, "state": "Pending proxy configuration", "expires": ""}
    if result.get("state") != "loaded":
        return {"domain": name, "state": "Proxy configuration failed; check proxy logs", "expires": ""}
    try:
        # Connect only to the fixed, local Compose service, never to a user-provided URL.
        context = ssl.create_default_context()
        with socket.create_connection(("airhand-https", 443), timeout=2) as raw:
            with context.wrap_socket(raw, server_hostname=name) as conn:
                cert = conn.getpeercert()
        return {"domain": name, "state": "Valid trusted certificate", "expires": cert.get("notAfter", "")}
    except (OSError, ssl.SSLError):
        return {"domain": name, "state": "Certificate pending or unavailable; check DNS and ACME logs", "expires": ""}
