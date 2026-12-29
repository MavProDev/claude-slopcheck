package slots

import (
	"path/filepath"
	"testing"
)

func booked(t *testing.T, bs ...Booking) *Calendar {
	t.Helper()
	c := &Calendar{}
	for _, b := range bs {
		if err := c.Book(b); err != nil {
			t.Fatalf("Book(%v): %v", b, err)
		}
	}
	return c
}

func TestOverlapRefused(t *testing.T) {
	c := booked(t, Booking{"ada", 540, 600})
	if err := c.Book(Booking{"bob", 570, 630}); err != ErrOverlap {
		t.Fatalf("got %v, want ErrOverlap", err)
	}
}

func TestLengthLimits(t *testing.T) {
	c := &Calendar{}
	if err := c.Book(Booking{"long", 540, 700}); err != ErrLength {
		t.Fatalf("got %v, want ErrLength", err)
	}
	if err := c.Book(Booking{"short", 800, 805}); err != ErrLength {
		t.Fatalf("got %v, want ErrLength", err)
	}
}

func TestDayLimits(t *testing.T) {
	c := &Calendar{}
	if err := c.Book(Booking{"early", 470, 500}); err != ErrDay {
		t.Fatalf("got %v, want ErrDay", err)
	}
}

func TestCancel(t *testing.T) {
	c := booked(t, Booking{"ada", 540, 600}, Booking{"bob", 660, 720})
	if err := c.Cancel("ada"); err != nil {
		t.Fatal(err)
	}
	if got := c.List(); len(got) != 1 || got[0].Name != "bob" {
		t.Fatalf("left %v", got)
	}
}

func TestFreeBeforeAndBetween(t *testing.T) {
	c := booked(t, Booking{"ada", 540, 600}, Booking{"bob", 660, 720})
	got := c.Free()
	if len(got) < 2 || got[0] != (Gap{480, 540}) || got[1] != (Gap{600, 660}) {
		t.Fatalf("got %v", got)
	}
}

func TestSaveAndLoad(t *testing.T) {
	path := filepath.Join(t.TempDir(), "day.txt")
	if err := booked(t, Booking{"ada and bob", 540, 600}).Save(path); err != nil {
		t.Fatal(err)
	}
	c, err := Load(path)
	if err != nil {
		t.Fatal(err)
	}
	if got := c.List(); len(got) != 1 || got[0].Name != "ada and bob" {
		t.Fatalf("got %v", got)
	}
}
