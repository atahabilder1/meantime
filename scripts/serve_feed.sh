#!/usr/bin/env bash
# Publish ./episodes as a private podcast feed on your tailnet (HTTPS via Tailscale Serve).
# Your iPhone (with the Tailscale app connected) subscribes to the printed feed URL.
# Usage:  scripts/serve_feed.sh            # (re)build feed.xml and serve it
#         scripts/serve_feed.sh off        # stop serving
set -eu
cd "$(dirname "$0")/.."
DIR="$(pwd)/episodes"

if [ "${1:-}" = "off" ]; then
  sudo tailscale serve --https=443 --set-path /meantime off
  exit 0
fi

source .venv/bin/activate
python -m meantime.feed "$DIR"
# serve the folder at https://<this-machine>.<tailnet>.ts.net/meantime.
# Serving a folder needs root once; it persists across reboots and always serves the live folder,
# so later runs only rebuild feed.xml.
if ! tailscale serve status 2>/dev/null | grep -q "/meantime"; then
  sudo tailscale serve --bg --set-path /meantime "$DIR"
fi
tailscale serve status
