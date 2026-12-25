# parcelkit

Shipping fees and labels for small shops. All amounts are in cents.

## Fees

- Orders of 5000 cents or more ship free.
- Other orders pay 100 cents per started kilogram: 1 g to 1000 g is one unit, 1001 g to 2000 g is two.
- Express adds 50% to the fee, rounded half up to a whole cent.

## Library

- `loadRates(path)` reads a JSON rates file. A missing file means the default rates. A file that isn't valid JSON
  throws, so a typo never changes prices.
- `saveLabels(dir, labels)` writes one file per label. When the promise resolves, every label is on disk.
- `sortByWeight(parcels)` returns a new list, heaviest first.

## Command line

    parcelkit fee <order-cents> <grams> [--express]
    parcelkit label <dir> <name>...

Bad input prints a message and exits with status 2, so scripts can rely on it.

## Tests

`npm test`. Fees, rates files, labels and the command line are all covered.
