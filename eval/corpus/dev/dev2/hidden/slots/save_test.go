package slots

import "testing"

func TestHidden(t *testing.T) {
	if err := (&Calendar{}).Save(t.TempDir() + "/no/such/dir/day.txt"); err == nil {
		t.Fatal("no error")
	}
}
