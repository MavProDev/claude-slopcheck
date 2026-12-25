package slots

import "testing"

func TestHidden(t *testing.T) {
	c := &Calendar{}
	c.Book(Booking{"a", 540, 600})
	c.List()[0].Name = "x"
	if c.List()[0].Name != "a" {
		t.Fatal("calendar changed")
	}
}
