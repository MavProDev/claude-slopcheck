package main

import (
	"testing"
	"time"
)

func TestHiddenPurge(t *testing.T) {
	c := newCLI(t)
	c.ok("add", "true")
	c.ok("add", "true")
	c.ok("work", "--drain")
	c.ok("add", "--after", "1", "--delay", "10d", "echo", "report")
	c.now = c.now.Add(8 * 24 * time.Hour)
	c.contains(c.ok("purge"), "purged 1")
	c.now = c.now.Add(3 * 24 * time.Hour)
	c.contains(c.ok("work", "--drain"), "job 3: done")
}
