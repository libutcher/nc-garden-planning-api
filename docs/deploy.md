# Deploy your own instance on Render

Follow this guide to deploy your own instance of the NC Garden Planning API on Render if you want to:

- Adapt the planting calendar to a different geographic region.
- Extend the crop catalog or experiment with new API features.
- Use the project as a starting point for learning how to deploy a database-backed API on Render.

The included Blueprint provisions a Python web service and a PostgreSQL database. Render connects the two resources over its private network. Each web service deploy imports the crop catalog before the new version starts.

If you only want to make requests, use the hosted API by following the [quickstart](quickstart.md) instead.

## Architecture

```mermaid
flowchart LR
    Repo["GitHub repository"] -->|Blueprint, source, and JSON dataset| Build["Build"]
    Build --> PreDeploy["Pre-deploy command<br/>Catalog refresh"]
    PreDeploy -->|Write catalog| DB[("Render Postgres<br/>Crop catalog")]
    PreDeploy -->|On success| API["Render web service<br/>FastAPI"]
    Client["API client"] -->|HTTPS| API
    API -->|Read catalog| DB
    Repo -.->|Blueprint| DB
```

### What runs where

| Step or resource | When it runs | What it does |
| --- | --- | --- |
| Build | At the start of each web service deploy | Installs the Python dependencies from `requirements.txt`. |
| Pre-deploy command | After each build, before the new version starts | Runs `python -m scripts.refresh_catalog --require-postgres` on a separate instance from the running service. The command creates missing tables and imports the deployed version of `data/crops.json` in one transaction, then exits. |
| `nc-garden-planning-api` (web service) | Continuously, after a successful pre-deploy command | Runs FastAPI, serving HTTPS requests and reading the catalog. The API process does not import data when it starts. |
| `nc-garden-planning-db` (PostgreSQL) | Continuously | Persists the catalog independently of deploys. Render supplies its internal connection string to the web service as `DATABASE_URL`. |

The running API continues to serve the previous catalog while a refresh runs. If the catalog import fails before the transaction commits, the database changes roll back. If the pre-deploy command fails, Render stops the deployment and continues serving the previous application version, if one exists. Repeated runs update source-managed records without creating duplicates. The command does not fetch live data from NC State Extension.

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
5. Select **Deploy Blueprint** and wait for the database and web service to become available. The first deploy imports the catalog before the web service starts. In the deploy logs, look for the number of crops imported, such as `Refreshed 11 crops.`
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

A successful health check returns `{"status":"ok"}`. The other requests should return JSON crop data and harvest dates. Append `/docs` to your web service URL to use the interactive API reference, or follow the [quickstart](quickstart.md#send-a-request) using your own deployment URL.

## Refresh the catalog

Each web service deploy refreshes the catalog from the deployed version of [the dataset](../data/crops.json). To apply a change to the dataset:

1. Commit the change to your deployment branch and wait for the web service deploy to finish. If automatic deploys are off for your service, select **Manual Deploy** > **Deploy latest commit**.
2. Check the deploy logs for the number of crops imported, then repeat the relevant API requests.

If the refresh fails, the deploy fails and the API continues to serve the previous catalog.

## Diagnose issues

- **Build fails:** Check the Build Logs for dependency installation or Python version errors.
- **Pre-deploy command fails:** Check the deploy logs for the catalog refresh error, and verify the database status, the Blueprint's `DATABASE_URL` reference, and the dataset in the deployed commit. The previous version continues to serve requests. For a new deployment, no version is live until the command succeeds. Fix the issue and deploy again. Do not print or share the connection string.
- **Startup or health check fails:** Check the service logs and verify the database status, the Blueprint's `DATABASE_URL` reference, and the web service and database regions. Do not print or share the connection string.
- **Requests fail after deployment:** Check that the web service and PostgreSQL database are healthy, then retry the request.

## Next steps

- [Make your first API request](quickstart.md#send-a-request) using the URL of your own deployment instead of the hosted API URL.
- [Build a planting schedule](tutorial.md) with the API.
