// Package backoff decides how long a failed job waits before its next attempt.
package backoff

import "time"

// Policy doubles the delay after each failed attempt, from Base up to Max.
type Policy struct {
	Base time.Duration
	Max  time.Duration
}

// Default is the policy of the command line program.
var Default = Policy{Base: 10 * time.Second, Max: time.Hour}

// Delay returns the wait after the given number of attempts, counted from 1.
func (p Policy) Delay(attempts int) time.Duration {
	delay := p.Base
	for i := 1; i < attempts && delay < p.Max; i++ {
		delay *= 2
	}
	if delay > p.Max {
		return p.Max
	}
	return delay
}
