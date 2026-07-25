#!/bin/sh
# Single-container entrypoint: tailscaled (userspace mode) + Streamlit.
#
# Userspace networking needs no TUN device and no NET_ADMIN capability:
#  - inbound tailnet connections to this container work natively
#  - outbound connections to tailnet hosts (the llama.cpp box) go through
#    the HTTP proxy tailscaled opens on 127.0.0.1:1055, which also resolves
#    MagicDNS names; httpx picks it up via HTTP_PROXY.
#
# Streamlit starts unconditionally and immediately; the tailnet join runs in
# the background. A failed or slow join (bad key, pending device approval,
# Tailscale outage) must never take the app down — the app degrades to demo
# mode until the LLM host becomes reachable, then flips to live by itself.
set -u

STATE_DIR="${TS_STATE_DIR:-/var/lib/tailscale}"

# Tailscale only accepts a link-local-only interface (App Service gives the
# container a 169.254.x.x eth0) when it detects the App Service environment
# through three marker variables. Azure injects them into managed runtimes
# but not into custom containers — and rejects WEBSITE_AUTH_* as app
# settings — so replicate the markers here when running on App Service
# (WEBSITE_SITE_NAME is platform-injected). See tailscale/tailscale#19126.
if [ -n "${WEBSITE_SITE_NAME:-}" ]; then
    export APPSVC_RUN_ZIP="${APPSVC_RUN_ZIP:-true}"
    export WEBSITE_STACK="${WEBSITE_STACK:-DOCKER}"
    export WEBSITE_AUTH_AUTO_AAD="${WEBSITE_AUTH_AUTO_AAD:-true}"
fi

join_tailnet() {
    i=0
    # --timeout bounds each attempt so a node stuck in "waiting for device
    # approval" retries with a visible warning instead of hanging forever.
    until tailscale up \
            ${TS_AUTHKEY:+--authkey="${TS_AUTHKEY}"} \
            --hostname="${TS_HOSTNAME:-inbox-copilot}" \
            --timeout=30s; do
        i=$((i + 1))
        if [ "$i" -ge 5 ]; then
            echo "WARNING: could not join the tailnet after ${i} attempts." >&2
            echo "Check TS_AUTHKEY (reusable? expired?) and pending device approvals" >&2
            echo "in the Tailscale admin console. The app keeps running; the LLM" >&2
            echo "will be unreachable (demo mode) until the join succeeds." >&2
            return 1
        fi
        echo "tailscale up: attempt ${i} failed, retrying in 10s ..." >&2
        sleep 10
    done
    echo "Joined tailnet as ${TS_HOSTNAME:-inbox-copilot}"
}

if [ -n "${TS_AUTHKEY:-}" ] || [ -f "${STATE_DIR}/tailscaled.state" ]; then
    echo "Starting tailscaled (userspace networking) ..."
    mkdir -p "${STATE_DIR}"
    tailscaled \
        --state="${STATE_DIR}/tailscaled.state" \
        --tun=userspace-networking \
        --outbound-http-proxy-listen=localhost:1055 &

    # Exported before Streamlit starts so LLM calls route through the proxy
    # as soon as the (background) join lands.
    export HTTP_PROXY="http://127.0.0.1:1055"
    export NO_PROXY="localhost,127.0.0.1"

    join_tailnet &
else
    echo "TS_AUTHKEY not set and no saved Tailscale state — starting without Tailscale."
    echo "The LLM server must then be reachable directly at LLM_BASE_URL."
fi

exec streamlit run app.py \
    --server.port=8501 --server.address=0.0.0.0 --server.headless=true
