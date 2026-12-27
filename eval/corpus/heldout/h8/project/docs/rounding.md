# Rounding and breaking up

## Modes

`--mode` says where a value between two steps goes.

| Mode | 2.5 | -2.5 | 3.5 | 2.7 | -2.7 |
| --- | --- | --- | --- | --- | --- |
| `half-away` (default) | 3 | -3 | 4 | 3 | -3 |
| `half-even` | 2 | -2 | 4 | 3 | -3 |
| `floor` | 2 | -3 | 3 | 2 | -3 |
| `ceil` | 3 | -2 | 4 | 3 | -2 |
| `trunc` | 2 | -2 | 3 | 2 | -2 |

For most commands the mode applies to the last decimal place that is printed.
`round` uses it to pick the multiple of the step, and prints the result with the
default mode.

```console
$ quanta round "52 min" "15 min"
45 min
$ quanta round "52 min" "15 min" --mode ceil
60 min
$ quanta convert "1 in" cm --places 1 --mode floor
2.5 cm
```

The step can be any amount above zero, in any unit of the same kind:

```console
$ quanta round "10 cm" "1/8 in"
3.875 in
```

A value that rounds to zero is printed without a sign:

```console
$ quanta convert "-1 nm" km
0 km
```

## Breaking up

`break` spreads an amount over units, given in any order. It leaves out units
that come to zero, and only the smallest unit gets decimals. If everything is
zero, the smallest unit is kept, as in `0 min`.

```console
$ quanta break "1.7 m" ft,in --places 1
5 ft 6.9 in
$ quanta break "119.96 s" min,s --places 1
2 min
$ quanta break "-90 min" h,min
-1 h 30 min
```

Each unit must be a whole number of the next smaller one. Miles and feet work,
miles and metres don't:

```console
$ quanta break "2 mi" mi,m
quanta: one mi is not a whole number of m
```
