# Deploy the API to Render

Use the included Blueprint to provision a Python web service and a PostgreSQL database. No API keys or public database access are required.

## Architecture

```mermaid
flowchart LR
    Client["API client"] -->|HTTPS| API["Render web service<br/>FastAPI"]
    API -->|Private connection| DB[("Render Postgres<br/>Crop catalog")]
    Repo["GitHub repository"] -->|Blueprint and source| API
    Repo -.->|Blueprint| DB
```

The web service initializes the source-managed crop catalog in PostgreSQL on startup. Render supplies the internal connection string as `DATABASE_URL`.

## Deploy

1. Merge the API and Blueprint PRs.
2. In your Render dashboard, select **New > Blueprint** and connect your GitHub repository.
3. Review the resources described in [render.yaml](../render.yaml). Both plans are set to `free`. Confirm that the dashboard shows the expected cost before deploying.
4. Deploy the Blueprint and wait for the database and web service to become available.
5. Open the web service URL in the Render dashboard and append `/health`. Expect a JSON response of `{"status":"ok"}`.
6. Append `/docs` to explore and send requests from the interactive API reference.

## Verify a deployment

Replace the URL with the actual Render web service URL:

```sh
export BASE_URL="https://YOUR-SERVICE.onrender.com"
curl --fail "$BASE_URL/health"
curl --fail "$BASE_URL/crops/tomatoes"
curl --fail "$BASE_URL/calendar?month=4&method=seed"
curl --fail "$BASE_URL/harvest-estimate?crop_id=tomatoes&planting_date=2027-04-15&method=transplant"
```

## Free-tier tradeoffs

Render free web services spin down after 15 minutes of inactivity; the first request may take longer. Free PostgreSQL databases expire after 30 days. This demo can recreate its catalog from the version-controlled JSON file, but a durable production deployment should use a paid database.

Do not upgrade plans without reviewing the cost. See [Render free instances](https://render.com/docs/free) and [pricing](https://render.com/pricing).

## Diagnose issues

- **Build fails:** Check the Build Logs for dependency installation or Python version errors.
- **Startup or health check fails:** Check the service logs and verify the Blueprint's `DATABASE_URL` reference, database status, and web service region. Do not print or share the connection string.
- **First request is slow:** Allow the free web instance to wake up and retry.
- **Database expired:** Provision a new database and update the service's database reference; startup will recreate the catalog.
