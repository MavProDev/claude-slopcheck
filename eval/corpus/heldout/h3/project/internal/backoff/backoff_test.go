package backoff

import (
	"testing"
	"time"
)

func TestDelayDoubles(t *testing.T) {
	p := Default
	want := []time.Duration{10 * time.Second, 20 * time.Second, 40 * time.Second, 80 * time.Second}
	for i, w := range want {
		if got := p.Delay(i + 1); got != w {
			t.Errorf("Delay(%d) = %s, want %s", i+1, got, w)
		}
	}
}

func TestDelayStaysWithinMax(t *testing.T) {
	p := Policy{Base: 10 * time.Second, Max: time.Hour}
	for attempts := 1; attempts <= 8; attempts++ {
		if got := p.Delay(attempts); got > p.Max {
			t.Errorf("Delay(%d) = %s, more than %s", attempts, got, p.Max)
		}
	}
}
