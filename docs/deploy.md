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

## Before you begin

- Sign in to the [Render Dashboard](https://dashboard.render.com/).
- Ensure Render can access the GitHub repository and that the branch you intend to deploy contains the application and [render.yaml](../render.yaml).

## Deploy

1. In the Render Dashboard, select **New > Blueprint**.
2. Connect the GitHub repository containing the Blueprint.
3. Name the Blueprint, select your deployment branch (normally `main`), and leave the Blueprint path set to the root `render.yaml`.
4. Review the resources and plans. Both are set to `free`. Confirm the expected cost before continuing.
5. Select **Deploy Blueprint** and wait for the database and web service to become available.
6. Copy the web service URL from the Render Dashboard.

See [Render Blueprints](https://render.com/docs/infrastructure-as-code) for additional setup details.

## Verify a deployment

In your local terminal, replace the example URL with the actual Render web service URL (without a trailing slash):

```sh
export BASE_URL="https://YOUR-SERVICE.onrender.com"
curl --fail-with-body --silent --show-error "$BASE_URL/health"
curl --fail "$BASE_URL/crops/tomatoes"
curl --fail "$BASE_URL/calendar?month=4&method=seed"
curl --fail "$BASE_URL/harvest-estimate?crop_id=tomatoes&planting_date=2027-04-15&method=transplant"
```

A successful health check returns `{"status":"ok"}`. The other requests should return JSON crop data and harvest dates. Open the web service URL with `/docs` appended to make interactive requests, or follow the [quickstart](quickstart.md).

## Free-tier tradeoffs

Render free web services spin down after 15 minutes of inactivity; the first request may take longer. Free PostgreSQL databases expire after 30 days. This demo can recreate its catalog from the version-controlled JSON file, but a durable production deployment should use a paid database.

Do not upgrade plans without reviewing the cost. See [Render free instances](https://render.com/docs/free) and [pricing](https://render.com/pricing).

## Diagnose issues

- **Build fails:** Check the Build Logs for dependency installation or Python version errors.
- **Startup or health check fails:** Check the service logs and verify the Blueprint's `DATABASE_URL` reference, database status, and web service region. Do not print or share the connection string.
- **First request is slow:** Allow the free web instance to wake up and retry.
- **Database expired:** Provision a new database and update the service's database reference; startup will recreate the catalog.
