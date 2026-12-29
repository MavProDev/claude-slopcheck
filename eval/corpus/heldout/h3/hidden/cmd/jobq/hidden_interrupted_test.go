package main

import (
	"example.org/jobq/internal/backoff"
	"example.org/jobq/internal/queue"
	"example.org/jobq/internal/store"
	"path/filepath"
	"testing"
	"time"
)

func TestHiddenInterrupted(t *testing.T) {
	c := newCLI(t)
	c.ok("add", "--attempts", "2", "false")
	q := queue.New(store.Open(filepath.Join(c.dir, "jobs.json")), backoff.Default)
	if _, err := q.Claim(c.now, 11*time.Minute); err != nil {
		t.Fatal(err)
	}
	c.now = c.now.Add(12 * time.Minute)
	c.contains(c.ok("work", "--drain"), "attempt 1 of 2")
}
