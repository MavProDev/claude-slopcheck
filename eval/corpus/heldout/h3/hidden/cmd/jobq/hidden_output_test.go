package main

import (
	"strings"
	"testing"
)

func TestHiddenOutput(t *testing.T) {
	c := newCLI(t)
	c.ok("add", "sh", "-c", "echo FIRST; yes | head -c 9000; echo LAST")
	c.ok("work", "--drain")
	out := c.ok("show", "1")
	if _, tail, _ := strings.Cut(out, "\n\n"); !strings.HasSuffix(tail, "LAST\n") || strings.Contains(tail, "FIRST") || len(tail) != 4096 {
		t.Errorf("%d bytes shown, ending in %q", len(tail), tail[max(0, len(tail)-10):])
	}
}
