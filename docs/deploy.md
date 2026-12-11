# Deploy your own instance on Render

Follow this guide to deploy your own instance of the NC Garden Planning API on Render if you want to:

- Adapt the planting calendar to a different geographic region.
- Extend the crop catalog or experiment with new API features.
- Use the project as a starting point for learning how to deploy a database-backed API on Render.

The included Blueprint provisions a Python web service, a scheduled cron job, and a PostgreSQL database. Both services connect to the database over Render's private network.

If you only want to make requests, use the hosted API by following the [quickstart](quickstart.md) instead.

## Architecture

```mermaid
flowchart LR
    Client["API client"] -->|HTTPS| API["Render web service<br/>FastAPI"]
    API -->|Read catalog| DB[("Render Postgres<br/>Crop catalog")]
    Job["Render cron job<br/>Catalog refresh"] -->|Write catalog| DB
    Repo["GitHub repository"] -->|Blueprint and source| API
    Repo -->|Blueprint and JSON dataset| Job
    Repo -.->|Blueprint| DB
```

### What runs where

| Resource | Execution boundary |
| --- | --- |
| `nc-garden-planning-api` (web service) | Runs FastAPI continuously, serving HTTPS requests and reading the catalog. Starting or restarting the API does not import data. |
| `nc-garden-catalog-refresh` (cron job) | Runs `python -m scripts.refresh_catalog --require-postgres` daily at 08:00 UTC, or on demand. The command creates missing tables and imports the deployed version of `data/crops.json` in one transaction, then exits. |
| `nc-garden-planning-db` (PostgreSQL) | Persists data independently of either service's lifecycle. Render supplies its internal connection string to both services as `DATABASE_URL`. |

The API continues to serve the previous committed catalog while a refresh runs. A failed refresh rolls back, leaving the existing data available. Repeated runs update source-managed records without creating duplicates. The job does not fetch live data from NC State Extension.

Render bills cron jobs separately, with a minimum charge of $1 per month per job. See [Cron jobs](https://render.com/docs/cronjobs#compute-plans-and-billing).

## Requirements

- A [GitHub account](https://github.com/) and a fork of the [NC Garden Planning API repository](https://github.com/libutcher/nc-garden-planning-api), or your own copy hosted on GitHub.
- A [Render account](https://dashboard.render.com/) with access to your copy of the repository.
- [curl](https://curl.se/download.html) 7.76.0 or later to verify the deployment from your terminal.

You don't need to install Python or PostgreSQL locally to deploy the API. Render manages the runtime and database.

## Deploy

1. In the Render Dashboard, select **New** > **Blueprint**.
2. Connect your copy of the GitHub repository. If prompted to authorize Render, select the GitHub account or organization that owns your copy, choose **Only select repositories**, and grant access to that repository.
3. Name the Blueprint, select the branch containing the application and [render.yaml](../render.yaml) (typically `main`), and use the default Blueprint path, `render.yaml`.
4. Review the resources, compute plans, and estimated cost. To customize your deployment, modify the [Blueprint configuration](../render.yaml) in your deployment branch before continuing. See [Render pricing](https://render.com/pricing) and the [Blueprint YAML reference](https://render.com/docs/blueprint-spec).
5. Select **Deploy Blueprint**. Wait for the database to become available and the cron job to finish its initial build.
6. In the Render Dashboard, open the `nc-garden-catalog-refresh` cron job, go to **Runs**, and select **Trigger Run**. Wait for a successful run and check its logs for the number of crops imported. Do this before waiting for the web service to pass its health check: a new database has no catalog until the first refresh completes.
7. When the web service is healthy, copy its URL from the Render Dashboard. If the initial web service deploy timed out before the catalog was imported, redeploy the web service after the refresh succeeds.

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

A successful health check returns `{"status":"ok"}`. The other requests should return JSON crop data and harvest dates. Append `/docs` to your web service URL to use the interactive API reference, or follow the [quickstart](quickstart.md#send-a-request) using your own deployment URL.

## Refresh the catalog

The cron job refreshes data daily using the source from its latest successful deploy. To apply a change to [the dataset](../data/crops.json) before the next scheduled run:

1. Commit the changes to your deployment branch and wait for the cron job's new build to deploy successfully.
2. Open the cron job's **Runs** page and select **Trigger Run** when no run is active.
3. Check the run logs, then repeat the relevant API requests.

You do not need to restart the API. Restarting or redeploying only the web service does not refresh the catalog.

## Diagnose issues

- **Build fails:** Check the Build Logs for dependency installation or Python version errors.
- **Startup or health check fails:** Check the service logs and verify the database status, Blueprint's `DATABASE_URL` references, and service regions. For a new database, confirm that the initial cron job run succeeded. Do not print or share the connection string.
- **Cron job fails or data is stale:** Check the cron job's deploy and run logs, its `DATABASE_URL` reference, and the data in its deployed revision. Fix the issue, deploy the job if needed, and trigger another run. The API can still serve the previous catalog after a failed refresh.
- **Requests fail after deployment:** Check that the web service and PostgreSQL database are healthy, then retry the request.

## Next steps

- [Make your first API request](quickstart.md#send-a-request) using the URL of your own deployment instead of the hosted API URL.
- [Build a planting schedule](tutorial.md) with the API.
