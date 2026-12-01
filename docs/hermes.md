# Hermes edition — 0.4.2-rc.1

Windows x64, Linux x64/arm64 (Debian 12+/Ubuntu 24.04+) and Android clients use the Hermes relay by default: `81.12.53.6:4433` (UDP), with the pinned SHA-256 certificate fingerprint configured in the source and release workflow. Existing explicit client configuration can override these defaults. No relay certificate private key or enrollment credential belongs in Git.

## Install and update

Download signed release packages from [the fork's Releases](https://github.com/8mafia/airhand/releases). Candidate packages in Actions are not production releases. Install the Windows setup EXE, the appropriate Linux DEB with apt, or the Android APK. Android upgrades require the same signing key as the installed APK; an upstream APK signed by another key cannot be upgraded in place.

## Relay upgrade

Do not replace the existing relay database or certificate. Before upgrading, stop the old relay, back up its persistent data and compose/env configuration to a secure location, and confirm the bind mount points at that same data. Build the reviewed release revision with Docker Compose and start it. Confirm the existing fingerprint and registrations still work. If rollback is needed, stop the replacement relay before restoring its backup. Do not run two relay processes against the same database, even if one is an old version without the new database lock. Test on an isolated copy before a production change.

## Custom control code

The relay administrator reserves an unused six-digit code and supplies its confidential enrollment token to the authorized device owner. For a Docker Compose relay running the new version, from its project directory:

```sh
docker compose stop airhand
docker compose run --rm --no-deps airhand reserve-code 100001
docker compose up -d airhand
```

Use the actual relay service name if different. This maintenance operation interrupts active sessions. The command prints a private token consisting of the six-digit code, a colon, and 32 hexadecimal digits. Never publish or share that token with anyone except the authorized device owner.

In desktop Settings, or Android Share tab, enter the token in the reserved control code form. The client disconnects, retires its old code, clears old pairing authorization, and registers the reserved code. Confirm the displayed code afterward. An incorrect or expired token may cause a fresh random code to be assigned instead. Reservations are subject to the existing database expiry policy. A code already assigned or retired cannot be reserved. Relay-issued credentials continue to enforce ownership, and ordinary pairing is still required.

## Custom pairing code

In desktop Settings or Android Share tab choose a new six-digit pairing code. Use a unique, unpredictable code per device, not a shared default. The old pairing attempts are invalidated and normal failure lockouts remain active. Changing the pairing code does not remove already paired controllers; use the existing clear-pairings feature if needed.

## Build and publish

The Hermes Release workflow builds and tests pull requests. Release tags or a manual workflow run from main with Publish selected can publish after all jobs pass. The repository owner must configure a persistent Android signing keystore through Actions secrets: ANDROID_KEYSTORE_BASE64, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS and ANDROID_KEY_PASSWORD. Never commit the keystore or passwords. Preserve a secure offline backup of the key. Candidate APKs without the configured key are for testing only.
