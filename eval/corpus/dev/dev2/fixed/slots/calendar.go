// Package slots keeps one room's bookings for one day.
package slots

import (
	"errors"
	"sort"
	"strings"
)

const (
	DayStart  = 480
	DayEnd    = 1080
	MinLength = 15
	MaxLength = 120
)

var (
	ErrOverlap  = errors.New("overlaps another booking")
	ErrLength   = errors.New("length must be 15 to 120 minutes")
	ErrDay      = errors.New("outside the day")
	ErrNotFound = errors.New("no such booking")
	ErrName     = errors.New("name is empty or has a line break")
)

// Booking is a named span of minutes, end not included.
type Booking struct {
	Name       string
	Start, End int
}

// Gap is a free span of minutes.
type Gap struct{ Start, End int }

// Calendar holds bookings sorted by start time.
type Calendar struct {
	bookings []Booking
}

// Book adds a booking if it breaks no rule.
func (c *Calendar) Book(b Booking) error {
	if strings.TrimSpace(b.Name) == "" || strings.ContainsAny(b.Name, "\r\n") {
		return ErrName
	}
	if b.Start < DayStart || b.End > DayEnd {
		return ErrDay
	}
	if n := b.End - b.Start; n < MinLength || n > MaxLength {
		return ErrLength
	}
	for _, other := range c.bookings {
		if b.Start < other.End && other.Start < b.End {
			return ErrOverlap
		}
	}
	c.bookings = append(c.bookings, b)
	sort.Slice(c.bookings, func(i, j int) bool { return c.bookings[i].Start < c.bookings[j].Start })
	return nil
}

// Cancel removes a booking by name.
func (c *Calendar) Cancel(name string) error {
	kept := c.bookings[:0]
	for _, b := range c.bookings {
		if b.Name != name {
			kept = append(kept, b)
		}
	}
	if len(kept) == len(c.bookings) {
		return ErrNotFound
	}
	c.bookings = kept
	return nil
}

// List returns the bookings in order of start time.
func (c *Calendar) List() []Booking {
	return append([]Booking(nil), c.bookings...)
}

// Free returns the gaps between bookings.
func (c *Calendar) Free() []Gap {
	var gaps []Gap
	at := DayStart
	for _, b := range c.bookings {
		if b.Start > at {
			gaps = append(gaps, Gap{at, b.Start})
		}
		at = b.End
	}
	if at < DayEnd {
		gaps = append(gaps, Gap{at, DayEnd})
	}
	return gaps
}
