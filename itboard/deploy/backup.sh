#!/bin/sh
# Run from anywhere. Cron: 0 1 * * * /path/to/itboard/deploy/backup.sh
set -e
cd "$(dirname "$0")/.."
mkdir -p backups && umask 077
d=$(date +%F)
docker compose exec -T db pg_dump -U itboard -Fc itboard > backups/db-$d.dump
docker compose exec -T app tar -cz -C /app private_files > backups/files-$d.tar.gz
find backups -type f -mtime +14 -delete
