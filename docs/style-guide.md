# Documentation style guide

Use these conventions when contributing to the NC Garden Planning API documentation. Prioritize accuracy, usability, and consistency over rigid adherence to style rules.

## Structure content by user need

| User need | Content type | Location |
| --- | --- | --- |
| Understand the project and development prerequisites | Setup and orientation | [README](../README.md) |
| Start the API and make a first successful request | Quickstart | [Quickstart](quickstart.md) |
| Complete a realistic workflow | Tutorial | [Planting schedule tutorial](tutorial.md) |
| Look up a contract detail | Reference | [API reference](api.md) |
| Deploy or troubleshoot the service | How-to guide | [Deployment guide](deploy.md) |
| Understand sources and design decisions | Explanation | [Data and methodology](data.md) |

Link to the relevant document rather than maintaining the same instructions in multiple places. Keep the reference generated from OpenAPI; edit the descriptions and examples in [app/main.py](../app/main.py), not the generated Markdown.

## Voice and formatting

- Use sentence case for headings and endpoint summaries.
- Address the reader as "you" in instructions; use active voice and imperative verbs for steps.
- Start procedures with prerequisites. Say where commands run, identify placeholders, and show how to recognize success.
- Use numbered lists for sequences and bulleted lists for unordered information.
- Use code formatting for paths, commands, field names, enum values, and literal output.
- Bold UI labels. Leave menu-path separators unbolded (for example, **New** > **Blueprint**).
- Use fenced code blocks with a language identifier (`sh`, `json`, or `python`).
- Use descriptive link text rather than "click here."
- Use complete sentences in descriptions. Keep labels and headings concise.
- Use “to” for date ranges in prose (February 1 to March 31). Use an unspaced en dash for date ranges in tables and compact labels (February 1–March 31), and for numeric ranges (40–50 days).

## Terminology

| Use | Meaning |
| --- | --- |
| crop | A vegetable represented in the catalog. |
| planting window | A recurring inclusive period recommended for outdoor planting. |
| direct sowing | Planting seeds outdoors in their growing location; the API value is `seed`. |
| transplanting | Planting a seedling outdoors; the API value is `transplant`. |
| estimated harvest dates | A calculated earliest and latest harvest date, not a prediction or guarantee. |
| USDA plant hardiness zone | Climate context based on winter temperatures; not a planting calendar or a substitute for regional recommendations. |

Use inches for in-row spacing, calendar days for days to harvest, and `YYYY-MM-DD` for date parameters and response values. Explain that half-month boundaries are inclusive and that `half: 2` extends through the actual last day of the month, including leap years.

## Write API reference content

- Summarize operations using a verb and object, such as "List planting windows."
- Describe each parameter's purpose, type, allowed values, units, required status, and omission behavior where applicable.
- Explain response behavior that isn't apparent from the field name, especially filtering, empty results, and inclusive boundaries.
- Distinguish source data from calculated values.
- Document expected errors with status codes, causes, and recovery guidance.
- Use realistic request and response examples. Avoid placeholders in JSON response examples.

## Maintain and verify documentation

From the repository root, with the development dependencies installed:

```sh
python -m scripts.generate_reference
python -m unittest discover -s tests -v
python -m scripts.generate_reference --check
```

The tests verify the OpenAPI descriptions and examples, selected tutorial responses, and API behavior. CI rejects an out-of-date generated API reference. Commit changes to the schema and its generated reference together.

Before opening a PR, check that:

- The first-time reader can follow the steps in order without guessing.
- Requests and output examples match the current implementation.
- Descriptions explain behavior, including boundaries and failure cases.
- Sources and limitations are accurate and linked.
- The change belongs in the intended content type; related docs link instead of duplicating it.
