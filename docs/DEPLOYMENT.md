# Hostinger VPS deployment (not executed)
Use authorized SSH and inspect existing Docker services, port bindings, proxy vhosts, disk and RAM. Do not overwrite existing projects.
Clone into /opt/fragrancepedia. Copy .env.example to .env, chmod 600 .env, replace both passwords with distinct output from openssl rand -hex 32. Leave FP_ADMIN_PASSWORD and FP_SUBMISSIONS_ENABLED unset/disabled until access controls and privacy processes exist.
```
docker compose build
docker compose up -d db
docker compose run --rm migrate
docker compose up -d --wait app
curl -fsS http://127.0.0.1:18372/healthz
curl -fsS http://127.0.0.1:18372/api/v1/records
```
Runtime role is not a database owner. Migrations use a separate service. Rotate runtime password with migrate then recreate app.
Configure existing reverse proxy for fragrancepedia.org only, forward to 127.0.0.1:18372. Enforce HTTPS, request size/time limits, admin IP allowlist or VPN, login and submission rate limits. Allow POST to /api/mcp, /admin/* and /submit only where intended. Do not expose database or internal application port. Check DNS A/AAAA and TLS before publishing. No DNS changes are made by CI.
Backup: umask 077; mkdir -p backups; docker compose exec -T db pg_dump -U fragrancepedia -Fc fragrancepedia > backups/fp-$(date +%F).dump . Encrypt offsite copies, test restore independently.
Rollback: restore prior app commit/image and proxy config; never delete volume. Validate database schema compatibility before rolling back; restore backup into separate database when required.
