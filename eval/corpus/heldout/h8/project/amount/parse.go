package amount

import (
	"errors"
	"fmt"
	"math/big"
	"regexp"
	"strings"

	"example.com/quanta/unit"
)

// ErrSyntax is wrapped by the errors Parse returns for text it can't read.
var ErrSyntax = errors.New("invalid amount")

var (
	fraction = regexp.MustCompile(`^(?:([0-9]+)\s+)?([0-9]+)/([0-9]+)`)
	decimal  = regexp.MustCompile(`^(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)`)
)

// Parse reads an amount such as "2.5 km", "1 1/2 cup" or "5 ft 11 in". An
// amount with several parts gets the unit of its last part.
func Parse(text string) (Amount, error) {
	rest, negative := cutSign(strings.TrimSpace(text))
	if rest == "" {
		return Amount{}, syntaxError(text, "it is empty")
	}
	var total Amount
	for first := true; rest != ""; first = false {
		value, after, err := number(rest)
		if err != nil {
			return Amount{}, syntaxError(text, err.Error())
		}
		name, next := unitText(after)
		if name == "" {
			return Amount{}, syntaxError(text, "a number has no unit")
		}
		if strings.HasPrefix(name, ",") {
			return Amount{}, syntaxError(text, "write 1234.5, without commas")
		}
		u, err := unit.Find(name)
		if err != nil {
			return Amount{}, fmt.Errorf("%w %q: %w", ErrSyntax, text, err)
		}
		part := Amount{value: value, unit: u}
		if first {
			total = part
		} else if total, err = extend(total, part); err != nil {
			return Amount{}, fmt.Errorf("%w %q: %w", ErrSyntax, text, err)
		}
		rest = next
	}
	if negative {
		total = total.Neg()
	}
	return total, nil
}

// extend adds the next part of a compound amount and moves to its unit.
func extend(total, part Amount) (Amount, error) {
	if total.Dimension() != part.Dimension() {
		return Amount{}, mismatch(total.unit, part.unit)
	}
	if unit.Ratio(total.unit, part.unit).Cmp(big.NewRat(1, 1)) <= 0 {
		return Amount{}, fmt.Errorf("%s can't follow %s, parts go from large to small",
			part.unit.Symbol(), total.unit.Symbol())
	}
	return part.Add(total)
}

func cutSign(text string) (rest string, negative bool) {
	for _, minus := range []string{"-", "\u2212"} {
		if after, ok := strings.CutPrefix(text, minus); ok {
			return strings.TrimSpace(after), true
		}
	}
	return strings.TrimSpace(strings.TrimPrefix(text, "+")), false
}

// number reads the number at the start of text and returns what follows it.
func number(text string) (*big.Rat, string, error) {
	if m := fraction.FindStringSubmatch(text); m != nil {
		if strings.Trim(m[3], "0") == "" {
			return nil, "", errors.New("a fraction divides by zero")
		}
		value, _ := new(big.Rat).SetString(m[2] + "/" + m[3])
		if m[1] != "" {
			whole, _ := new(big.Rat).SetString(m[1])
			value.Add(value, whole)
		}
		return value, text[len(m[0]):], nil
	}
	digits := decimal.FindString(text)
	if digits == "" {
		return nil, "", fmt.Errorf("expected a number at %q", text)
	}
	value, _ := new(big.Rat).SetString(digits)
	return value, text[len(digits):], nil
}

// unitText splits off everything up to the next number.
func unitText(text string) (name, rest string) {
	end := strings.IndexAny(text, "0123456789.")
	if end < 0 {
		end = len(text)
	}
	return strings.TrimSpace(text[:end]), text[end:]
}

func syntaxError(text, reason string) error {
	return fmt.Errorf("%w %q: %s", ErrSyntax, text, reason)
}
