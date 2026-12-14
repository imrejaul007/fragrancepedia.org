#!/usr/bin/env bash
# Run only on the authorized Hostinger VPS, inside the dedicated checkout.
set -Eeuo pipefail
umask 077
cd "$(dirname "$(realpath "$0")")/.."
mode="${1:---database-only}"
case "$mode" in --database-only|--with-app) ;; *) echo "Usage: bash scripts/bootstrap-vps.sh [--database-only|--with-app]" >&2; exit 2;; esac
command -v docker >/dev/null
command -v openssl >/dev/null
docker compose version >/dev/null
docker info >/dev/null
[[ -f compose.yaml && -f .env.example ]]
# Use a single dedicated project. Never replace existing credentials.
if [[ ! -e .env ]]; then
  if docker volume inspect fragrancepedia_fp_data >/dev/null 2>&1; then
    echo "Existing database volume without .env: restore its original credentials; refusing to initialize." >&2; exit 1
  fi
  (set -o noclobber; printf 'POSTGRES_PASSWORD=%s\nFP_RUNTIME_PASSWORD=%s\nAPP_PORT=18372\nFP_ADMIN_ENABLED=0\nFP_EXCHANGE_ENABLED=0\nFP_SUBMISSIONS_ENABLED=0\nFP_GOVERNANCE_ENABLED=0\nFP_WEBMCP_ENABLED=0\nFP_INDEXNOW_ENABLED=0\nFP_ALLOW_TRAINING=0\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env)
fi
[[ -f .env && ! -L .env ]]
chmod 600 .env
if grep -q 'REPLACE_WITH_' .env; then echo "Replace placeholders in .env securely." >&2; exit 1; fi
# Prevent shell credential overrides and unintended project selection.
unset POSTGRES_PASSWORD FP_RUNTIME_PASSWORD COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES
dc=(docker compose --project-name fragrancepedia --env-file .env -f compose.yaml)
"${dc[@]}" config --quiet
# Detect existing project volume and require a successful backup before any migration.
if docker volume inspect fragrancepedia_fp_data >/dev/null 2>&1; then
  "${dc[@]}" up -d --wait db
  mkdir -p backups
  backup="backups/pre-migration-$(date -u +%Y%m%dT%H%M%SZ).dump"
  "${dc[@]}" exec -T db pg_dump -U fragrancepedia -Fc fragrancepedia > "$backup.tmp"
  test -s "$backup.tmp"
  mv "$backup.tmp" "$backup"
  echo "Local backup created: $backup (encrypt and copy offsite)"
else
  "${dc[@]}" up -d --wait db
fi
"${dc[@]}" build migrate
"${dc[@]}" run --rm migrate
"${dc[@]}" run --rm migrate python scripts/verify_database.py
if [[ "$mode" == "--with-app" ]]; then
  "${dc[@]}" build app
  "${dc[@]}" up -d --wait app
  "${dc[@]}" exec -T app python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=10).read().decode())"
fi
echo "Fragrancepedia database verified. No DNS, firewall or reverse-proxy changes were made."
