# Data and methodology

## Source

The initial catalog is based on selected factual values from Table 1 of [Central North Carolina Planting Calendar for Annual Vegetables, Fruits, and Herbs](https://content.ces.ncsu.edu/central-north-carolina-planting-calendar-for-annual-vegetables-fruits-and-herbs), NC State Extension (AG-756-01), July 8, 2016, by Lucy Bradley, Chris Gunter, Julieta Sherk, and Liz Driscoll.

The initial subset is arugula, bush snap beans, beets, broccoli, carrots, sweet corn, cucumbers, leaf lettuce, radishes, summer squash, and tomatoes. The original calendar is the authoritative reference; this independent demo does not reproduce the full publication. Harvest estimate dates are calculated by adding the source's minimum and maximum days to harvest to the requested planting date.

## Geographic scope and hardiness zones

Planting recommendations are specific to Central North Carolina, primarily USDA plant hardiness zones 7b and 8a. They are not generalizable to all locations within these zones.

The zone metadata is based on the [2023 USDA Plant Hardiness Zone Map](https://planthardiness.ars.usda.gov/) and regional context from [NC State Extension](https://content.ces.ncsu.edu/design-tips-for-working-with-native-plants). Hardiness zones describe winter temperatures; they are not a substitute for local frost dates or growing-season conditions. The zones are informational and do not determine the API's planting windows. The planting calendar and zone map are separate data sources.

## Transform the calendar

The source uses two columns per month, corresponding to the first and fifteenth of each month, and identifies recommendations for direct sowing and transplanting. The catalog treats each column as a half-month slot (1–24), consolidates adjacent slots for the same method into one window, and retains separate spring and fall windows.

- For `seed`, days to harvest are measured from direct sowing outdoors.
- For `transplant`, days to harvest are measured from the date established seedlings are moved outdoors.
- Spacing is measured between plants in a row.
- Indoor seed-starting dates are not included. For crops such as tomatoes, the source recommends transplanting outdoors rather than direct sowing.

The version-controlled [JSON dataset](../data/crops.json) is imported into normalized `crops` and `planting_windows` tables by the catalog refresh command (`python -m scripts.refresh_catalog`). Each crop has a stable ID and one or more planting windows. The command updates the source-managed records in a transaction without creating duplicates. On Render, the web service runs the command as a [pre-deploy step](deploy.md#what-runs-where) before each new version starts.

## Limitations

- The source applies to Central North Carolina, not all climates or individual microclimates.
- Planting windows are approximations. Weather, cultivar, soil, pests, frost, and site conditions can change the result.
- The initial catalog is a subset of the available vegetables, not a comprehensive recommendation engine.
- The API does not use live weather or frost forecasts, determine planting density per bed, or store garden plans.

## Maintain the catalog

1. Check the source for changes before editing a crop.
2. Update the factual records in `data/crops.json`; keep crop IDs stable. Removing a crop from the file does not remove it from an existing database.
3. Retain disjoint windows and method-specific harvest timing.
4. Run the API tests and review an example calendar and harvest response. If a documented example changes, update the source schema example and regenerate the [API reference](api.md) as described in the [style guide](style-guide.md).
5. Commit source changes with a note about their provenance. Refresh the local database or [deploy the change](deploy.md#refresh-the-catalog) to apply it.
