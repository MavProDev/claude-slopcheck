// Package units reads and prints the sizes and ages used in settings.
package units

import (
	"fmt"
	"regexp"
	"strconv"
	"strings"
	"time"
)

var sizeUnits = map[string]int64{
	"": 1, "K": 1 << 10, "M": 1 << 20, "G": 1 << 30, "T": 1 << 40,
}

var ageUnits = map[string]time.Duration{
	"s": time.Second, "m": time.Minute, "h": time.Hour, "d": 24 * time.Hour, "w": 7 * 24 * time.Hour,
}

var (
	sizePattern = regexp.MustCompile(`^(\d{1,15}(?:\.\d+)?)([KMGT]?)B?$`)
	agePattern  = regexp.MustCompile(`^(\d{1,4})([smhdw])$`)
)

// ParseSize reads a size such as "4096", "512K" or "1.5G".
func ParseSize(text string) (int64, error) {
	m := sizePattern.FindStringSubmatch(strings.ToUpper(text))
	if m == nil {
		return 0, fmt.Errorf("%q is not a size", text)
	}
	value, err := strconv.ParseFloat(m[1], 64)
	if err != nil {
		return 0, err
	}
	value *= float64(sizeUnits[m[2]])
	if value > 1<<60 {
		return 0, fmt.Errorf("size %q is too large", text)
	}
	return int64(value), nil
}

// FormatSize prints a size with one decimal and the largest fitting unit.
func FormatSize(n int64) string {
	if n < 1024 {
		return fmt.Sprintf("%dB", n)
	}
	value := float64(n) / 1024
	units := "KMGT"
	for len(units) > 1 && value >= 1023.95 {
		value /= 1024
		units = units[1:]
	}
	return fmt.Sprintf("%.1f%c", value, units[0])
}

// ParseAge reads an age such as "90m" or "7d". A bare "0" is allowed.
func ParseAge(text string) (time.Duration, error) {
	if text == "0" {
		return 0, nil
	}
	m := agePattern.FindStringSubmatch(text)
	if m == nil {
		return 0, fmt.Errorf("%q is not an age", text)
	}
	n, err := strconv.Atoi(m[1])
	return time.Duration(n) * ageUnits[m[2]], err
}
