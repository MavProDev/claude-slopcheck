package unit

import (
	"errors"
	"math/big"
	"testing"
)

func mustFind(t *testing.T, text string) Unit {
	t.Helper()
	u, err := Find(text)
	if err != nil {
		t.Fatal(err)
	}
	return u
}

func TestRatios(t *testing.T) {
	for _, c := range []struct{ a, b, want string }{
		{"um", "nm", "1000"}, {"mm", "um", "1000"}, {"cm", "mm", "10"}, {"m", "cm", "100"},
		{"km", "m", "1000"}, {"in", "mm", "25.4"}, {"ft", "in", "12"}, {"yd", "ft", "3"},
		{"mi", "yd", "1760"}, {"nmi", "m", "1852"},
		{"g", "mg", "1000"}, {"kg", "g", "1000"}, {"t", "kg", "1000"}, {"lb", "g", "453.59237"},
		{"lb", "oz", "16"}, {"st", "lb", "14"}, {"ton", "lb", "2000"},
		{"cl", "ml", "10"}, {"dl", "cl", "10"}, {"l", "dl", "10"}, {"gal", "l", "3.785411784"},
		{"gal", "qt", "4"}, {"qt", "pt", "2"}, {"pt", "cup", "2"}, {"cup", "floz", "8"},
		{"floz", "tbsp", "2"}, {"tbsp", "tsp", "3"},
		{"s", "ms", "1000"}, {"min", "s", "60"}, {"h", "min", "60"}, {"d", "h", "24"}, {"wk", "d", "7"},
	} {
		want, _ := new(big.Rat).SetString(c.want)
		if got := Ratio(mustFind(t, c.a), mustFind(t, c.b)); got.Cmp(want) != 0 {
			t.Errorf("1 %s = %s %s, want %s", c.a, got.RatString(), c.b, c.want)
		}
	}
}

func TestFind(t *testing.T) {
	for text, want := range map[string]string{
		"km": "km", "Kilometers": "km", "FEET": "ft", "'": "ft", "\u2033": "in", "L": "l",
		"fl  oz": "floz", "Nautical Miles": "nmi", "metric ton": "t", "tons": "ton", "\u00b5m": "um", "\u03bcm": "um",
	} {
		if got := mustFind(t, text).Symbol(); got != want {
			t.Errorf("Find(%q) = %s, want %s", text, got, want)
		}
	}
}

func TestEverySpellingFindsItsUnit(t *testing.T) {
	for _, u := range all {
		for _, text := range append(u.Spellings(), u.Symbol(), u.Name()) {
			if got := mustFind(t, text); got.Symbol() != u.Symbol() {
				t.Errorf("Find(%q) = %s, want %s", text, got.Symbol(), u.Symbol())
			}
		}
	}
}

func TestFindUnknown(t *testing.T) {
	for text, want := range map[string]string{
		"KG":      `unknown unit "KG", did you mean "kg"?`,
		"Hrs":     `unknown unit "Hrs", did you mean "h"?`,
		"furlong": `unknown unit "furlong"`,
		"":        `unknown unit ""`,
	} {
		_, err := Find(text)
		if !errors.Is(err, ErrUnknown) || err.Error() != want {
			t.Errorf("Find(%q): %v, want %s", text, err, want)
		}
	}
}

func TestInDimensionIsSorted(t *testing.T) {
	count := 0
	for _, d := range Dimensions() {
		units := InDimension(d)
		count += len(units)
		for i, u := range units {
			if u.Dimension() != d {
				t.Errorf("%s listed under %s", u.Symbol(), d)
			}
			if i > 0 && Ratio(u, units[i-1]).Cmp(big.NewRat(1, 1)) <= 0 {
				t.Errorf("%s is not larger than %s", u.Symbol(), units[i-1].Symbol())
			}
		}
		if Base(d).factor.Cmp(big.NewRat(1, 1)) != 0 {
			t.Errorf("base of %s has a factor", d)
		}
	}
	if count != len(all) {
		t.Errorf("%d units in dimensions, want %d", count, len(all))
	}
}
