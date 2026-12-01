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
