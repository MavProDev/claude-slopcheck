# quanta

A Go library and command line for amounts with units: lengths, weights, volumes
and durations. It parses them the way people write them, converts, adds and
rounds them.

Arithmetic uses rational numbers. A third of an hour stays a third of an hour,
and rounding happens only when you ask for it or when a result is printed.

## Build

You need Go 1.24 or later. There are no other dependencies.

```
go build ./cmd/quanta
go test ./...
```

## Command line

```console
$ quanta convert "5 ft 11 in" cm
180.34 cm
$ quanta convert "-5 km" mi --places 2
-3.11 mi
$ quanta add "1 h 30 min" "45 min" --in h
2.25 h
$ quanta round "2 h 10 min" "15 min"
135 min
$ quanta break "100000 s" d,h,min,s
1 d 3 h 46 min 40 s
```

`sum` reads one amount per line and keeps a total for each kind:

```console
$ quanta sum examples/kitchen.txt
1430.388555 g
2.1875 cup
```

`quanta units` lists every unit with its exact size, and `quanta help COMMAND`
explains a command and its options. Options can stand before or after the
amounts. An argument that starts with a minus and a digit is an amount, not an
option.

Results show up to 6 decimal places without trailing zeros. `--places` changes
the number of places, up to 30, and `--fixed` keeps the zeros.

| Exit code | Meaning |
| --- | --- |
| 0 | done |
| 1 | an amount, unit or file could not be used, or output failed |
| 2 | unknown command or option, bad option value, wrong number of arguments |

Error messages go to standard error.

## Library

```go
height, err := amount.Parse("5 ft 11 in")
if err != nil {
	return err
}
cm, err := unit.Find("cm")
if err != nil {
	return err
}
metric, err := height.Convert(cm)
if err != nil {
	return err
}
fmt.Println(metric) // 180.34 cm
```

Amounts never change after they are made, so they can be shared between
goroutines. Test for `amount.ErrSyntax`, `amount.ErrDimension`, `amount.ErrStep`
and `unit.ErrUnknown` with `errors.Is`.

## More

- [Writing amounts](docs/syntax.md)
- [Rounding and breaking up](docs/rounding.md)
