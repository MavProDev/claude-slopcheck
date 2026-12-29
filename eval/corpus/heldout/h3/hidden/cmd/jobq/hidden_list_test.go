package main

import (
	"strings"
	"testing"
)

func TestHiddenList(t *testing.T) {
	c := newCLI(t)
	for _, p := range []string{"low", "normal", "high", "normal"} {
		c.ok("add", "--priority", p, "true")
	}
	var ids []string
	for _, line := range strings.Split(strings.TrimSpace(c.ok("list")), "\n")[1:] {
		ids = append(ids, strings.Fields(line)[0])
	}
	if got := strings.Join(ids, " "); got != "3 2 4 1" {
		t.Errorf("order = %s, want 3 2 4 1", got)
	}
}
