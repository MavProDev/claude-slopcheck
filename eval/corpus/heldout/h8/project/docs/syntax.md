# Writing amounts

An amount is a number and a unit. The space between them is optional.

| Written | Means |
| --- | --- |
| `2.5 km`, `2.5km` | a decimal number |
| `.5 l` | the zero before the point can be left out |
| `3/4 in` | a fraction |
| `1 1/2 cup` | a whole number and a fraction |
| `5 ft 11 in`, `5'11"` | several parts |
| `1h30min` | several parts without spaces |
| `-1 h 30 min` | minus ninety minutes |

## Numbers

Use a point for decimals. Commas are rejected, because `1,500` means different
things in different countries. Exponents such as `1e3` are not supported.

## Several parts

Parts go from large units to small ones and must be of the same kind. A sign is
allowed only at the front and applies to the whole amount. The amount as a whole
gets the unit of its last part:

```console
$ quanta add "5 ft 11 in" "1 ft"
83 in
$ quanta add "1 ft" "5 ft 11 in"
6.916667 ft
```

A later part may be larger than one of the unit before it, so `1 h 90 min` is two
and a half hours.

## Units

Symbols are case-sensitive and names are not: `kg`, `kilogram` and `Kilograms`
work, `KG` doesn't. The error for a symbol in the wrong case suggests the right
one:

```console
$ quanta convert "5 KG" g
quanta: invalid amount "5 KG": unknown unit "KG", did you mean "kg"?
```

Names can be singular or plural, in British or American spelling. Some details
to know:

- Cups, spoons, fluid ounces, pints, quarts and gallons are the US customary
  ones. A gallon is 3.785411784 litres.
- `t` is the metric tonne of 1000 kg, `ton` the US short ton of 2000 lb.
- `nmi` is the nautical mile of 1852 m.
- A day is always 24 hours. Months and years are left out because their length
  varies.

## Lists for `sum`

One amount per line. Blank lines are skipped, and so is everything from a `#` to
the end of the line. If a line can't be read, `sum` names its number and prints
no totals. A list without any amounts is an error.
