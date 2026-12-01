# Self-hosted edition (8mafia)

This branch adds an artifact-only manual build workflow based on upstream's release jobs. No relay protocol or authentication changes are included. Upstream is sqlpxc/airhand; the inspected source identifies itself as 0.4.1, protocol v10. Match the installed relay revision before deploying clients.

## Configuration

In the fork, enable Actions if disabled. In Settings > Secrets and variables > Actions > Secrets, add AIRHAND_SERVER (reachable host:port, UDP) and AIRHAND_SERVER_FP (verified SHA-256 certificate fingerprint). Obtain the fingerprint from your existing relay's logs, using the existing Compose project; do not regenerate its certificate. Keep its data directory backed up. These inputs are compiled into binaries: secrets avoid intentionally displaying them in workflow configuration, but anyone with a binary can extract them. Never use relay passwords or private keys as these values. Public fork artifacts are not a confidentiality boundary.

For Android, configure ANDROID_KEYSTORE_BASE64, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS and optionally ANDROID_KEY_PASSWORD (defaults to store password). Use a dedicated backed-up signing key, never commit it. An existing installation signed by another key cannot be upgraded in place. See upstream building.md for tooling.

The existing upstream release workflow uses repository *variables* and publishes tagged releases; do not push release tags until separately reviewed. The new manual workflow uses *secrets*, creates build artifacts only, and does not publish releases or deploy infrastructure. After review and merge into the fork's default branch, run Actions > Self-hosted client build with a version compatible with the relay and newer than any installed version if upgrading. Android prerelease numbers must be 1–98. The workflow retains upstream package names and update repository selection. Do not distribute unsigned Windows packages as signed. Download artifacts and the checksums artifact and verify SHA-256 before use. Do not publish an artifact containing a private endpoint unless authorized.

## Platform and security behavior

- Windows: x64 NSIS; standard upstream installer, user-controlled startup and installation mode.
- Linux: x64 and arm64 DEB; Debian 12+ / Ubuntu 24.04+ per upstream. Ubuntu 22.04 lacks required PipeWire version. Host capture requires X11.
- Android: native APK; persistent signing key required by this workflow. Normal MediaProjection and accessibility consent remains mandatory.
- Fresh installs use the compiled endpoint and pin. Existing settings override defaults; check the current endpoint and fingerprint explicitly during migration. The workflow does not enforce a runtime policy lock or remove upstream TOFU options.
- Control codes are already persistent, server-assigned and protected by a recovery secret. Unused codes expire after 180 days. Changing the code retires it and resets pairing. Arbitrary user-selected codes are not implemented.
- First pairing uses the locally displayed code and authenticated key exchange. Subsequent sessions recognize trusted controllers. Use the existing forget paired controllers and change pairing code actions for revocation. No common static pairing password or authentication bypass is introduced.
- Keep existing web console and relay untouched. See usage.md, security.md, building.md and deploy.md.
- For rollback, retain the previous known-good installer and a secure backup of configuration; do not delete or regenerate relay certificate/database. Downgrade behavior must be tested before relying on it.

## Acceptance

| Gate | State |
|---|---|
| Fork accessible and feature branch created | PASS |
| Upstream build and security documentation inspected | PASS |
| Manual workflow committed and read back | PASS |
| Deployment input validation | Implemented; runtime tests pending |
| Production endpoint and pin verified | BLOCKED: owner configuration |
| Windows/Linux/Android compilation and install | NOT TESTED |
| Android signing continuity | BLOCKED: owner key |
| Custom selected control/pairing codes | NOT IMPLEMENTED |
| Existing trusted controller workflow | Upstream documented; NOT TESTED |
| Runtime mandatory pin / no override policy | NOT IMPLEMENTED |
| Release publication | NOT PERFORMED |
| Live infrastructure changes | None |

Do not merge or publish as a production-ready release until build, signature, installation, upgrade and isolated connection tests pass.
