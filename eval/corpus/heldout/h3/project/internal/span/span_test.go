package span

import (
	"testing"
	"time"
)

func TestParse(t *testing.T) {
	good := map[string]time.Duration{
		"0s":    0,
		"90s":   90 * time.Second,
		"1h30m": 90 * time.Minute,
		"7d":    7 * day,
		"1d12h": 36 * time.Hour,
	}
	for text, want := range good {
		if got, err := Parse(text); err != nil || got != want {
			t.Errorf("Parse(%q) = %s, %v, want %s", text, got, err, want)
		}
	}
	for _, text := range []string{"", "5", "d", "-1h", "-1d", "1d-2h", "1.5d", "1h2d", "99999d", "soon"} {
		if got, err := Parse(text); err == nil {
			t.Errorf("Parse(%q) = %s, want an error", text, got)
		}
	}
}
