// Package span reads lengths of time as users write them.
package span

import (
	"fmt"
	"strconv"
	"strings"
	"time"
)

const (
	day     = 24 * time.Hour
	maxDays = 36500
)

// Parse accepts what time.ParseDuration does, optionally preceded by a whole
// number of days: "90s", "1h30m", "7d", "1d12h". Negative spans are refused.
func Parse(text string) (time.Duration, error) {
	invalid := fmt.Errorf("%q is not a length of time such as 90s, 1h30m or 7d", text)
	var total time.Duration
	rest := text
	if days, after, found := strings.Cut(text, "d"); found {
		n, err := strconv.ParseUint(days, 10, 32)
		if err != nil || n > maxDays {
			return 0, invalid
		}
		total = time.Duration(n) * day
		if after == "" {
			return total, nil
		}
		rest = after
	}
	part, err := time.ParseDuration(rest)
	if err != nil || part < 0 || total+part < total {
		return 0, invalid
	}
	return total + part, nil
}
