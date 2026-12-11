# Make your first API request

Find out when to plant a vegetable in Central North Carolina, how far apart to space your plants, and how many days to allow for harvest. In this quickstart, you'll look up planting recommendations for arugula and explore the JSON response.

## Requirements

- The base URL of a running API instance. If you don't have one, [run the API locally](../README.md#run-locally) or [deploy your own instance on Render](deploy.md).
- [curl](https://curl.se/download.html) installed in your terminal. The examples use Bash or Zsh.

You don't need API credentials, a database, or a Render account to make requests to an existing instance.

## Send a request

1. In a new terminal, set the base URL. For a hosted instance, replace the local URL with its HTTPS base URL (without a trailing slash).

   ```sh
   export BASE_URL=http://localhost:8000
   ```

2. Verify that the API is ready:

   ```sh
   curl --fail-with-body --silent --show-error "$BASE_URL/health"
   ```

   A successful response is `{"status":"ok"}`. If the service is unavailable, check the base URL and retry. If you're hosting the service yourself, check your terminal or [deployment logs](deploy.md#diagnose-issues).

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

   Arugula can be direct-sown in two periods: February 1–March 31 and August 1–September 30. The days to harvest are an estimate from the outdoor planting date.

## Next steps

- [Build a planting schedule](tutorial.md) with multiple requests.
- [Look up endpoints, parameters, and responses](api.md).
- To experiment interactively, open the `/docs` path on your API's base URL.
