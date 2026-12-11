# Build a planting schedule

In this tutorial, you'll use the API to find vegetables to direct sow in April, select a crop, and estimate when you can harvest it. By the end, you'll have a planting schedule with a crop, planting method, recommended spacing, planting date, and estimated harvest dates.

## Before you begin

Complete the [quickstart](quickstart.md), including setting the `BASE_URL` environment variable in your current terminal.

## 1. Find crops to direct sow in April

Request planting windows that overlap April, filtering by the `seed` method:

```sh
curl --fail-with-body --silent --show-error "$BASE_URL/calendar?month=4&method=seed"
```

Look for the entry with `crop_id` set to `sweet-corn`. It contains a planting window from March 15 to May 31 and a harvest estimate of 85–90 days from outdoor sowing.

The calendar returns only matching windows, while the crop endpoint returns all windows for a matching crop.

## 2. Check the crop's planting recommendations

Retrieve sweet corn by its ID:

```sh
curl --fail-with-body --silent --show-error "$BASE_URL/crops/sweet-corn"
```

The crop's recommended in-row spacing is 12 inches. Choose April 15, 2027, as an example planting date within the recommended window.

## 3. Estimate harvest dates

Send the crop ID, planting method, and date to the harvest estimate endpoint:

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

You now have the data needed for a planting schedule:

| Crop | Method | In-row spacing | Planting date | Estimated harvest dates |
| --- | --- | --- | --- | --- |
| Sweet corn | Direct sowing | 12 inches | April 15, 2027 | July 9–14, 2027 |

The API does not save the schedule. You can use these values in your own application or spreadsheet. Harvest timing is approximate and varies with cultivar, weather, and site conditions.

## 4. Recover from an unsupported planting date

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

Try the same workflow with a different crop or planting method. See the [API reference](api.md) for available filters and response fields, and [data and methodology](data.md) for the geographic scope and limitations.
