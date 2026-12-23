# Server deploy (Ubuntu + Docker Compose)
1. `mkdir -p deploy/certs` and put cert.pem and key.pem there (company CA), or for testing:
   `openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj /CN=it.local -keyout deploy/certs/key.pem -out deploy/certs/cert.pem`
2. Create `.env`: HOST=it.local, SECRET_KEY=(long random), DB_PASSWORD=(long random), MFA_REQUIRED=0
3. `docker compose up -d --build`
4. `docker compose exec app python manage.py createsuperuser`, then `... manage.py mfa NAME` for each user, then set MFA_REQUIRED=1.
5. Network status: cron `*/5 * * * * cd /path/itboard && docker compose exec -T app python manage.py ping`.
6. Backup: `deploy/backup.sh`; copy `backups/` to another machine and test a restore.
## Move existing SQLite data
On the old PC: `python manage.py dumpdata --natural-foreign -e contenttypes -e auth.permission -e sessions -e auth.group -o data.json`
On the server: `docker compose cp data.json app:/tmp/` then `docker compose exec app python manage.py loaddata /tmp/data.json`,
and `docker compose cp private_files/. app:/app/private_files/`.
