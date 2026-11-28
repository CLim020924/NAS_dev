# NAS recovery reference

This directory contains no production credentials or private runtime data.
It accompanies a separate encrypted, off-NAS backup created on 2026-11-28.
Do not put database dumps, user files, `.env`, PM2 dumps, Docker inspect output,
SSH keys, TLS private keys, Tailscale state, or Cloudflare credentials in Git.

## Service layout

- Debian host; primary user `limchanyoung`.
- Project `/home/limchanyoung/my-service-platform`, branch
  `cleanup/git-tracking-2026-06-08`.
- Application `msp-backend` runs in root's PM2 on port 3030.
- Nginx and Cloudflare Tunnel publish the existing website.
- MariaDB 10.11.14 provides the SQL database.
- OnlyOffice runs in Docker, host port 8080 to container port 80.
- User files reside on the separate data filesystem mounted at `/mnt/nas`.
- Hayeon has a separate Linux account. This is a shared physical server;
  coordinate changes to common services. No VM separation is configured.

Device names such as `nvme0n1` can change. Identify disks by model, UUID,
`findmnt` and the encrypted system inventory before mounting or restoring.

## Backup contents (outside Git)

The encrypted backup contains staged user data, application tree and private
runtime data, MariaDB logical dumps, Docker volume contents and image exports,
OnlyOffice configuration, host configuration, PM2 state and tunnel credentials.
Its private manifest records file hashes and metadata. The public result report
contains only aggregate counts, validation outcomes, dates and archive hashes.

The Windows recovery key is protected by CurrentUser DPAPI. Its sealed file
requires the same Windows user profile and its DPAPI keys. It is not a portable
password-encrypted key. Export a separately protected portable recovery key
before reinstalling Windows or relying on a different recovery PC.

## Restore order

1. Use an isolated replacement host or VM. Do not extract a backup over the live
   NAS and do not attach disks with duplicate filesystem UUIDs simultaneously.
2. Verify the encrypted archive SHA-256 against the report. Decrypt and verify
   the complete file manifest before restoring. Use the companion recovery tool.
3. Install the recorded Debian package versions or compatible replacements.
   Restore data to deliberately selected mountpoints; preserve numeric UID/GID,
   permissions, ACLs and extended attributes. Inspect `fstab` before booting.
4. Restore MariaDB using its logical dump into a compatible 10.11 instance.
   Restore users/grants separately if necessary. Verify table counts/checksums.
   Never import the test dump into the current production server as a test.
5. Load archived Docker images. Recreate OnlyOffice using the private Docker
   inspect/mount inventory; restore each mapped volume while its container is
   stopped. Restore its archived configuration before starting it. Nginx has
   symlinks into sibling `/etc/onlyoffice` paths: assemble `onlyoffice`, `nginx`
   and `supervisor` under a common `/etc` tree and copy that tree together.
   Copying the Nginx subtree alone can be rejected by Docker's symlink checks.
   For restore tests, use copies of the backup volumes, never the production
   volumes or the sole backup mounted read-write.
6. Restore the app tree and private environment locally, install dependencies
   from lockfiles when needed, and restore the root PM2 process definition.
   Review paths and environment before starting the backend.
7. Restore/review Nginx, systemd and Cloudflare configuration. Validate
   `nginx -t` before reload. Keep duplicate Cloudflare connectors offline during
   an isolated restore test; enable external routing only after cutover.
8. Check local HTTP, document editing, authenticated file access, database
   queries, data mount identity, SSH and all service statuses. A successful SQL
   restore and archive verification do not prove a complete bootable restore.

## Safety

Use exact container/process names. Do not run global Docker prune, root PM2
`restart all`, blanket permission changes or unreviewed disk commands.
Credentials must be recovered from the encrypted backup or secure credential
storage, never reconstructed from this public directory.
