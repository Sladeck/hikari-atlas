#!/bin/sh
# Run by the nginx image's entrypoint at each container start (copied to /docker-entrypoint.d/ by
# Dockerfile.prod): a new secret for the download counts' visitor codes (nginx/downloads.js).
# /dev/shm is a tmpfs in every Docker container, so the secret is held in memory and gone once the
# container stops: no code in the log can then be traced back to an address.
set -eu
umask 027
head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' > /dev/shm/hikari-download-secret
chown root:nginx /dev/shm/hikari-download-secret
