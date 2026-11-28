#!/bin/sh
# Read-only status checks. No credential contents are printed.
set -eu
df -hT / /mnt/nas
lsblk -o NAME,SIZE,MODEL,MOUNTPOINTS
systemctl is-active ssh tailscaled nginx docker pm2-root cloudflared mariadb
sudo -n pm2 list --no-color
sudo -n docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
sudo -n nginx -t
curl --fail --silent --output /dev/null --write-out 'backend HTTP %{http_code}\n' http://127.0.0.1:3030
