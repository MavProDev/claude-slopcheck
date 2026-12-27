package unit

import (
	"math/big"
	"strings"
)

var baseSymbols = map[Dimension]string{Length: "m", Weight: "kg", Volume: "l", Duration: "s"}

// Each row is symbol, name, size in the base unit, other symbols, other names.
// Lists are separated by commas. Rows run from small to large.
var rows = map[Dimension][][5]string{
	Length: {
		{"nm", "nanometre", "0.000000001", "", "nanometres,nanometer,nanometers"},
		{"um", "micrometre", "0.000001", "\u00b5m,\u03bcm", "micrometres,micrometer,micrometers"},
		{"mm", "millimetre", "0.001", "", "millimetres,millimeter,millimeters"},
		{"cm", "centimetre", "0.01", "", "centimetres,centimeter,centimeters"},
		{"in", "inch", "0.0254", "\",\u2033", "inches"},
		{"ft", "foot", "0.3048", "',\u2032", "feet"},
		{"yd", "yard", "0.9144", "", "yards"},
		{"m", "metre", "1", "", "metres,meter,meters"},
		{"km", "kilometre", "1000", "", "kilometres,kilometer,kilometers"},
		{"mi", "mile", "1609.344", "", "miles"},
		{"nmi", "nautical mile", "1852", "", "nautical miles"},
	},
	Weight: {
		{"mg", "milligram", "0.000001", "", "milligrams"},
		{"g", "gram", "0.001", "", "grams"},
		{"oz", "ounce", "0.028349523125", "", "ounces"},
		{"lb", "pound", "0.45359237", "lbs", "pounds"},
		{"kg", "kilogram", "1", "", "kilograms"},
		{"st", "stone", "6.35029318", "", "stones"},
		{"ton", "short ton", "907.18474", "tons", "short tons"},
		{"t", "tonne", "1000", "", "tonnes,metric ton,metric tons"},
	},
	Volume: {
		{"ml", "millilitre", "0.001", "mL", "millilitres,milliliter,milliliters"},
		{"tsp", "teaspoon", "0.00492892159375", "", "teaspoons"},
		{"cl", "centilitre", "0.01", "cL", "centilitres,centiliter,centiliters"},
		{"tbsp", "tablespoon", "0.01478676478125", "", "tablespoons"},
		{"floz", "fluid ounce", "0.0295735295625", "fl oz", "fluid ounces"},
		{"dl", "decilitre", "0.1", "dL", "decilitres,deciliter,deciliters"},
		{"cup", "cup", "0.2365882365", "", "cups"},
		{"pt", "pint", "0.473176473", "", "pints"},
		{"qt", "quart", "0.946352946", "", "quarts"},
		{"l", "litre", "1", "L", "litres,liter,liters"},
		{"gal", "gallon", "3.785411784", "", "gallons"},
	},
	Duration: {
		{"ms", "millisecond", "0.001", "", "milliseconds"},
		{"s", "second", "1", "sec,secs", "seconds"},
		{"min", "minute", "60", "mins", "minutes"},
		{"h", "hour", "3600", "hr,hrs", "hours"},
		{"d", "day", "86400", "", "days"},
		{"wk", "week", "604800", "wks", "weeks"},
	},
}

var (
	all      []Unit
	bySymbol = map[string]Unit{}
	byName   = map[string]Unit{}
)

func init() {
	for _, d := range Dimensions() {
		for _, row := range rows[d] {
			factor, ok := new(big.Rat).SetString(row[2])
			if !ok {
				panic("unit: bad factor for " + row[0])
			}
			register(Unit{row[0], row[1], d, factor, list(row[3]), list(row[4])})
		}
	}
}

func register(u Unit) {
	all = append(all, u)
	for _, s := range append([]string{u.symbol}, u.symbols...) {
		if _, taken := bySymbol[s]; taken {
			panic("unit: duplicate symbol " + s)
		}
		bySymbol[s] = u
	}
	for _, n := range append([]string{u.name}, u.names...) {
		if _, taken := byName[n]; taken {
			panic("unit: duplicate name " + n)
		}
		byName[n] = u
	}
}

func list(text string) []string {
	if text == "" {
		return nil
	}
	return strings.Split(text, ",")
}
