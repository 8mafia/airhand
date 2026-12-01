"""Persistent public admin access policy. Recovery access is a separate listener."""
import ipaddress
import json
import re
import time

PATH = re.compile(r"/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*")
MAX_ENTRIES = 256
SCHEMA = """
CREATE TABLE IF NOT EXISTS admin_access (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
    path TEXT NOT NULL,
    networks TEXT NOT NULL,
    revision INTEGER NOT NULL
);
INSERT OR IGNORE INTO admin_access VALUES(1, '/admin', '[]', 0);
CREATE TABLE IF NOT EXISTS admin_access_audit (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    at INTEGER NOT NULL,
    source TEXT NOT NULL,
    old_path TEXT NOT NULL,
    new_path TEXT NOT NULL,
    old_networks TEXT NOT NULL,
    new_networks TEXT NOT NULL
);
"""

def path_value(value):
    value = value.strip()
    if not value.startswith("/"):
        value = "/" + value
    if len(value) > 160 or not PATH.fullmatch(value):
        raise ValueError("Use a non-root path with letters, digits, hyphens, underscores and optional subpaths.")
    return value

def address(value):
    if "%" in value:
        raise ValueError("Scoped IP addresses are not supported.")
    ip = ipaddress.ip_address(value)
    return ip.ipv4_mapped if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped else ip

def networks_value(value):
    if len(value) > 16384:
        raise ValueError("Whitelist is too large.")
    result = set()
    for entry in re.split(r"[\s,;]+", value.strip()):
        if not entry:
            continue
        if "%" in entry:
            raise ValueError("Scoped IP addresses are not supported.")
        if "-" in entry:
            first, last = map(address, entry.split("-", 1))
            if first.version != last.version or first > last:
                raise ValueError("Invalid IP range.")
            nets = ipaddress.summarize_address_range(first, last)
        elif "/" in entry:
            net = ipaddress.ip_network(entry, strict=False)
            # Do not silently interpret IPv4-mapped IPv6 CIDRs as native IPv6.
            if net.version == 6 and net.subnet_of(ipaddress.ip_network("::ffff:0:0/96")):
                raise ValueError("Use an IPv4 CIDR instead of a mapped IPv6 CIDR.")
            nets = (net,)
        else:
            ip = address(entry)
            nets = (ipaddress.ip_network(ip),)
        for net in nets:
            if net.prefixlen == 0:
                raise ValueError("An unrestricted /0 network is not allowed.")
            result.add(net)
            if len(result) > MAX_ENTRIES:
                raise ValueError("Maximum 256 normalized networks.")
    collapsed = []
    for version in (4, 6):
        collapsed.extend(ipaddress.collapse_addresses(n for n in result if n.version == version))
    if any(n.prefixlen == 0 for n in collapsed):
        raise ValueError("An unrestricted network is not allowed.")
    return tuple(str(n) for n in collapsed)

def allowed(networks, source):
    try:
        ip = address(source)
        return any(ip in ipaddress.ip_network(net) for net in networks)
    except (ValueError, TypeError):
        return False

def load(db):
    row = db.execute("SELECT path,networks,revision FROM admin_access WHERE singleton=1").fetchone()
    if row is None:
        raise ValueError("Missing admin access policy.")
    path, raw, revision = row
    if not isinstance(raw, str) or not isinstance(revision, int) or revision < 0:
        raise ValueError("Invalid admin access policy.")
    entries = json.loads(raw)
    if not isinstance(entries, list) or not all(isinstance(n, str) for n in entries):
        raise ValueError("Invalid admin access networks.")
    return path_value(path), networks_value("\n".join(entries)), revision

def save(db, fields, source=None):
    if set(fields) != {"admin_path", "networks", "revision"}:
        raise ValueError("Invalid access policy fields.")
    new_path = path_value(fields["admin_path"])
    new_nets = networks_value(fields["networks"])
    revision = int(fields["revision"])
    if source is not None and not allowed(new_nets, source):
        raise ValueError("This would block your current IP. Use local SSH recovery to make that change.")
    db.execute("BEGIN IMMEDIATE")
    try:
        old_path, old_nets, old_revision = load(db)
        if revision != old_revision:
            raise ValueError("Access policy changed. Reload and retry.")
        if (new_path, new_nets) != (old_path, old_nets):
            db.execute("UPDATE admin_access SET path=?,networks=?,revision=revision+1 WHERE singleton=1",
                       (new_path, json.dumps(new_nets)))
            db.execute("INSERT INTO admin_access_audit(at,source,old_path,new_path,old_networks,new_networks) VALUES(?,?,?,?,?,?)",
                       (int(time.time()), source or "local SSH recovery", old_path, new_path,
                        json.dumps(old_nets), json.dumps(new_nets)))
        db.execute("COMMIT")
        return new_path
    except Exception:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
