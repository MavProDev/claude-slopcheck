// Package amount does exact arithmetic on numbers with units. Values are
// rational numbers, so nothing is lost until an amount is rounded or printed.
package amount

import (
	"errors"
	"fmt"
	"math/big"

	"example.com/quanta/unit"
)

// ErrDimension is wrapped by errors about amounts that measure different things.
var ErrDimension = errors.New("different kinds of amount")

// Amount is a number with a unit. It never changes after it is made. Get one
// from New or Parse; the zero Amount is not usable.
type Amount struct {
	value *big.Rat
	unit  unit.Unit
}

// New returns an amount of the given unit. It keeps its own copy of value.
func New(value *big.Rat, u unit.Unit) Amount {
	return Amount{value: new(big.Rat).Set(value), unit: u}
}

// Value returns a copy of the number.
func (a Amount) Value() *big.Rat { return new(big.Rat).Set(a.value) }

// Unit returns the unit the number counts.
func (a Amount) Unit() unit.Unit { return a.unit }

// Dimension returns what the amount measures.
func (a Amount) Dimension() unit.Dimension { return a.unit.Dimension() }

// Convert expresses the same amount in another unit.
func (a Amount) Convert(to unit.Unit) (Amount, error) {
	if a.Dimension() != to.Dimension() {
		return Amount{}, mismatch(a.unit, to)
	}
	if a.unit.Symbol() == to.Symbol() {
		return a, nil
	}
	value := unit.Ratio(a.unit, to)
	return Amount{value: value.Mul(value, a.value), unit: to}, nil
}

// Add returns a + b in the unit of a.
func (a Amount) Add(b Amount) (Amount, error) {
	b, err := b.Convert(a.unit)
	if err != nil {
		return Amount{}, err
	}
	return Amount{value: new(big.Rat).Add(a.value, b.value), unit: a.unit}, nil
}

// Neg returns -a.
func (a Amount) Neg() Amount {
	return Amount{value: new(big.Rat).Neg(a.value), unit: a.unit}
}

func mismatch(from, to unit.Unit) error {
	return fmt.Errorf("%w: %s is a %s, %s is a %s", ErrDimension,
		from.Symbol(), from.Dimension(), to.Symbol(), to.Dimension())
}
