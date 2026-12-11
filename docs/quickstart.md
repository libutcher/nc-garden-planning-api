# Make your first API request

Find out when to plant a vegetable in Central North Carolina, how far apart to space your plants, and how many days to allow for harvest. In this quickstart, you'll look up planting recommendations for arugula and explore the JSON response.

## Requirements

- [curl](https://curl.se/download.html) installed in your terminal. The examples use Bash or Zsh.
- If you need to run the API locally, install [Python 3.12](https://www.python.org/downloads/) with pip and venv, and [Git](https://git-scm.com/downloads).

## Start the API locally

If you already have the base URL of a running API instance, skip to [Send a request](#send-a-request).

1. In your terminal, clone the repository and navigate into it:

   ```sh
   git clone https://github.com/libutcher/nc-garden-planning-api.git
   cd nc-garden-planning-api
   ```

2. Create a virtual environment and install the dependencies:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start the server:

   ```sh
   uvicorn app.main:app --reload
   ```

   The API initializes a local SQLite database and listens at `http://localhost:8000`. Keep the server running while you make requests.

## Send a request

1. In a new terminal, set the base URL. If you're using an existing API instance, replace the local URL with its base URL (without a trailing slash).

   ```sh
   export BASE_URL=http://localhost:8000
   ```

2. Verify that the API is ready:

   ```sh
   curl --fail-with-body --silent --show-error "$BASE_URL/health"
   ```

   A successful response is `{"status":"ok"}`. If the service is unavailable, check the base URL and retry. If you're running the API locally, check that the server is still running.

3. Request the planting recommendations for arugula:

   ```sh
   curl "$BASE_URL/crops/arugula"
   ```

   The response contains the crop's ID, name, in-row spacing, and planting windows:

   ```json
   {
     "id": "arugula",
     "name": "Arugula",
     "spacing_inches_min": 6,
     "spacing_inches_max": 9,
     "planting_windows": [
       {
         "method": "seed",
         "start": {"month": 2, "half": 1},
         "end": {"month": 3, "half": 2},
         "days_to_harvest_min": 40,
         "days_to_harvest_max": 50
       },
       {
         "method": "seed",
         "start": {"month": 8, "half": 1},
         "end": {"month": 9, "half": 2},
         "days_to_harvest_min": 40,
         "days_to_harvest_max": 50
       }
     ]
   }
   ```

   Arugula can be direct-sown in two periods: February 1 to March 31 and August 1 to September 30. The days to harvest are an estimate from the outdoor planting date.

## Next steps

- [Build a planting schedule](tutorial.md) with multiple requests.
- [Look up endpoints, parameters, and responses](api.md).
- To experiment interactively, open the `/docs` path on your API's base URL.
