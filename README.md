# NC Garden Planning API

A small REST API for planning outdoor vegetable gardens in Central North Carolina. Look up crops, discover what to plant in a given month, and estimate harvest dates.

The API uses Python, FastAPI, and PostgreSQL in production, with SQLite for local development. It's a demonstration project, not a comprehensive gardening reference.

Try the [hosted API](https://nc-garden-planning-api.onrender.com) or explore the [interactive API reference](https://nc-garden-planning-api.onrender.com/docs). Follow the [quickstart](docs/quickstart.md) to make your first request without running the API locally.

## Requirements

To run the API locally:

- [Python 3.12](https://www.python.org/downloads/) with pip and venv.
- [Git](https://git-scm.com/downloads) to clone the repository.
- [curl](https://curl.se/download.html) 7.76.0 or later to run the request examples.
- [PostgreSQL](https://www.postgresql.org/download/) (optional for local development; the default SQLite database is included with Python).

Python dependencies are listed in [requirements.txt](requirements.txt) and installed during local setup.

## Run locally

Follow the [quickstart](docs/quickstart.md#start-the-api-locally) to install the dependencies, start the server, and make your first request.

Initialize or refresh the local SQLite database with `python -m scripts.refresh_catalog` before starting the app. To use PostgreSQL instead, set `DATABASE_URL` to a PostgreSQL connection URL before running both commands. On Render, the web service runs the same command as a pre-deploy step before each new version starts; see the [deployment guide](docs/deploy.md#what-runs-where).

## Test

From the repository root, activate your virtual environment and run:

```sh
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

To run the same suite against a dedicated PostgreSQL **test** database, set `TEST_DATABASE_URL`. Never point the tests at production.

## Data source

The catalog contains 11 selected annual vegetables from [NC State Extension's Central North Carolina planting calendar](https://content.ces.ncsu.edu/central-north-carolina-planting-calendar-for-annual-vegetables-fruits-and-herbs). Planting recommendations and harvest dates are approximate. See [data and methodology](docs/data.md) for attribution, transformations, and limitations.

## Documentation

- [Quickstart: Make your first API request](docs/quickstart.md)
- [Tutorial: Build a planting schedule](docs/tutorial.md)
- [API reference](docs/api.md)
- [Deploy your own instance on Render](docs/deploy.md)
- [Data and methodology](docs/data.md)

## Contribute to the documentation

Read the [documentation style guide](docs/style-guide.md) for editorial conventions and instructions for regenerating and testing the API reference.
