# Whenly production runbook

The separate Compose project runs Caddy, Next.js, FastAPI and PostgreSQL on a single Docker host. Only Caddy binds host ports. All game data starts in a new production volume. Existing developer attempts, sessions and database credentials stay on the developer machine.

## Prepare

Use Docker Engine with Compose v2 on a host with persistent disk and a public DNS name you control. Keep the site private during staging. Allow inbound TCP 80 and 443 only when ready for the public reverse proxy and certificate issuance. Caddy expects to be the first internet-facing proxy.

From the repository root, copy deploy/production.env.example to production.env with permissions restricted to the operator. Set WHENLY_DOMAIN to the bare hostname without scheme or trailing slash. Generate two independent values with the command below and assign them to WHENLY_DB_PASSWORD and WHENLY_SEED. Keep both stable across releases. Leave optional Google credentials blank unless the HTTPS callback is registered. Set CONTACT_EMAIL to a public address.

```sh
openssl rand -hex 32
```

Use this helper in a POSIX shell for all commands below.

```sh
whenly_compose() {
  docker compose --env-file production.env -f compose.production.yml "$@"
}
whenly_compose config --quiet
whenly_compose build api web
whenly_compose up -d --wait postgres
whenly_compose run --rm --no-deps api python -m alembic upgrade head
```

## First installation only

The initializer loads the bundled records and schedules games. Run it only against a new database, after reviewing sources and publication rights. Running it on existing content could re-enable retired facts.

```sh
whenly_compose run --rm --no-deps api python manage.py init
whenly_compose run --rm --no-deps api python manage.py coverage
whenly_compose run --rm --no-deps api python manage.py validate
whenly_compose up -d --wait api web
whenly_compose ps
```

## Public release

Start the edge only after confirming DNS, domain control, backups and public content approval. This step exposes the game to the internet.

```sh
whenly_compose up -d edge
whenly_compose logs --tail=60 edge
```

Verify HTTPS at the public origin, /api/v1/health, /sitemap.xml and the canonical URLs. Test daily resume, practice, challenge links in a private browser, mobile sharing and the UTC rollover. Test Google sign-in if configured. Keep ad slots and analytics disabled until the provider and consent flow have been reviewed.

## Maintenance

Before upgrading, back up the database, record image tags and copy the dump off-host to restricted storage. Verify a restore on an isolated database. The following example uses a POSIX shell with binary-safe redirection.

```sh
umask 077
whenly_compose exec -T postgres pg_dump -U whenly -d whenly -Fc > "whenly-$(date -u +%Y%m%dT%H%M%SZ).dump"
```

For updates, rebuild and run migrations after backup. Import reviewed data with the targeted commands in docs/content.md. Check coverage and validation again. Recreate api and web, then restart edge if its configuration changed. When rolling back, restore the previous images together with a compatible database. Do not remove persistent volumes. Keep the seed and database password in the same protected backup plan.

The current snapshot covers 1900 through 2026. The coverage command will flag a missing new year until its events have been added.
