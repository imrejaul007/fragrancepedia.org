# Fragrancepedia.org
Open knowledge and trade discovery for fragrance oils. A nonprofit initiative; registered status, independent board and affiliations require public confirmation before claiming independence.

## Run locally / Hostinger VPS
See docs/DEPLOYMENT.md. Python 3.12, PostgreSQL 16, Docker Compose. Public server-rendered read-only site and JSON API; moderation and imports via restricted operator CLI. No fabricated listings, ratings, lab reports or reviews.
```
cp .env.example .env
# Replace POSTGRES_PASSWORD with a long random hexadecimal secret.
docker compose up -d db
docker compose run --rm app python manage.py migrate
docker compose up -d app
curl -f http://127.0.0.1:18372/healthz
```
Public records require a named source, reviewer, review date and explicit publish status. See docs/EDITORIAL.md.
