package slots

import "testing"

func TestHidden(t *testing.T) {
	c := &Calendar{}
	if err := c.Cancel("nobody"); err != ErrNotFound {
		t.Fatal(err)
	}
}
