# Config file

The config is a TOML file. A setting that tallybill does not know is an error,
so typing mistakes don't go unnoticed. `examples/tallybill.toml` is a complete
example.

## `[business]`

| Setting | Meaning | Default |
| --- | --- | --- |
| `name` | Your name on the invoice | required |
| `address` | List of address lines | none |
| `currency` | Printed after totals | `EUR` |
| `prefix` | First part of invoice numbers | `INV` |
| `footer` | One line at the bottom | none |

## `[clients.ID]`

| Setting | Meaning | Default |
| --- | --- | --- |
| `name` | Name on the invoice | the id |
| `address` | List of address lines | none |
| `aliases` | Other names used in time entries | none |
| `increment` | Minutes to round up to: 6, 15, 30 or 60 | 6 |
| `tax` | Tax in percent | 0 |
| `terms` | Days until payment is due | 30 |
| `discount` | `"10%"`, or an amount such as `50` | none |
| `exempt_projects` | Projects without tax | none |

Two clients can't share a name or alias.

Each entry is rounded up to the increment by itself. An entry of 1:40 with an
increment of 15 is billed as 1:45.

The discount comes off every invoice of the client, before tax. If an invoice
has both taxed and exempt projects, the discount is spread over them in
proportion to their amounts. Tax is rounded to the cent, half a cent upwards.

## `[[clients.ID.rates]]`

A client has one or more rate tables.

| Setting | Meaning | Default |
| --- | --- | --- |
| `from` | First day on which the table applies | always |
| `hourly` | Rate per hour, a whole number | required |
| `people` | Rates of people who differ from `hourly` | none |

The table with the latest `from` that is not after the day of the work applies.
The day of the invoice does not matter. A later table replaces the earlier one
completely, so repeat the `people` who still have their own rate.
