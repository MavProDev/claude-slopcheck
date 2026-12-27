// Package unit holds the units of measurement that quanta knows and the exact
// ratios between them.
package unit

import (
	"errors"
	"fmt"
	"math/big"
	"slices"
	"strings"
)

// ErrUnknown is wrapped by the error Find returns for a unit it doesn't know.
var ErrUnknown = errors.New("unknown unit")

// Dimension is the kind of quantity a unit measures.
type Dimension string

const (
	Length   Dimension = "length"
	Weight   Dimension = "weight"
	Volume   Dimension = "volume"
	Duration Dimension = "duration"
)

// Dimensions returns every dimension in display order.
func Dimensions() []Dimension {
	return []Dimension{Length, Weight, Volume, Duration}
}

// Unit is one unit of measurement. Units come from Find and InDimension; the
// zero Unit is not usable.
type Unit struct {
	symbol    string
	name      string
	dimension Dimension
	factor    *big.Rat
	symbols   []string
	names     []string
}

// Symbol returns the short form used in output, such as "km".
func (u Unit) Symbol() string { return u.symbol }

// Name returns the singular full name, such as "kilometre".
func (u Unit) Name() string { return u.name }

// Dimension returns what the unit measures.
func (u Unit) Dimension() Dimension { return u.dimension }

// Spellings returns every other accepted spelling, symbols first.
func (u Unit) Spellings() []string {
	return append(append([]string{}, u.symbols...), u.names...)
}

// Ratio returns how many of unit b make up one unit a. Both must have the same
// dimension.
func Ratio(a, b Unit) *big.Rat {
	return new(big.Rat).Quo(a.factor, b.factor)
}

// Base returns the unit that the others of a dimension are defined by.
func Base(d Dimension) Unit {
	return bySymbol[baseSymbols[d]]
}

// InDimension returns the units of one dimension, smallest first.
func InDimension(d Dimension) []Unit {
	var found []Unit
	for _, u := range all {
		if u.dimension == d {
			found = append(found, u)
		}
	}
	return found
}

// Find looks a unit up by symbol or name. Symbols are case-sensitive, names
// are not.
func Find(text string) (Unit, error) {
	text = strings.Join(strings.Fields(text), " ")
	if u, ok := bySymbol[text]; ok {
		return u, nil
	}
	if u, ok := byName[strings.ToLower(text)]; ok {
		return u, nil
	}
	for _, u := range all {
		same := func(s string) bool { return strings.EqualFold(s, text) }
		if same(u.symbol) || slices.ContainsFunc(u.symbols, same) {
			return Unit{}, fmt.Errorf("%w %q, did you mean %q?", ErrUnknown, text, u.symbol)
		}
	}
	return Unit{}, fmt.Errorf("%w %q", ErrUnknown, text)
}
