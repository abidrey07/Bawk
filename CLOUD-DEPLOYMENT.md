# Archived configuration for the previous authenticated deployment

The public site now runs a static demo. The following setup and checks only apply to the former cloud app.

# Bawk on Vercel

The public introduction lives at `/`, the supervisor workspace at `/app`, and the Python API at `/api/*`. The existing local Python server and iOS sources remain available for development.

## Deployment

The Vercel project `bawk` is connected to this repository's `main` branch. `vercel.json` builds selected browser assets into `public/` using `scripts/build_site.py`, and bundles `api/index.py` with the Python backend. `web/` contains the public homepage. Build output is ignored by Git.

Only the selected browser assets are published. Environment files, local SQLite databases, videos, backups, and iOS build output are excluded from CLI uploads and the function bundle.

Required server environment variables:

- `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN`, supplied by the connected Turso integration.
- `BAWK_ALLOWED_ORIGINS`, set to `https://bawk-tau.vercel.app` in production. Add any future custom HTTPS domain as a comma-separated origin before using it for sign-in.

Vercel's own production and deployment URL variables also supply trusted origins. Cloud session cookies use `Secure`, `HttpOnly`, and `SameSite=Strict`. Supervisor origin checks require an explicitly configured HTTPS host. Local development retains the localhost restriction.

Cloud requests use stateful libSQL HTTPS streams with parameterized queries and remote transactions. Cloud mode refuses to fall back to a disposable local SQLite file. `cloud_schema.sql` initializes an empty cloud database, guarded by the `bawk_schema` version table. Future schema changes require an explicit migration and version update; do not regenerate this file from a populated database.

The connected Turso resource is `bawk-db`, Starter plan ($0/month when provisioned). Its capacity limits and current plan are managed in Vercel's Storage/Integrations settings. No paid plan or paid AI generation was enabled during setup.

## Using the workspace

1. Visit `/app` and create a supervisor account.
2. Add clients and goals; save and assign practice sets.
3. Generate a pairing code, then enter it in the iOS app using `https://bawk-tau.vercel.app` as its server address.

Online accounts start empty. Existing local databases, passwords, and clinical records were not migrated. The iOS app must already be installed through the development project; this deployment does not publish an App Store listing.

## Optional features and early access limits

Manual question authoring, multiple-choice practice, progress, pairing, and session notes use the connected database. AI drafting and open-ended automatic evaluation require `OPENAI_API_KEY` in Vercel's server environment; `BAWK_AI_MODEL` is optional. Local API keys are not uploaded by deployment.

Cloud video generation is disabled because durable video storage is not configured. Local video functionality remains available. The fictional family portal is not included in the cloud build.

This remains an early access app. Email verification and self-service password recovery are not implemented. Hosting the prototype does not establish readiness for clinical records; that requires a separate review of identity, operational controls, data handling, and applicable provider agreements.

## Validation

```sh
python3 -m unittest discover -s bawk-connected/tests -p 'test_*.py' -q
python3 scripts/build_site.py
```

For live end-to-end verification, pull production credentials into the ignored `.env.cloud` file with `vercel env pull .env.cloud --environment=production`, then run `python3 scripts/check_deployment.py`. It creates uniquely named temporary test accounts, verifies persistence, pairing, privacy, and isolation, and removes only those test accounts and records. It does not print credentials or pairing tokens.

`/api/health` checks database connectivity without returning account or client information.
