# API reference

The NC Garden Planning API is a read-only JSON API for selected outdoor annual vegetables in Central North Carolina. No authentication is required.

## Quickstart

After [starting the API locally](../README.md#run-locally), set a base URL:

```sh
export BASE_URL=http://localhost:8000
```

For a deployed service, use its HTTPS URL instead. Make a request to find crops you can direct-sow in April:

```sh
curl "$BASE_URL/calendar?month=4&method=seed"
```

Find a crop's stable `crop_id` in the response, choose a planting date within its recommended window, and request a harvest estimate:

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

These dates are estimates, not guarantees of maturity.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Service overview and links. |
| GET | `/health` | Check database availability. |
| GET | `/crops` | List crops, optionally filtered by planting month or method. |
| GET | `/crops/{crop_id}` | Retrieve a single crop. |
| GET | `/calendar` | List the planting windows that overlap a month. |
| GET | `/harvest-estimate` | Estimate a range of harvest dates. |

The machine-readable contract is at `/openapi.json`; the interactive reference is at `/docs`.

### Get service overview

`GET /`

Returns the service name, geographic scope, typical USDA hardiness zones, map edition year, separate planting calendar and zone-map source URLs, and links to the API reference and health endpoint. The zones are contextual metadata, not a filter or a guarantee that the planting calendar applies elsewhere in those zones.

### List crops

`GET /crops`

| Query parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `month` | integer | No | Calendar month, 1–12. |
| `method` | string | No | `seed` or `transplant`. |

When both filters are set, a crop must have at least one planting window that satisfies both conditions. The response includes **all** planting windows for each matching crop, not just those matching the filters. Returns an empty array if nothing matches.

### Get a crop

`GET /crops/{crop_id}`

| Path parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `crop_id` | string | Yes | Stable, lowercase crop identifier, such as `arugula`. |

```sh
curl "$BASE_URL/crops/arugula"
```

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

Spacing is measured in inches between plants in a row. A planting window's start and end are inclusive half-month periods, not a fixed day or year:

- `half: 1` means days 1–14.
- `half: 2` means day 15 through the last day of the month (including February 29 in leap years).

In this example, direct-seeding arugula is recommended from February 1 to March 31 and from August 1 to September 30.

### List planting windows

`GET /calendar`

| Query parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `month` | integer | Yes | Calendar month, 1–12. |
| `method` | string | No | `seed` or `transplant`. |

Returns an array of objects with `crop_id`, `crop_name`, and `window`. Unlike the crop list, this endpoint only returns matching planting windows. A window that spans multiple months is returned in full for each month it overlaps.

### Estimate harvest dates

`GET /harvest-estimate`

| Query parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `crop_id` | string | Yes | Stable crop identifier. |
| `planting_date` | ISO date | Yes | Outdoor planting date in YYYY-MM-DD format. |
| `method` | string | Yes | `seed` or `transplant`. |

The API identifies the planting window matching the date and method, then adds the minimum and maximum days to harvest to the planting date. The dates are calculated independently of the actual growing conditions. A planting date outside a supported window or a method not recommended for the crop returns HTTP 422 rather than an estimate. These cases return distinct error messages so you can correct the appropriate parameter.

## Errors

| Status | Meaning | What to do |
| --- | --- | --- |
| 404 | Unknown crop ID. | List crops to find a supported ID. |
| 422 | Invalid or missing parameter, or unsupported planting date or method. | Check the query parameters and the crop's supported methods and planting windows. |
| 503 | Catalog or database unavailable. | Retry later. On a free Render service, allow for cold starts. |

For application errors, the response contains a `detail` string. Framework validation errors contain a `detail` array describing the invalid fields.

```json
{"detail": "Crop not found. Use GET /crops to find a valid crop ID."}
```

## Data provenance

See [Data and methodology](data.md) for the source, transformation rules, and constraints.
