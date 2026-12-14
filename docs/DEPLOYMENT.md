# Hostinger VPS deployment (not yet executed)
Use an authorized SSH session. Do not reuse another brand's database, credentials, ports or proxy configuration.
1. Inspect existing services: docker ps; ss -lnt; nginx -T (if Nginx is installed). Confirm Docker Compose and available disk/RAM. Choose unused loopback port; default 18372.
2. Clone into an isolated directory, e.g. /opt/fragrancepedia. Copy .env.example to .env, chmod 600 .env, replace password with output of openssl rand -hex 32. Never commit secrets.
3. docker compose build; docker compose up -d db; docker compose run --rm app python manage.py migrate; docker compose up -d app.
4. curl -f http://127.0.0.1:18372/healthz ; curl -f http://127.0.0.1:18372/api/v1/records ; curl -f http://127.0.0.1:18372/sitemap.xml.
5. Use existing reverse proxy to route ONLY fragrancepedia.org to http://127.0.0.1:18372; preserve other vhosts. Validate configuration before reloading. Set domain A/AAAA only after checking actual VPS IP; issue TLS certificate through existing certificate management. Example Nginx stanza below (HTTP only until TLS is configured by existing admin).
```
server {
  listen 80;
  server_name fragrancepedia.org;
  location / {
    proxy_pass http://127.0.0.1:18372;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    limit_except GET HEAD { deny all; }
  }
}
```
6. Verify HTTPS and canonical, robots, sitemap, mobile navigation, empty directory behavior, invalid input and database outage response. Set edge rate limits and request timeouts before public launch. Harden DB role separation (runtime read-only vs migration/editor) before allowing additional operators.
7. Back up regularly: umask 077; mkdir -p backups; docker compose exec -T db pg_dump -U fragrancepedia -Fc fragrancepedia > backups/fp-$(date +%F).dump . Encrypt offsite copies, test restore on a separate DB.
8. Rollback: restore prior app commit/image and reverse proxy config; do not delete volume. Review migration compatibility and restore a verified backup into an isolated DB if needed. Never use docker compose down -v on production.
No DNS, live server, database creation or TLS status is claimed until tested.
