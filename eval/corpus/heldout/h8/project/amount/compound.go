package amount

import (
	"errors"
	"fmt"
	"math/big"
	"slices"
	"strings"

	"example.com/quanta/unit"
)

// Compound is an amount spread over several units, such as 5 ft 11 in.
type Compound struct {
	Negative bool     // the sign of the whole
	Parts    []Amount // none negative, large to small, zero parts left out
}

// Break spreads an amount over the given units, in any order. Only the
// smallest unit gets decimals, rounded to the given number of places. Each unit
// must be a whole number of the next smaller one.
func (a Amount) Break(units []unit.Unit, places int, mode Mode) (Compound, error) {
	if len(units) == 0 {
		return Compound{}, errors.New("no units to break into")
	}
	for _, u := range units {
		if u.Dimension() != a.Dimension() {
			return Compound{}, mismatch(a.unit, u)
		}
	}
	units = slices.Clone(units)
	slices.SortFunc(units, func(x, y unit.Unit) int {
		return unit.Ratio(y, x).Cmp(big.NewRat(1, 1))
	})
	for i, u := range units[1:] {
		if u.Symbol() == units[i].Symbol() {
			return Compound{}, fmt.Errorf("%s is listed twice", u.Symbol())
		}
		if !unit.Ratio(units[i], u).IsInt() {
			return Compound{}, fmt.Errorf("one %s is not a whole number of %s",
				units[i].Symbol(), u.Symbol())
		}
	}

	last := units[len(units)-1]
	tick := New(new(big.Rat).SetFrac(big.NewInt(1), pow10(clampPlaces(places))), last)
	rest, err := a.Round(tick, mode)
	if err != nil {
		return Compound{}, err
	}
	result := Compound{Negative: rest.value.Sign() < 0}
	if result.Negative {
		rest = rest.Neg()
	}
	for _, u := range units[:len(units)-1] {
		one := New(unit.Ratio(u, last), last)
		count, err := rest.per(one)
		if err != nil {
			return Compound{}, err
		}
		whole := roundRat(count, Trunc)
		if whole.Sign() == 0 {
			continue
		}
		result.Parts = append(result.Parts, New(new(big.Rat).SetInt(whole), u))
		rest, err = rest.Add(one.times(whole).Neg())
		if err != nil {
			return Compound{}, err
		}
	}
	if rest.value.Sign() != 0 || len(result.Parts) == 0 {
		result.Parts = append(result.Parts, rest)
	}
	return result, nil
}

// String prints the parts with one sign in front, in a form Parse reads.
func (c Compound) String() string {
	parts := make([]string, len(c.Parts))
	for i, p := range c.Parts {
		parts[i] = p.Format(Format{Places: MaxPlaces})
	}
	text := strings.Join(parts, " ")
	if c.Negative {
		return "-" + text
	}
	return text
}
