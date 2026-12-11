# Deploy your own instance on Render

Follow this guide to deploy your own instance of the NC Garden Planning API on Render if you want to:

- Adapt the planting calendar to a different geographic region.
- Extend the crop catalog or experiment with new API features.
- Use the project as a starting point for learning how to deploy a database-backed API on Render.

The included Blueprint provisions a Python web service to handle API requests and a PostgreSQL database to store the crop catalog. Render connects the two resources over its private network.

If you already have access to a running API instance and only want to make requests, follow the [quickstart](quickstart.md) instead.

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

## Review resource plans

The Blueprint uses entry-level paid plans for the web service and PostgreSQL database, with 1 GB of database storage. This configuration avoids inactivity-based spin-down and free database expiration.

| Resource | Compute plan | Storage |
| --- | --- | --- |
| Web service | `0.5c-512mb` | Ephemeral filesystem |
| PostgreSQL | `0.1c-256mb` | 1 GB |

If you need more capacity, adjust the `plan` values and database `diskSizeGB` in your copy of [render.yaml](../render.yaml), then commit and push the changes to your deployment branch. Review [Render's pricing](https://render.com/pricing) and the [Blueprint YAML reference](https://render.com/docs/blueprint-spec) for supported plan IDs and storage options.

## Deploy

1. In the Render Dashboard, select **New** > **Blueprint**.
2. Connect your copy of the GitHub repository. If prompted, authorize Render to access it.
3. Name the Blueprint, select the branch containing the application and [render.yaml](../render.yaml) (typically `main`), and use the default Blueprint path, `render.yaml`.
4. Review the resources, selected plans, and estimated cost before continuing.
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

## Manage deployment costs

Render bills for the selected compute resources and database storage. Review your estimated cost before deploying, monitor usage in the Render Dashboard, and consult [Render pricing](https://render.com/pricing) before changing plans or storage. Paid resources remain subject to billing even when idle.

## Diagnose issues

- **Build fails:** Check the Build Logs for dependency installation or Python version errors.
- **Startup or health check fails:** Check the service logs and verify the Blueprint's `DATABASE_URL` reference, database status, and web service region. Do not print or share the connection string.
- **Requests fail after deployment:** Check that the web service and PostgreSQL database are healthy, then retry the request.

## Next steps

- [Make your first API request](quickstart.md) using the URL of your own deployment.
- [Build a planting schedule](tutorial.md) with the API.
