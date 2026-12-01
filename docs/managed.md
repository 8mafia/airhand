# Managed AirHand
Status: development candidate; do not publish or deploy before acceptance.

AirHand is the product name. Hermes is only the deployment host's hostname.

## Owner requirements
* Only the authenticated administrator chooses or changes each enrolled device's control code and pairing code.
* No local custom-code form or random-code regeneration in managed clients.
* New devices remain pending until explicitly approved and assigned a code.
* Stable device identity independent of IP address, hostname and control code. Device enrollment is not authorization to control its screen.
* Existing remote-control notices, local disconnect/stop controls, platform permission prompts, end-to-end identity verification, and pairing failure lockouts remain.
* Central policy is authoritative; never trust a client-supplied desired control code.
* The same installer is usable on multiple devices without embedding a common device credential or pairing secret.

## Release gate
The prior local code editing candidate is superseded. Do not merge or publish until managed registration, server-side enforcement, device UI restrictions, policy sync, collision rejection, and Windows/Linux/Android end-to-end acceptance are verified. No changes to the running deployment are authorized by this source change.

## Implemented candidate architecture

The managed relay accepts stable per-device enrollment credentials only over a certificate-pinned connection. It rejects legacy host registration in managed mode. A newly seen identity is pending and cannot receive incoming remote-control sessions. An administrator must compare the enrollment ID shown on the local client with the ID on the management page before approval; hostname and IP are display metadata, not trusted identity.

The approved policy is delivered over the relay's QUIC connection. The host applies the pairing policy and acknowledges its revision before the relay makes the assigned control code reachable. The managed relay rejects client-originated release/regeneration. When a policy changes, a short periodic check closes stale registrations and the client reconnects to receive the new policy. Offline clients receive the latest policy upon reconnection. The management page reports acknowledged revisions and a recent-heartbeat status (not instantaneous presence). Control codes are never reassigned once retired. Updating the pairing code revokes previously paired controllers and resets pairing failures only for a different code; reconnecting with the same code does not unlock a failed-pairing lockout.

Desktop and Android managed builds use the baked-in relay address and fingerprint and do not accept local code-changing actions. The host can still stop sharing, disconnect controllers, revoke paired controllers, and use existing local permissions and visible session indicators. Android enrollment occurs when the host is started with the user's normal screen-sharing permission; it does not start capture or sharing in the background.

The admin panel is separate from the existing remote-control Web Console. It listens on container port 8081, published to loopback only. Access through an authenticated SSH tunnel; do not expose this HTTP endpoint directly to the Internet. The admin password is separate from the Web Console password. Management changes are transactional, with duplicate-code rejection, optimistic revision checks, CSRF validation and audit history. The database is on a dedicated persistent volume. The relay administrator necessarily knows the centrally configured pairing codes; these are stored in the management DB and transmitted over the pinned TLS connection. Protect the DB and its backups as secrets. Device private keys and enrollment credentials are not displayed in the panel. This design does not claim that a malicious administrator/root user on a client cannot alter its software; server-side ownership still governs the assigned control code.

## Isolated deployment (after successful CI and acceptance only)

Do not run the new relay against a live deployment before backing up and verifying the existing certificate and databases. The overlay uses a separate managed binding DB, preserving the old one; devices will need explicit approval. Retain the original certificate to keep the compiled fingerprint valid.

On a **test** checkout of the reviewed revision, prepare a protected environment file at the project root (not web/.env):
```bash
umask 077
printf 'AIRHAND_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24)" > .env
chmod 600 .env
install -d -m 700 data/managed
docker compose -f docker-compose.yml -f compose.managed.yml config --quiet
docker compose -f docker-compose.yml -f compose.managed.yml up -d --build
```

Do not overwrite an existing .env; add the setting to it instead. For testing on a separate host use a test relay address and its own certificate pin at build time. Do not bind a second relay to the production port or share its writable database.

From your administration workstation, connect with the appropriate authorized SSH account:
```bash
ssh -N -L 8081:127.0.0.1:8081 <authorized-ssh-user>@<server-address>
```

Open http://127.0.0.1:8081 in your browser and authenticate as admin with the password configured above. Start an authorized managed client, verify its local enrollment ID, assign its control and pairing codes in the panel, and verify that the displayed revision is acknowledged. Use a unique random pairing code per device. Do not enter the admin password or enrollment credentials on client devices.

## Acceptance still required

- Pending device cannot be controlled; two distinct devices cannot claim the same admin-assigned code.
- A legacy or modified client cannot request a different code via Register/Release.
- Windows/Linux/Android client shows the enrollment ID and cannot change its code or relay via app settings.
- Admin assignment and reassignment apply after reconnect, including when a device was offline.
- Disabled device stops accepting connections; previous pairing authorization is revoked after a changed pairing code.
- Lockout and local disconnect/stop work. Validate E2E identity checks and Android screen-sharing permission prompts.
- Test restart/persistence, invalid credentials, network outage and rollback on isolated data.
- Verify signed Android installer and all Windows/Linux build artifacts. Publication is disabled until these checks are reviewed.

## Optional public HTTPS for the management panel

Keep the original loopback management port as recovery access. In an isolated deployment, enable the optional overlay with `docker compose -f docker-compose.yml -f compose.managed.yml -f compose.https.yml up -d --build`. Before starting, make sure TCP 80/443 are free and reachable, and create `data/tls-config` with mode 0700. Set the intended public DNS A/AAAA records to this host (remove stale AAAA). Through the existing SSH tunnel open the management UI, enter a domain in **Domain & SSL**, and click **Save domain & issue SSL**. Caddy validates the configuration, requests a Let's Encrypt certificate and renews it automatically. Refresh the panel to see verified certificate status and expiry. The browser certificate is independent from UDP 4433 relay pinning; do not replace the relay certificate. This feature manages the admin panel hostname only, not the separate Web Console hostname. The Caddy admin API is container-local and no Docker socket is exposed. Back up the Caddy data volume and TLS config securely. Do not publish the management service without a strong password; consider IP filtering at the firewall. DNS and external ACME issuance need live validation.

The Linux relay binary build now uses the Debian 12 Rust toolchain image to avoid repeated Ubuntu 20.04 package mirror failures. Its minimum glibc target changes to 2.36 (Debian 12 / Ubuntu 24.04 compatible); older distributions should use the provided container deployment. Client packages retain their existing build targets.

## Admin access policy: IP whitelist and custom path

In **Admin access** on the management page, set the public path (default `/admin`; non-root ASCII path with optional subpaths) and add allowed IPv4/IPv6 addresses, CIDR blocks or inclusive start-end ranges. Separate entries with newlines, spaces, commas or semicolons; ranges are normalized to CIDR. Public access defaults to deny-all, including after upgrading an existing deployment: initialize the whitelist through the existing authenticated SSH recovery endpoint on host loopback port 8081. A blank list blocks all public requests. Unlisted IPs get 403 and old or incorrect paths get 404 for allowed IPs. All public GET and POST routes require a matching source IP, correct path and admin authentication; writes also require CSRF validation. Policy applies on subsequent requests without restarting containers. A public administrator cannot remove their own current address from the list; use SSH recovery for that operation. Changes are persisted and audited in admin_access_audit. No changes apply to UDP relay or separate Web Console.

Caddy forwards only through a private filesystem-protected Unix socket and overwrites X-AirHand-Client-IP with its immediate TCP peer. The public backend ignores X-Forwarded-For and never trusts arbitrary external proxy headers. The recovery listener is a separate TCP endpoint exposed only on host loopback and on the dedicated management Docker network; do not publish or proxy that port. Docker host administrators and containers on that dedicated network are trusted. Use direct DNS (not CDN/proxied DNS), otherwise Caddy sees the CDN address rather than the administrator address; do not whitelist shared proxy addresses. Validate actual source IP preservation on the deployment network, especially IPv6 and Docker userland proxy configurations. A custom path is not a substitute for authentication. Keep the SSH tunnel available for recovery.
