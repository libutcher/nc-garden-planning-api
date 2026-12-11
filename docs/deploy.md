# Deploy your own instance on Render

Use this guide to host an independent instance of the NC Garden Planning API on Render. The included Blueprint provisions a Python web service to handle API requests and a PostgreSQL database to store the crop catalog. Render connects the two resources over its private network.

If you already have access to a running API instance and only want to make requests, follow the [quickstart](quickstart.md) instead. You don't need a Render account to use an existing instance.

## Architecture

```mermaid
flowchart LR
    Client["API client"] -->|HTTPS| API["Render web service<br/>FastAPI"]
    API -->|Private connection| DB[("Render Postgres<br/>Crop catalog")]
    Repo["GitHub repository"] -->|Blueprint and source| API
    Repo -.->|Blueprint| DB
```

The web service initializes the source-managed crop catalog in PostgreSQL on startup. Render supplies the internal connection string as `DATABASE_URL`.

## Requirements

- A [GitHub account](https://github.com/) and a fork of the [NC Garden Planning API repository](https://github.com/libutcher/nc-garden-planning-api), or your own copy hosted on GitHub.
- A [Render account](https://dashboard.render.com/) with access to your copy of the repository.
- [curl](https://curl.se/download.html) to verify the deployment from your terminal.

You don't need to install Python or PostgreSQL locally to deploy the API. Render manages the runtime and database.

## Deploy

1. In the Render Dashboard, select **New > Blueprint**.
2. Connect your copy of the GitHub repository. If prompted, authorize Render to access it.
3. Name the Blueprint, select the branch containing the application and [render.yaml](../render.yaml) (typically `main`), and use the default Blueprint path, `render.yaml`.
4. Review the new resources and their plans. The web service and database are both configured to use free plans. Confirm the expected cost before continuing.
5. Select **Deploy Blueprint** and wait for the database and web service to become available.
6. Copy the web service URL from the Render Dashboard.

See [Render Blueprints](https://render.com/docs/infrastructure-as-code) for additional setup details.

## Verify a deployment

In a Bash or Zsh terminal, replace `YOUR-SERVICE` with the hostname prefix from your web service URL (without a trailing slash):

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

Free services also count toward your workspace's included build minutes and bandwidth. Check your usage and any spend limits in the Render Dashboard before upgrading or exceeding included usage. For details, see [Render free instances](https://render.com/docs/free) and [pricing](https://render.com/pricing).

## Diagnose issues

- **Build fails:** Check the Build Logs for dependency installation or Python version errors.
- **Startup or health check fails:** Check the service logs and verify the Blueprint's `DATABASE_URL` reference, database status, and web service region. Do not print or share the connection string.
- **First request is slow:** Allow the free web instance to wake up and retry.
- **Database expired:** Provision a new database and update the Blueprint's database reference; startup will recreate the catalog.

## Next steps

- [Make your first API request](quickstart.md) using the URL of your own deployment.
- [Build a planting schedule](tutorial.md) with the API.
