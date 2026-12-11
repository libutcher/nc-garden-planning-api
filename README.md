# NC Garden Planning API

A small REST API for planning outdoor vegetable gardens in Central North Carolina. Look up crops, discover what to plant in a given month, and estimate harvest dates.

The API uses Python, FastAPI, and PostgreSQL in production, with SQLite for local development. It is a demonstration project, not a comprehensive gardening reference.

## Requirements

- [Python 3.12](https://www.python.org/downloads/) with pip and venv.
- [PostgreSQL](https://www.postgresql.org/download/) (optional for local development; the default SQLite database is included with Python).

Python dependencies are listed in [requirements.txt](requirements.txt) and installed in the steps below.

## Run locally

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [the interactive API reference](http://localhost:8000/docs), or make a request:

```sh
curl 'http://localhost:8000/calendar?month=4&method=seed'
```

The app initializes a local SQLite database on startup. To use PostgreSQL instead, set `DATABASE_URL` to a PostgreSQL connection URL before starting the app.

## Test

```sh
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

To run the same suite against a dedicated PostgreSQL **test** database, set `TEST_DATABASE_URL`. Never point the tests at production.

## Data source

The initial catalog represents 11 annual vegetables from Table 1 of [Central North Carolina Planting Calendar for Annual Vegetables, Fruits, and Herbs](https://content.ces.ncsu.edu/central-north-carolina-planting-calendar-for-annual-vegetables-fruits-and-herbs), NC State Extension, July 8, 2016 (AG-756-01), by Lucy Bradley, Chris Gunter, Julieta Sherk, and Liz Driscoll.

The API independently structures selected factual planting windows, in-row spacing, and days to maturity. It does not reproduce the full calendar. Planting windows are approximate outdoor recommendations, not guarantees. Local weather, cultivar, and growing conditions affect results.

## Documentation

- [Quickstart and API reference](docs/api.md)
- [Deploy to Render](docs/deploy.md)
- [Data and methodology](docs/data.md)
