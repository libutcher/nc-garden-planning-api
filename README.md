# NC Garden Planning API

A small REST API for planning outdoor vegetable gardens in Central North Carolina. Look up crops, discover what to plant in a given month, and estimate harvest dates.

The API uses Python, FastAPI, and PostgreSQL in production, with SQLite for local development. It is a demonstration project, not a comprehensive gardening reference.

## Requirements

- [Python 3.12](https://www.python.org/downloads/) with pip and venv.
- [Git](https://git-scm.com/downloads) to clone the repository.
- [curl](https://curl.se/download.html) to run the request examples.
- [PostgreSQL](https://www.postgresql.org/download/) (optional for local development; the default SQLite database is included with Python).

Python dependencies are listed in [requirements.txt](requirements.txt) and installed in the steps below.

## Run locally

In a Bash or Zsh terminal, clone the repository and navigate into it:

```sh
git clone https://github.com/libutcher/nc-garden-planning-api.git
cd nc-garden-planning-api
```

Create a virtual environment, install the dependencies, and start the server:

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Keep the server running. In a new terminal, verify that the API is ready:

```sh
curl --fail-with-body --silent --show-error http://localhost:8000/health
```

Expect `{"status":"ok"}`. Open [the interactive API reference](http://localhost:8000/docs) or follow the [quickstart](docs/quickstart.md) to make your first crop request.

The app initializes a local SQLite database on startup. To use PostgreSQL instead, set `DATABASE_URL` to a PostgreSQL connection URL before starting the app.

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
