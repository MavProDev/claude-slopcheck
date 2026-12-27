package amount

import (
	"errors"
	"fmt"
	"math/big"
	"slices"
	"strings"
	"testing"

	"example.com/quanta/unit"
)

func parse(t *testing.T, text string) Amount {
	t.Helper()
	a, err := Parse(text)
	if err != nil {
		t.Fatal(err)
	}
	return a
}

func find(t *testing.T, text string) unit.Unit {
	t.Helper()
	u, err := unit.Find(text)
	if err != nil {
		t.Fatal(err)
	}
	return u
}

// expect compares the exact number and the unit.
func expect(t *testing.T, label string, got Amount, number, symbol string) {
	t.Helper()
	want, ok := new(big.Rat).SetString(number)
	if !ok {
		t.Fatalf("bad number %q", number)
	}
	if got.value.Cmp(want) != 0 || got.unit.Symbol() != symbol {
		t.Errorf("%s = %s %s, want %s %s", label, got.value.RatString(), got.unit.Symbol(), number, symbol)
	}
}

func TestParse(t *testing.T) {
	for _, c := range []struct{ text, number, symbol string }{
		{"2.5 km", "2.5", "km"}, {" 2.5km ", "2.5", "km"}, {".5 l", "0.5", "l"}, {"007 s", "7", "s"},
		{"3/4 in", "3/4", "in"}, {"1 1/2 cup", "3/2", "cup"}, {"5 ft 11 in", "71", "in"},
		{`5'11"`, "71", "in"}, {"5 ft 11 1/2 in", "71.5", "in"}, {"1h30min", "90", "min"},
		{"-1 h 30 min", "-90", "min"}, {"\u22123 m", "-3", "m"}, {"- 3 m", "-3", "m"}, {"+3 m", "3", "m"},
		{"1 h 90 min", "150", "min"}, {"1 d 2 h 3 min", "1563", "min"}, {"2 fl oz", "2", "floz"},
		{"1/3 h", "1/3", "h"}, {"0 m", "0", "m"},
	} {
		expect(t, c.text, parse(t, c.text), c.number, c.symbol)
	}
}

func TestParseErrors(t *testing.T) {
	for _, c := range []struct{ text, reason string }{
		{"", "empty"}, {" - ", "empty"}, {"km", "expected a number"}, {"5", "no unit"}, {"5 ft 11", "no unit"},
		{"5 11 in", "no unit"}, {"5. m", "no unit"}, {"1,500 m", "without commas"}, {"1/0 m", "divides by zero"},
		{"1 1/00 m", "divides by zero"}, {"--5 m", "expected a number"}, {"5 ft -3 in", "unknown unit"},
		{"1e3 m", "unknown unit"}, {"5 ft 3 kg", "ft is a length, kg is a weight"},
		{"11 in 5 ft", "ft can't follow in"}, {"5 ft 3 ft", "ft can't follow ft"},
	} {
		_, err := Parse(c.text)
		if !errors.Is(err, ErrSyntax) || !strings.Contains(err.Error(), c.reason) {
			t.Errorf("Parse(%q): %v, want %q", c.text, err, c.reason)
		}
	}
	if _, err := Parse("5 foo"); !errors.Is(err, unit.ErrUnknown) {
		t.Errorf("unknown unit: %v", err)
	}
	if _, err := Parse("5 ft 3 kg"); !errors.Is(err, ErrDimension) {
		t.Errorf("mixed kinds: %v", err)
	}
}

func TestArithmetic(t *testing.T) {
	a, b := parse(t, "1 1/3 h"), parse(t, "20 min")
	sum, err := a.Add(b)
	if err != nil {
		t.Fatal(err)
	}
	expect(t, "sum", sum, "5/3", "h")
	expect(t, "a after Add", a, "4/3", "h")
	expect(t, "b after Add", b, "20", "min")
	expect(t, "negated", a.Neg(), "-4/3", "h")

	same, err := a.Convert(a.unit)
	if err != nil {
		t.Fatal(err)
	}
	same.Value().SetInt64(9)
	expect(t, "a after changing a copy", a, "4/3", "h")

	value := big.NewRat(1, 2)
	made := New(value, a.unit)
	value.SetInt64(9)
	expect(t, "New after changing its argument", made, "1/2", "h")
}

func TestDimensionErrors(t *testing.T) {
	m, kg := parse(t, "1 m"), parse(t, "1 kg")
	_, convert := m.Convert(kg.unit)
	_, add := m.Add(kg)
	_, round := m.Round(kg, HalfAway)
	_, broken := m.Break([]unit.Unit{kg.unit}, 0, HalfAway)
	for i, err := range []error{convert, add, round, broken} {
		if !errors.Is(err, ErrDimension) {
			t.Errorf("case %d: %v", i, err)
		}
	}
}

func TestModes(t *testing.T) {
	values := []string{"2.5", "-2.5", "3.5", "2.7", "-2.7", "-0.5", "2.2", "-2.2", "-3"}
	for name, want := range map[string]string{
		"half-away": "3 -3 4 3 -3 -1 2 -2 -3",
		"half-even": "2 -2 4 3 -3 0 2 -2 -3",
		"floor":     "2 -3 3 2 -3 -1 2 -3 -3",
		"ceil":      "3 -2 4 3 -2 0 3 -2 -3",
		"trunc":     "2 -2 3 2 -2 0 2 -2 -3",
	} {
		mode, err := ParseMode(name)
		if err != nil {
			t.Fatal(err)
		}
		var got []string
		for _, v := range values {
			r, _ := new(big.Rat).SetString(v)
			got = append(got, roundRat(r, mode).String())
		}
		if text := strings.Join(got, " "); text != want {
			t.Errorf("%s: %s, want %s", name, text, want)
		}
	}
	if _, err := ParseMode("up"); err == nil {
		t.Error("mode up was accepted")
	}
}

func TestRound(t *testing.T) {
	for _, c := range []struct {
		a, step, number, symbol string
		mode                    Mode
	}{
		{"2 h 10 min", "15 min", "135", "min", HalfAway}, {"10 cm", "1/8 in", "31/8", "in", HalfAway},
		{"52 min", "1/4 h", "1", "h", Ceil}, {"-7 min", "2 min", "-6", "min", Trunc}, {"5 m", "2 m", "4", "m", HalfEven},
	} {
		got, err := parse(t, c.a).Round(parse(t, c.step), c.mode)
		if err != nil {
			t.Fatal(err)
		}
		expect(t, c.a+" by "+c.step, got, c.number, c.symbol)
	}
	for _, step := range []string{"0 m", "-1 m"} {
		if _, err := parse(t, "5 m").Round(parse(t, step), HalfAway); !errors.Is(err, ErrStep) {
			t.Errorf("step %s: %v", step, err)
		}
	}
}

func TestFormat(t *testing.T) {
	for _, c := range []struct {
		text string
		f    Format
		want string
	}{
		{"100 m", Format{}, "100 m"}, {"100 m", Format{Places: 2}, "100 m"}, {"100 m", Format{Places: 2, Fixed: true}, "100.00 m"},
		{"1.05 m", Format{Places: 3}, "1.05 m"}, {"0.005 m", Format{Places: 2}, "0.01 m"}, {"-0.05 m", Format{Places: 2}, "-0.05 m"},
		{"-0.004 m", Format{Places: 2}, "0 m"}, {"-0.004 m", Format{Places: 2, Fixed: true}, "0.00 m"},
		{"0.125 m", Format{Places: 2, Mode: HalfEven}, "0.12 m"}, {"9.99 m", Format{Places: 1}, "10 m"},
		{"1.5 m", Format{Places: -1}, "2 m"}, {"1/3 m", Format{Places: 99}, "0." + strings.Repeat("3", 30) + " m"},
	} {
		if got := parse(t, c.text).Format(c.f); got != c.want {
			t.Errorf("%s with %+v = %s, want %s", c.text, c.f, got, c.want)
		}
	}
	if got := parse(t, "2/3 h").String(); got != "0.666667 h" {
		t.Errorf("String = %s", got)
	}
}

func TestBreak(t *testing.T) {
	for _, c := range []struct {
		text, units string
		places      int
		mode        Mode
		want        string
	}{
		{"100000 s", "d h min s", 0, HalfAway, "1 d 3 h 46 min 40 s"}, {"100000 s", "s min d h", 0, HalfAway, "1 d 3 h 46 min 40 s"},
		{"71.25 in", "ft in", 2, HalfAway, "5 ft 11.25 in"}, {"119.96 s", "min s", 1, HalfAway, "2 min"},
		{"119.96 s", "min s", 1, Trunc, "1 min 59.9 s"}, {"-119.96 s", "min s", 1, Floor, "-2 min"},
		{"-119.96 s", "min s", 1, Ceil, "-1 min 59.9 s"}, {"3601 s", "h min s", 0, HalfAway, "1 h 1 s"},
		{"0 s", "h min", 0, HalfAway, "0 min"}, {"-0.2 s", "min s", 0, HalfAway, "0 s"}, {"90 min", "min", 0, HalfAway, "90 min"},
	} {
		var units []unit.Unit
		for _, name := range strings.Fields(c.units) {
			units = append(units, find(t, name))
		}
		before := slices.Clone(units)
		got, err := parse(t, c.text).Break(units, c.places, c.mode)
		if err != nil {
			t.Fatal(err)
		}
		if got.String() != c.want {
			t.Errorf("%s in %s = %s, want %s", c.text, c.units, got, c.want)
		}
		for i := range units {
			if units[i].Symbol() != before[i].Symbol() {
				t.Errorf("Break reordered its argument %s", c.units)
			}
		}
		back := parse(t, got.String())
		if again, err := back.Break(units, c.places, c.mode); err != nil || again.String() != c.want {
			t.Errorf("%s read back as %s, %v", c.want, again, err)
		}
	}
}

func TestBreakErrors(t *testing.T) {
	for units, reason := range map[string]string{
		"": "no units", "ft ft": "listed twice", "mi m": "one mi is not a whole number of m",
	} {
		var list []unit.Unit
		for _, name := range strings.Fields(units) {
			list = append(list, find(t, name))
		}
		if _, err := parse(t, "1 m").Break(list, 0, HalfAway); err == nil || !strings.Contains(err.Error(), reason) {
			t.Errorf("%q: %v, want %q", units, err, reason)
		}
	}
}

func TestTally(t *testing.T) {
	var tally Tally
	if len(tally.Totals()) != 0 {
		t.Error("an empty tally has totals")
	}
	for _, text := range []string{"1 km", "2 lb", "500 m", "16 oz", "1 m"} {
		tally.Add(parse(t, text))
	}
	totals := tally.Totals()
	if got := fmt.Sprint(totals); got != "[1.501 km 3 lb]" {
		t.Errorf("totals = %s", got)
	}
	totals[0] = parse(t, "9 s")
	if got := fmt.Sprint(tally.Totals()); got != "[1.501 km 3 lb]" {
		t.Errorf("changing the result changed the tally: %s", got)
	}
}

func ExampleAmount_Convert() {
	height, err := Parse("5 ft 11 in")
	if err != nil {
		panic(err)
	}
	cm, err := unit.Find("cm")
	if err != nil {
		panic(err)
	}
	metric, err := height.Convert(cm)
	if err != nil {
		panic(err)
	}
	fmt.Println(metric)
	// Output: 180.34 cm
}
