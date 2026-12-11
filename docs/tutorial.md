# Build a planting schedule

In this tutorial, you'll use the API to find vegetables to direct sow in April and estimate when you can harvest them. By the end, you'll have a planting schedule for three crops, including their planting methods, recommended spacing, planting dates, and estimated harvest dates.

## Before you begin

Complete the [quickstart](quickstart.md), including setting the `BASE_URL` environment variable in your current terminal.

## 1. Find crops to direct sow in April

Request planting windows that overlap April, filtering by the `seed` method:

```sh
curl --fail-with-body --silent --show-error "$BASE_URL/calendar?month=4&method=seed"
```

Look for the entries for radishes (`radishes`), summer squash (`summer-squash`), and sweet corn (`sweet-corn`). All three have planting windows that include April 15. They mature at different rates, so you can plant them on the same date and harvest them at different times.

## 2. Check the crops' planting recommendations

Retrieve the three crops by their IDs:

```sh
curl --fail-with-body --silent --show-error "$BASE_URL/crops/radishes"
curl --fail-with-body --silent --show-error "$BASE_URL/crops/summer-squash"
curl --fail-with-body --silent --show-error "$BASE_URL/crops/sweet-corn"
```

Use the `spacing_inches_min` and `spacing_inches_max` values in each response to determine recommended in-row spacing. Radishes need 1 inch, summer squash needs 24 inches, and sweet corn needs 12 inches.

Choose April 15, 2027, as the planting date for all three crops. Each crop has a recommended direct sowing window that includes this date.

## 3. Estimate harvest dates

For each crop, send its ID, planting method, and date to the harvest estimate endpoint.

For radishes:

```sh
curl "$BASE_URL/harvest-estimate?crop_id=radishes&planting_date=2027-04-15&method=seed"
```

```json
{
  "crop_id": "radishes",
  "method": "seed",
  "planting_date": "2027-04-15",
  "earliest_harvest": "2027-05-05",
  "latest_harvest": "2027-05-10"
}
```

For summer squash:

```sh
curl "$BASE_URL/harvest-estimate?crop_id=summer-squash&planting_date=2027-04-15&method=seed"
```

```json
{
  "crop_id": "summer-squash",
  "method": "seed",
  "planting_date": "2027-04-15",
  "earliest_harvest": "2027-06-04",
  "latest_harvest": "2027-06-14"
}
```

For sweet corn:

```sh
curl "$BASE_URL/harvest-estimate?crop_id=sweet-corn&planting_date=2027-04-15&method=seed"
```

```json
{
  "crop_id": "sweet-corn",
  "method": "seed",
  "planting_date": "2027-04-15",
  "earliest_harvest": "2027-07-09",
  "latest_harvest": "2027-07-14"
}
```

## 4. Build a planting schedule

Combine the spacing and estimated harvest dates from the responses to create your schedule, ordered by estimated harvest date:

| Crop | Method | In-row spacing | Planting date | Estimated harvest dates |
| --- | --- | --- | --- | --- |
| Radishes | Direct sowing | 1 inch | April 15, 2027 | May 5–10, 2027 |
| Summer squash | Direct sowing | 24 inches | April 15, 2027 | June 4–14, 2027 |
| Sweet corn | Direct sowing | 12 inches | April 15, 2027 | July 9–14, 2027 |

You now have three crops to plant in April, with estimated harvest dates spanning May to July. Use this schedule as a starting point for your own application or spreadsheet. The API does not calculate garden bed capacity or save the schedule. Harvest timing is approximate and varies with cultivar, weather, and site conditions.

## 5. Recover from an unsupported planting date

Try estimating harvest dates for March 14, one day before the window starts:

```sh
curl -i "$BASE_URL/harvest-estimate?crop_id=sweet-corn&planting_date=2027-03-14&method=seed"
```

The API returns HTTP 422 with a message explaining how to correct the request:

```json
{
  "detail": "The planting date is outside the recommended windows for this crop and method. Use GET /crops/{crop_id} to check its planting windows."
}
```

Use the crop's planting windows to select a supported date and retry the request.

## Next steps

Try the same workflow with different crops, planting dates, or planting methods. See the [API reference](api.md) for available filters and response fields, and [data and methodology](data.md) for the geographic scope and limitations.
