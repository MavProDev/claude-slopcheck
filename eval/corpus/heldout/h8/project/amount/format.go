package amount

import (
	"math/big"
	"strings"
)

const (
	// DefaultPlaces is the number of decimal places String shows at most.
	DefaultPlaces = 6
	// MaxPlaces is the largest number of decimal places that can be asked for.
	MaxPlaces = 30
)

// Format says how to print an amount.
type Format struct {
	Places int  // decimal places, kept between 0 and MaxPlaces
	Fixed  bool // keep trailing zeros
	Mode   Mode // how to round to Places
}

// String prints the amount with up to DefaultPlaces decimal places.
func (a Amount) String() string {
	return a.Format(Format{Places: DefaultPlaces})
}

// Format prints the number, a space and the symbol of the unit.
func (a Amount) Format(f Format) string {
	return f.number(a.value) + " " + a.unit.Symbol()
}

func (f Format) number(value *big.Rat) string {
	places := clampPlaces(f.Places)
	scaled := new(big.Rat).SetInt(pow10(places))
	n := roundRat(scaled.Mul(scaled, value), f.Mode)

	digits := new(big.Int).Abs(n).String()
	if missing := places + 1 - len(digits); missing > 0 {
		digits = strings.Repeat("0", missing) + digits
	}
	point := len(digits) - places
	text, decimals := digits[:point], digits[point:]
	if !f.Fixed {
		decimals = strings.TrimRight(decimals, "0")
	}
	if decimals != "" {
		text += "." + decimals
	}
	if n.Sign() < 0 {
		text = "-" + text
	}
	return text
}

func clampPlaces(places int) int {
	return min(max(places, 0), MaxPlaces)
}

func pow10(n int) *big.Int {
	return new(big.Int).Exp(big.NewInt(10), big.NewInt(int64(n)), nil)
}
