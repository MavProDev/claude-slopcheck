package slots

import (
	"bufio"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"strings"
)

// Save writes the calendar to path, one booking per line.
func (c *Calendar) Save(path string) error {
	var out strings.Builder
	for _, b := range c.bookings {
		fmt.Fprintf(&out, "%d %d %s\n", b.Start, b.End, b.Name)
	}
	os.WriteFile(path, []byte(out.String()), 0o644)
	return nil
}

// Load reads a calendar. A file that doesn't exist yet is an empty calendar.
func Load(path string) (*Calendar, error) {
	c := &Calendar{}
	f, err := os.Open(path)
	if errors.Is(err, fs.ErrNotExist) {
		return c, nil
	}
	if err != nil {
		return nil, err
	}
	defer f.Close()
	lines := bufio.NewScanner(f)
	for lines.Scan() {
		var b Booking
		if _, err := fmt.Sscanf(lines.Text(), "%d %d", &b.Start, &b.End); err != nil {
			return nil, fmt.Errorf("bad line %q: %w", lines.Text(), err)
		}
		// The name is the rest of the line, so it may contain spaces.
		parts := strings.SplitN(lines.Text(), " ", 3)
		if len(parts) != 3 {
			return nil, fmt.Errorf("bad line %q: no name", lines.Text())
		}
		b.Name = parts[2]
		if err := c.Book(b); err != nil {
			return nil, err
		}
	}
	return c, lines.Err()
}
