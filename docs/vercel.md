# Whenly on Vercel Services

Use the Git repository root with the Services preset. The project routes /api/* to FastAPI and other requests to Next.js. Both use the same public domain. Keep the managed database outside the deployment.

## Production

Set these variables in the production environment only. Keep real values out of version control, build logs, screenshots and NEXT_PUBLIC_* variables.

- DATABASE_URL uses postgresql+psycopg:// with the Supabase transaction pooler on port 6543 and a percent-encoded password. Keep migrations on a separate direct or session connection. The runtime verifies the Supabase server against the [public CA](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt) in backend/supabase-ca.crt.
- SEED must match the seed used to generate the scheduled games. Preserve it between builds.
- PRODUCTION=1
- CONTACT_EMAIL is optional and will be public. Leave Google credentials unset until the OAuth redirect URL is configured.

Leave automatic system environment variables enabled. The canonical domain defaults to VERCEL_PROJECT_PRODUCTION_URL. Open the primary production domain for gameplay. After adding whenly.fun, set APP_URL and SITE_URL to https://whenly.fun and redeploy, then redirect secondary domains to it. Keep API_ORIGIN unset. Do not give preview deployments access to production data. Use an isolated database for previews.

## Checks

Open /api/v1/health and check for {"ok":true}. Try practice, reload, submit a guess, and open the archive. Check the daily puzzle on the primary domain. The first daily request with less than a week scheduled refills the queue under a database lock. No persistent worker or cron job is required. Continue to review new yearly content before importing it. In-memory request limits apply per instance.
