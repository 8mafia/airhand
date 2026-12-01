<p align="center"><img src="assets/icon.svg" width="96" alt="AirHand"></p>

<h1 align="center">AirHand</h1>
<p align="center"><b>Self-hosted remote desktop with centralized device management</b><br>QUIC · Windows · Linux · Android · browser</p>
<p align="center"><b>English</b> | <a href="README.fa.md">فارسی</a> | <a href="README.zh-CN.md">Upstream Chinese documentation</a></p>

---

> **Development candidate: v0.4.2-rc.2.** This fork adds managed device enrollment, administrator-owned codes, domain/SSL configuration, IP whitelisting and a custom admin URL. Source changes are on the development branch in [PR #2](https://github.com/8mafia/airhand/pull/2). Do not use the older local-code-editing candidate. The production deployment has not been upgraded and official release publication is disabled pending acceptance. Hermes is a deployment hostname, not the product name.

## Overview

AirHand is an MIT-licensed remote desktop project based on [sqlpxc/airhand](https://github.com/sqlpxc/airhand). Both host and controller initiate connections to a self-hosted QUIC relay; a direct peer path can be used when supported by the network. The managed edition adds a separate administration plane and locks the client to its provisioned relay. The same installer can be used on multiple authorized devices without embedding a common device identity or pairing secret.

### What changed in this fork

| Component | Managed edition |
|---|---|
| Device inventory | Stable enrollment ID, reported name, admin label, OS, IP, last seen, policy revision and recent-heartbeat status |
| Enrollment | Pending until an authenticated administrator verifies the ID and approves the device |
| Control code | Administrator-assigned six-digit code (100000–999999); unique; retired codes cannot be reused |
| Pairing code | Administrator-assigned six-digit code; changing it revokes old pairings |
| Client policy | No local custom/random code changes; relay address and certificate pin provisioned at build time |
| Relay | Rejects legacy host registration and client-initiated code release in managed mode; policy acknowledgement before exposing a code |
| Offline devices | Latest policy applied on reconnect; stale or revoked registration closed after periodic check |
| Admin panel | Separate from remote-control Web Console; password authentication, CSRF, revision checks, audit history |
| Domain & SSL | Configure public hostname in panel; Caddy requests and renews Let's Encrypt certificate; status and expiry |
| Admin access | IPv4/IPv6 allowlist, CIDR and inclusive IP ranges; default deny; custom URL path |
| Recovery | Authenticated local TCP 8081 via SSH tunnel, independent of public allowlist/path |
| Docker | Debian slim relay/Web runtime instead of GCR Distroless; optional management and HTTPS overlays |
| Builds | Windows x64, Linux x64/ARM64, Android APK; relay Windows x64/Linux x64/Linux ARM64 |
| Updates | Fork GitHub release repository configured; publication remains gated |

## Downloads and verification

All seven packaging targets passed in [CI run 46742215567](https://github.com/8mafia/airhand/actions/runs/46742215567) (SSL candidate). These are **test artifacts**, not a production release; GitHub login is required to download them.

| v0.4.2-rc.2 artifact | Platform | Download |
|---|---|---|
| Windows installer | x64 | [EXE bundle](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15537409238) |
| Linux package | x64 | [DEB bundle](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15536829929) |
| Linux package | ARM64 | [DEB bundle](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15537993076) |
| Android application | supported Android devices | [APK bundle](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15539955217) |
| Relay server | Windows x64 | [Archive](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15539322975) |
| Relay server | Linux x64 | [Archive](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15537278620) |
| Relay server | Linux ARM64 | [Archive](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15539367780) |

The subsequent [IP/path security CI run 46744170700](https://github.com/8mafia/airhand/actions/runs/46744170700) passed the management/protocol/Web test job: 9 Python management tests, including public routes, recovery, IP/range validation, persistence, lockout, CSRF and domain validation; Rust QUIC integration and workspace tests also passed. All three relay binary jobs passed. Client packaging in that newer run was not yet fully verified at the time of this documentation snapshot. Use the run's actual job conclusions and artifact list for newer results. Artifacts expire; [Releases](https://github.com/8mafia/airhand/releases) is the intended permanent distribution location after approval.

The Android candidate was built without a persistent release keystore. A temporary signing key is not suitable for reliable in-place upgrades. Do not mix managed hosts with the old unmanaged relay or reuse earlier candidate packages for production.

## Architecture

```mermaid
flowchart LR
    H["Managed host"] <-->|"Pinned QUIC UDP 4433"| R["Relay"]
    C["Controller"] <-->|"QUIC UDP 4433"| R
    H -. "Direct path when available" .- C
    R <--> D[("Managed policy and relay databases")]
    A["Admin browser"] -->|"HTTPS TCP 443"| P["Caddy"]
    P -->|"Private Unix socket"| M["Device management"]
    S["SSH tunnel"] -->|"Host loopback TCP 8081"| M
    M <--> D
    W["Web Console (optional)"] <-->|"QUIC"| R
```

The management panel is not the remote-control Web Console. Enrollment is not consent to control a screen. Screen-sharing permissions, end-to-end session authentication and visible session/disconnect controls remain in effect. The administrator necessarily knows centrally assigned pairing codes; the relay distributes them over the pinned connection. Unlike upstream unmanaged mode, do not claim that pairing codes never reach the server.

## Supported platforms

| Platform | Host | Controller | Managed build status |
|---|---|---|---|
| Windows 10/11 x64 | Yes | Yes | CI package built; system service available for all-users installation |
| Linux x64/ARM64 | X11 | Yes | CI DEB built; host software encoding; Wayland host not supported |
| Android 7+ | Screen sharing with system permission | Yes | CI APK built; remote input requires accessibility permission |
| Browser | No | Yes | Separate Docker Web Console; not an admin panel |
| macOS / iOS / iPadOS / Android TV | Upstream capabilities | Upstream capabilities | Not independently accepted for this managed release |

The Linux relay binaries target glibc 2.36 or newer after the Debian 12 toolchain change. Ubuntu 24.04 is compatible. Upstream GPU acceleration, codec availability (AV1/HEVC/H.264), up to 120 fps, audio, clipboard and multi-monitor capabilities depend on platform and hardware; these performance features were not independently benchmarked in the fork. See [platform limitations](docs/limitations.md).

## Installation — isolated test environment first

Requirements: Linux Docker Engine with Compose v2, git, openssl, a reachable relay UDP port, and an authorized SSH account. For public HTTPS, additionally use direct public DNS and free TCP ports 80/443. Do not overwrite or migrate the live relay until backups and rollback have been tested. The commands below target a NEW test checkout on a separate host; the existing Compose file uses a fixed container name and port, so do not run it alongside the production service on the same host without adapting isolation.

```bash
git clone --branch custom/hermes-client https://github.com/8mafia/airhand.git airhand-test
cd airhand-test
umask 077
touch .env
chmod 600 .env
grep -q '^AIRHAND_ADMIN_PASSWORD=' .env || printf 'AIRHAND_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24)" >> .env
install -d -m 700 data/managed data/tls-config
docker compose -f docker-compose.yml -f compose.managed.yml config --quiet
docker compose -f docker-compose.yml -f compose.managed.yml up -d --build
docker compose -f docker-compose.yml -f compose.managed.yml ps
docker compose logs airhand | grep -i fingerprint
```

The password is in the protected root .env file; retrieve it privately on the host. Do not commit .env or publish Compose's resolved configuration. The admin username is **admin**. Use the test relay address and actual certificate fingerprint when building test clients. Preserve the existing relay certificate and private key if upgrading later; replacing the certificate breaks installed pinned clients.

### Open the local management panel

```bash
ssh -N -L 8081:127.0.0.1:8081 'SSH_USER@SERVER_ADDRESS'
```

Open http://127.0.0.1:8081/ locally and authenticate with the admin password. This recovery listener stays on host loopback. Never proxy or publish port 8081 directly to the Internet.

### Enroll and manage a device

1. Install a matching managed client built for the correct relay and certificate fingerprint.
2. Start the host normally; on Android, grant the system screen-sharing permission when starting sharing.
3. Copy the full enrollment ID displayed in the desktop tray or Android share UI and compare it with the pending record in the management panel.
4. Assign a unique control code and a different, unpredictable pairing code for each device, set its admin label, then approve/enable it.
5. Verify the policy revision is acknowledged and the host becomes reachable. First-time remote control still uses normal pairing/authentication.
6. Change codes or disable the device in the panel. Offline devices receive current policy on reconnect. A changed pairing code invalidates previously paired controllers; reconnecting with the same code does not clear a pairing lockout. Local stop, disconnect and revocation of paired controllers remain available.

The client cannot choose a control or pairing code, regenerate one, or change the provisioned relay through app settings. An OS administrator can still uninstall or modify software; this is not a tamper-proof endpoint management product.

### Configure public domain and SSL

```bash
docker compose -f docker-compose.yml -f compose.managed.yml -f compose.https.yml config --quiet
docker compose -f docker-compose.yml -f compose.managed.yml -f compose.https.yml up -d --build
```

- Point the public DNS A/AAAA record at the deployment host; remove stale AAAA records and use DNS Only rather than CDN proxying.
- Allow incoming TCP 80/443 for ACME and HTTPS. Check that no existing reverse proxy occupies these ports.
- In the local management panel, open **Admin access** and enter allowed source IPs and the desired path first. Public access defaults to deny-all.
- In **Domain & SSL**, enter the hostname only (e.g. airhand.example.com), then select **Save domain & issue SSL**.
- Caddy requests and renews the Let's Encrypt certificate; refresh the panel to inspect verified certificate status and expiry. Live DNS/ACME validation is required. The panel certificate is separate from the UDP relay certificate/pin.
- The resulting public URL is https://airhand.example.com/admin unless a custom path is configured.

### Configure admin IP whitelist and URL

In **Admin access**, set the custom path and allowed IP addresses. Example (documentation addresses only; replace them with actual authorized addresses):

```text
192.0.2.10
198.51.100.0/24
192.0.2.20-192.0.2.50
2001:db8::1
2001:db8::/48
```

IPv4/IPv6, CIDRs and inclusive ranges are supported; separate entries by newline, comma, space or semicolon. Up to 256 normalized networks; /0 and combined unrestricted networks are rejected. An empty list denies all public access. A custom non-root path such as /noc/private-admin is supported; all public management form routes follow it. Changes persist in SQLite and apply without restarting containers. Public administrators cannot exclude their own current address in a save; use SSH recovery for that.

| Request | Response |
|---|---|
| IP not allowed | 403 |
| Allowed IP, incorrect/old path | 404 |
| Allowed IP, correct path, no valid credentials | 401 |
| Allowed IP, correct path, valid credentials | Access |
| Write with invalid CSRF | 403 |

Caddy overwrites the dedicated source-IP header and connects over a private Unix socket. Arbitrary X-Forwarded-For headers are not trusted. Use direct DNS; verify real source IP preservation with Docker networking (particularly IPv6). Do not whitelist shared CDN addresses. The custom path is not a replacement for authentication. The recovery listener and dedicated Docker management network must remain trusted. The whitelist applies only to the management panel, not the relay or separate Web Console.

### Optional Web Console

```bash
cd web
umask 077
touch .env
chmod 600 .env
grep -q '^AIRHAND_WEB_PASSWORD=' .env || printf 'AIRHAND_WEB_PASSWORD=%s\n' "$(openssl rand -hex 24)" >> .env
# Set AIRHAND_SERVER and AIRHAND_SERVER_FP in web/.env for your actual relay.
docker compose up -d --build
```

Web Console uses TCP 8080 by default and has a separate password and certificate. Do not expose it without authentication and appropriate network protection. The managed admin domain, SSL, path and whitelist do not configure this separate service.

## Configuration and persistence

| Setting / path | Purpose |
|---|---|
| AIRHAND_SERVER / AIRHAND_SERVER_FP | Build-time relay UDP address and certificate SHA-256 pin |
| AIRHAND_UPDATE_REPO | Fork update repository (8mafia/airhand) |
| AIRHAND_ADMIN_PASSWORD | Management password, at least 16 characters, root .env |
| AIRHAND_MANAGED_DB | Management SQLite database inside container |
| AIRHAND_DB | Relay binding database |
| AIRHAND_TLS_DIR / AIRHAND_PUBLIC_SOCKET | HTTPS configuration directory / internal Unix socket |
| AIRHAND_WEB_PASSWORD | Separate Web Console password |
| data/cert.pem, data/key.pem, data/airhand.db | Original relay identity and bindings; preserve them |
| data/managed/devices.db | Devices, pairing policy, access policy and audit; sensitive |
| data/managed/relay-codes.db | Managed relay ownership/bindings |
| data/tls-config/ | Requested domain and proxy status |
| airhand-acme / airhand-caddy-config | Persistent Caddy ACME certificates, keys and config |

Default client relay in this fork is provisioned in source/CI; see config and workflow for the actual endpoint and pin. Never put passwords, tokens, private keys or signing keys in Git. For isolated tests override the compiled address/pin with the test values. Back up the entire persistent data set securely with services stopped or using consistent SQLite backups, including the Caddy volumes; a copied live SQLite file alone may omit WAL transactions.

| Port | Purpose |
|---|---|
| UDP 4433 | QUIC relay |
| TCP 80/443 | Optional Caddy ACME and HTTPS |
| TCP 8081 | Admin recovery, host loopback only |
| TCP 8080 | Optional Web Console, separately secured |

## Build from source and release

For desktop, install the prerequisites from [Building](docs/building.md) (Rust, Node.js and platform dependencies), then set AIRHAND_SERVER and AIRHAND_SERVER_FP for the intended deployment. For example on Linux:

```bash
cd client
npm ci
export AIRHAND_SERVER=relay.example.com:4433
export AIRHAND_SERVER_FP='REPLACE_WITH_ACTUAL_64_HEX_FINGERPRINT'
export AIRHAND_UPDATE_REPO=8mafia/airhand
npm run tauri build
```

In Windows PowerShell, use $env:AIRHAND_SERVER, $env:AIRHAND_SERVER_FP and $env:AIRHAND_UPDATE_REPO instead of export. Desktop bundles are under client/src-tauri/target/release/bundle/. For Android, follow [Android build instructions](docs/building.md#android-apk). Use the same reviewed revision for relay, hosts, controllers and Web Console. The managed extension is not interoperable with old unmanaged hosts just because the protocol version number matches.

GitHub Actions uses [release.yml](.github/workflows/release.yml). Permanent Android signing requires repository Actions secrets ANDROID_KEYSTORE_BASE64, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS, ANDROID_KEY_PASSWORD. Store them securely and back up the keystore offline. Publication remains intentionally disabled until the security and deployment acceptance gate is cleared.

## Security and operations

- TLS 1.3/QUIC relay pinning; end-to-end session encryption; local screen-sharing permission and active-session visibility remain. A browser controller terminates E2E encryption on the Web Console service.
- Per-device enrollment credentials are distinct from public enrollment IDs and from control codes. Verify the ID out of band before approval. Do not approve unknown devices.
- Centrally managed pairing codes are sensitive and stored in the management database; filesystem permissions and TLS protect them, not application-level encryption at rest. Secure backups accordingly.
- The server rejects legacy registration and user-requested code regeneration in managed mode. Policy revision acknowledgement and periodic checks control reachability. Retired codes cannot be reused.
- Password authentication, IP filtering, CSRF, strict path matching, revision checks and audit history protect management operations. No Docker socket or public Caddy admin API is exposed.
- Use unique strong admin/Web passwords and unique unpredictable per-device pairing codes. A custom URL alone provides no access-control guarantee.
- Before a production migration, test real source IP forwarding, actual ACME issuance and renewal, local recovery, all three client platforms, reconnect, disable/re-enable, lockout, session termination and rollback. Validate that any existing direct session is terminated as expected under revocation; the CI relay test is not a substitute for all physical-client scenarios.
- Preserve the original certificate and binding DB. Managed mode uses a new binding DB, so existing hosts require enrollment and approval. Never run two relay processes against the same writable data.

## Changelog — managed fork

| Stage | Changes |
|---|---|
| v0.4.2-rc.1 (superseded) | Relay/pin defaults, Debian runtime images, client packaging CI. Local custom code proposal withdrawn. |
| v0.4.2-rc.2 — managed | Management DB/panel, enrollment, administrator-only code policy, client restrictions, QUIC acknowledgement/revocation tests. |
| v0.4.2-rc.2 — HTTPS | Domain UI, automatic ACME SSL, persistent Caddy storage, relay Linux build moved to Debian 12 toolchain. |
| v0.4.2-rc.2 — access control | Default-deny IP whitelist, custom admin path, secure proxy/recovery separation, lockout prevention, persistent audit and automated HTTP tests. |

## Documentation and source

- [Managed deployment and acceptance](docs/managed.md)
- [Upstream usage](docs/usage.md), [deployment](docs/deploy.md), [Android](docs/android.md), [architecture](docs/architecture.md), [security](docs/security.md), [development](docs/development.md)
- [Pull Request #2](https://github.com/8mafia/airhand/pull/2), [Actions](https://github.com/8mafia/airhand/actions), [Releases](https://github.com/8mafia/airhand/releases)

Upstream documentation describes the original unmanaged behavior; where it conflicts, this README and managed deployment documentation take precedence for the fork.

| Directory | Role |
|---|---|
| management/ | Admin UI, access policy, domain/SSL, tests and proxy startup |
| server/ | Relay, managed policy, SQLite integration |
| crates/ | Rust protocol, link, mobile core |
| client/ | Tauri/Rust + React desktop client |
| android/ | Kotlin/Compose + JNI client |
| web/ | Browser controller service |
| ios/ | Upstream mobile source, not a managed release target |

## License

[MIT](LICENSE). Original project: [sqlpxc/airhand](https://github.com/sqlpxc/airhand).
