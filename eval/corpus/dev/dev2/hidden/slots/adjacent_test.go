package slots

import "testing"

func TestHidden(t *testing.T) {
	c := &Calendar{}
	c.Book(Booking{"a", 540, 600})
	if err := c.Book(Booking{"b", 600, 660}); err != nil {
		t.Fatal(err)
	}
}
