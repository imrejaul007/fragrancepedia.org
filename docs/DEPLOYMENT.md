# Hostinger VPS deployment

## Initial installation on a new server

Use authorized SSH and inspect existing Docker services, port bindings, proxy vhosts, disk and RAM. Do not overwrite existing projects.
Clone into /opt/fragrancepedia. Copy .env.example to .env, chmod 600 .env, replace both passwords with distinct output from openssl rand -hex 32. Leave FP_ADMIN_ENABLED and FP_SUBMISSIONS_ENABLED disabled until access controls and privacy processes exist.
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

## Staff provisioning
After migrations, use an authorized terminal: `docker compose run --rm migrate python staff.py provision editor1 --name 'Actual Staff Name' --role editor`. Enter the password only at the interactive prompt. Roles: editor, reviewer, administrator. Enable FP_ADMIN_ENABLED=1 only after the HTTPS reverse proxy, VPN/IP allowlist and authentication rate limits are ready. Disable staff with `staff.py disable USERNAME`. Do not reuse credentials across brands.

## Application-only update on an existing installation

Use an authorized shell in the existing Fragrancepedia Compose checkout. Verify the
revision to release, the active .env file, the proxy mapping and the database backup.
These commands require Docker Compose v2, Bash, Python 3, Git and flock. They are
for an existing healthy installation at the same path with a compatible schema.
The commands neither provision a new database nor run a migration.

1. Run `bash scripts/release-app.sh --preflight`. It checks both running services
   and the Compose checkout, builds a tracked archive, checks schema and role
   restrictions and exercises the candidate against the existing database on container
   loopback. The existing public application stays in place.
2. After a successful preflight, run `bash scripts/release-app.sh --promote`.
   This repeats preflight, retains the old image, and changes only the app service.
   Brief downtime is possible during replacement. An unsuccessful local or public
   check triggers an attempt to restore the previous app image. Check service health
   independently after rollback. The old image tag is printed before the switch.
3. The candidate runs on the private Compose network. The switch reuses the running
   app's compose.yaml and, where already configured, compose.override.yaml so the
   proxy network stays attached. It updates the local fragrancepedia-app:latest tag
   and verifies the running image ID. Rollback restores the prior tag and app.
   A nonstandard Compose layout or custom app image requires review before promotion.

The hourly GitHub job checks the public records API as a database-backed request.
Keep the internal health route private if it is already restricted. A separate daily
job checks the complete public release and reports public first-page counts only.
Review failed runs under Actions and check regional reachability and proxy logs on
the host. An empty records array is a functioning endpoint with no returned records.
A timeout does not establish a database failure.

## Publishing the 17 December business directory

From the existing production checkout, fast-forward to the tested revision. Run
`bash scripts/release-app.sh --promote` and verify the reported revision. Run
`bash scripts/publish-directory.sh --preview` and confirm 18 eligible or already
published entries and zero held entries. Review the source register and affiliation
information before release. Run `bash scripts/publish-directory.sh --publish`
for the approved release. This uses the deployed image, saves a database dump,
checks the archive index and rolls back the entire publication transaction if
any record is held. The subsequent public URL checks occur after commit.
A failed public check requires investigation and does not undo a committed publication.
Use the editorial withdrawal process for any disputed entry.

## Combined Hostinger release

For the reviewed directory release only, use `bash ship` on srv2260086 after fast-forwarding
the existing checkout to the tested main revision. This combines the promotion,
source and language checks, directory preview, publication and public verification
above. It never publishes translations or regulatory drafts. A held or changed
profile stops publication. Check the reported phase and private release log on
failure. Keep the backup and previous image until acceptance. Do not run both
the combined release and the separate procedure for the same revision.
