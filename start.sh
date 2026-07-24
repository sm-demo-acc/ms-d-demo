#!/bin/sh
# Single-container entrypoint: tailscaled (userspace mode) + Streamlit.
#
# Userspace networking needs no TUN device and no NET_ADMIN capability:
#  - inbound tailnet connections to this container work natively
#  - outbound connections to tailnet hosts (the llama.cpp box) go through
#    the HTTP proxy tailscaled opens on 127.0.0.1:1055, which also resolves
#    MagicDNS names; httpx picks it up via HTTP_PROXY.
set -eu

STATE_DIR="${TS_STATE_DIR:-/var/lib/tailscale}"

if [ -n "${TS_AUTHKEY:-}" ] || [ -f "${STATE_DIR}/tailscaled.state" ]; then
    echo "Starting tailscaled (userspace networking) ..."
    tailscaled \
        --state="${STATE_DIR}/tailscaled.state" \
        --tun=userspace-networking \
        --outbound-http-proxy-listen=localhost:1055 &

    # Wait for the daemon socket, then join the tailnet. An existing state
    # file re-authenticates without a key; otherwise TS_AUTHKEY is required.
    i=0
    until tailscale up \
            ${TS_AUTHKEY:+--authkey="${TS_AUTHKEY}"} \
            --hostname="${TS_HOSTNAME:-inbox-copilot}" 2>/dev/null; do
        i=$((i + 1))
        if [ "$i" -ge 10 ]; then
            echo "ERROR: tailscale up failed after ${i} attempts" >&2
            exit 1
        fi
        sleep 1
    done
    echo "Joined tailnet as ${TS_HOSTNAME:-inbox-copilot}"

    export HTTP_PROXY="http://127.0.0.1:1055"
    export NO_PROXY="localhost,127.0.0.1"
else
    echo "TS_AUTHKEY not set and no saved Tailscale state — starting without Tailscale."
    echo "The LLM server must then be reachable directly at LLM_BASE_URL."
fi

exec streamlit run app.py \
    --server.port=8501 --server.address=0.0.0.0 --server.headless=true
