#!/bin/sh
set -eu
umask 077
# No public admin API and no mount of the Docker socket.
cat >/tmp/active.Caddyfile <<'EOF'
{
    admin localhost:2019
}
http://:80 {
    respond "AirHand HTTPS is not configured" 404
}
EOF
caddy run --config /tmp/active.Caddyfile --adapter caddyfile &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null || true; wait "$pid" || true; exit 0' TERM INT
last=''
while kill -0 "$pid" 2>/dev/null; do
    domain="$(cat /tls/domain 2>/dev/null || true)"
    # Defense in depth: reject every byte outside the hostname alphabet,
    # including whitespace/newlines before invoking grep.
    case "$domain" in
        *[!a-z0-9.-]*) sleep 5; continue ;;
    esac
    # No interpolation of arbitrary configuration directives.
    if [ -n "$domain" ] && [ "$domain" != "$last" ] && [ "$(printf '%s' "$domain" | wc -c)" -le 253 ] &&
       printf '%s\n' "$domain" | grep -Eq '^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$'; then
        cat >/tmp/request.Caddyfile <<EOF
{
    admin localhost:2019
    acme_ca https://acme-v02.api.letsencrypt.org/directory
}
$domain {
    reverse_proxy unix//run/airhand/admin.sock {
        header_up X-AirHand-Client-IP {remote_host}
    }
    header Strict-Transport-Security "max-age=31536000"
}
EOF
        if caddy validate --config /tmp/request.Caddyfile --adapter caddyfile && caddy reload --config /tmp/request.Caddyfile --adapter caddyfile; then
            printf '{"domain":"%s","state":"loaded"}\n' "$domain" >/tls/.status.tmp
            last="$domain"
        else
            printf '{"domain":"%s","state":"failed"}\n' "$domain" >/tls/.status.tmp
        fi
        mv /tls/.status.tmp /tls/status.json
    fi
    sleep 5
done
wait "$pid"
