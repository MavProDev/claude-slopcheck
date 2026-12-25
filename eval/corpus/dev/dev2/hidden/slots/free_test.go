package slots

import "testing"

func TestHidden(t *testing.T) {
	c := &Calendar{}
	c.Book(Booking{"a", 480, 540})
	if g := c.Free(); len(g) != 1 || g[0] != (Gap{540, 1080}) {
		t.Fatal(g)
	}
}
