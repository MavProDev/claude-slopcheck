package amount

import (
	"errors"
	"fmt"
	"math/big"
	"strings"
)

// ErrStep is returned when a step is zero or negative.
var ErrStep = errors.New("the step must be more than zero")

// Mode says which way a value between two steps goes.
type Mode int

const (
	HalfAway Mode = iota // nearest, ties away from zero
	HalfEven             // nearest, ties to the even step
	Floor                // towards minus infinity
	Ceil                 // towards plus infinity
	Trunc                // towards zero
)

var modeNames = []string{"half-away", "half-even", "floor", "ceil", "trunc"}

// ParseMode finds a mode by its name.
func ParseMode(name string) (Mode, error) {
	for i, known := range modeNames {
		if name == known {
			return Mode(i), nil
		}
	}
	return 0, fmt.Errorf("unknown mode %q, use one of %s", name, strings.Join(modeNames, ", "))
}

// Round returns the multiple of step that a rounds to, in the unit of step.
func (a Amount) Round(step Amount, mode Mode) (Amount, error) {
	steps, err := a.per(step)
	if err != nil {
		return Amount{}, err
	}
	return step.times(roundRat(steps, mode)), nil
}

// per returns how many steps make up a.
func (a Amount) per(step Amount) (*big.Rat, error) {
	if step.value.Sign() <= 0 {
		return nil, ErrStep
	}
	a, err := a.Convert(step.unit)
	if err != nil {
		return nil, err
	}
	return new(big.Rat).Quo(a.value, step.value), nil
}

func (a Amount) times(n *big.Int) Amount {
	value := new(big.Rat).SetInt(n)
	return Amount{value: value.Mul(value, a.value), unit: a.unit}
}

// roundRat rounds to a whole number.
func roundRat(r *big.Rat, mode Mode) *big.Int {
	whole, rest := new(big.Int).QuoRem(r.Num(), r.Denom(), new(big.Int))
	if rest.Sign() == 0 {
		return whole
	}
	twice := new(big.Int).Abs(rest)
	half := twice.Lsh(twice, 1).Cmp(r.Denom())

	var outward bool
	switch mode {
	case HalfEven:
		outward = half > 0 || half == 0 && whole.Bit(0) == 1
	case Floor:
		outward = r.Sign() < 0
	case Ceil:
		outward = r.Sign() > 0
	case Trunc:
		outward = false
	default:
		outward = half >= 0
	}
	if outward {
		whole.Add(whole, big.NewInt(int64(r.Sign())))
	}
	return whole
}
