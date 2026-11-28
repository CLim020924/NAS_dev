# Private recovery material locations (examples only)

These paths describe what to preserve privately. Do not copy their contents to Git.

- `/etc` including Nginx, MariaDB, SSH, systemd and Cloudflare configuration
- `/root/.pm2` including private process environment and saved process list
- `/root/.cloudflared` and `/var/lib/tailscale` when present
- project `.env`, backend persisted data and local private configuration
- `/mnt/nas` user files
- Docker volume `_data` directories and private container configuration
- Linux account SSH authorization and key files

Recreating user accounts must preserve or deliberately map the archived UID/GID.
Full sudo access on the host is a shared-server administrative permission.
