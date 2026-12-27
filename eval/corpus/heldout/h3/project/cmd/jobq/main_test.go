package main

import (
	"bytes"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"example.org/jobq/internal/backoff"
	"example.org/jobq/internal/queue"
	"example.org/jobq/internal/store"
)

type cli struct {
	t   *testing.T
	dir string
	now time.Time
}

func newCLI(t *testing.T) *cli {
	return &cli{t: t, dir: t.TempDir(), now: time.Date(2024, 3, 1, 12, 0, 0, 0, time.UTC)}
}

// try runs one command line and returns its exit status and both outputs.
func (c *cli) try(args ...string) (int, string, string) {
	c.t.Helper()
	var stdout, stderr bytes.Buffer
	a := &app{stdout: &stdout, stderr: &stderr, now: func() time.Time { return c.now }}
	code := a.run(append([]string{"--dir", c.dir}, args...))
	return code, stdout.String(), stderr.String()
}

func (c *cli) ok(args ...string) string {
	c.t.Helper()
	code, stdout, stderr := c.try(args...)
	if code != exitOK {
		c.t.Fatalf("jobq %s: exit %d: %s", strings.Join(args, " "), code, stderr)
	}
	return stdout
}

func (c *cli) contains(text string, wants ...string) {
	c.t.Helper()
	for _, want := range wants {
		if !strings.Contains(text, want) {
			c.t.Errorf("%q is missing from:\n%s", want, text)
		}
	}
}

func TestAddWorkShow(t *testing.T) {
	c := newCLI(t)
	if id := c.ok("add", "--priority", "high", "--", "echo", "hello there"); id != "1\n" {
		t.Fatalf("add printed %q", id)
	}
	c.contains(c.ok("list"), "1   ready   10        0/5       echo \"hello there\"")
	c.contains(c.ok("work", "--drain"), "job 1: done")
	c.contains(c.ok("show", "1"), "status:    done", "attempts:  1 of 5", "\nhello there\n")
	if out := c.ok("list"); strings.Contains(out, "echo") {
		t.Errorf("done job is listed:\n%s", out)
	}
	c.contains(c.ok("list", "--all"), "echo")
}

func TestFailRetryPurge(t *testing.T) {
	c := newCLI(t)
	c.ok("add", "--attempts", "2", "false")
	c.contains(c.ok("work", "--drain"), "job 1: exit status 1, attempt 1 of 2, next at")
	c.contains(c.ok("list"), "delayed")
	c.now = c.now.Add(10 * time.Second)
	c.contains(c.ok("work", "--drain"), "giving up after 2 attempts")
	c.contains(c.ok("list"), "dead", "2/2")
	c.ok("retry", "1")
	c.contains(c.ok("show", "1"), "status:    ready", "attempts:  0 of 2")
	c.ok("work", "--drain")
	c.now = c.now.Add(10 * time.Second)
	c.ok("work", "--drain")
	c.now = c.now.Add(7 * 24 * time.Hour)
	c.contains(c.ok("purge"), "purged 0")
	c.contains(c.ok("purge", "--dead"), "purged 1")
	if code, _, _ := c.try("show", "1"); code != exitNotFound {
		t.Errorf("show after purge: exit %d", code)
	}
}

func TestWorkTakesOverAbandonedJob(t *testing.T) {
	c := newCLI(t)
	c.ok("add", "echo", "again")
	q := queue.New(store.Open(filepath.Join(c.dir, "jobs.json")), backoff.Default)
	if _, err := q.Claim(c.now, 11*time.Minute); err != nil {
		t.Fatal(err)
	}
	if out := c.ok("work", "--drain"); out != "" {
		t.Errorf("worked on a job that is running:\n%s", out)
	}
	c.now = c.now.Add(12 * time.Minute)
	c.contains(c.ok("work", "--drain"), "job 1: done")
}

func TestWorkTimeout(t *testing.T) {
	c := newCLI(t)
	c.ok("add", "--attempts", "1", "sleep", "30")
	c.contains(c.ok("work", "--drain", "--timeout", "200ms"), "timed out after 200ms")
}

func TestExitStatus(t *testing.T) {
	c := newCLI(t)
	c.ok("add", "--delay", "1h", "true")
	cases := []struct {
		want int
		args []string
	}{
		{exitOK, []string{"help"}},
		{exitOK, []string{"help", "add"}},
		{exitOK, []string{"purge", "--help"}},
		{exitError, []string{"retry", "1"}},
		{exitUsage, []string{}},
		{exitUsage, []string{"launch"}},
		{exitUsage, []string{"add"}},
		{exitUsage, []string{"add", "--priority", "101", "true"}},
		{exitUsage, []string{"add", "--delay", "later", "true"}},
		{exitUsage, []string{"add", "--attempts", "0", "true"}},
		{exitUsage, []string{"list", "all"}},
		{exitUsage, []string{"work", "--timeout", "0s"}},
		{exitUsage, []string{"show", "one"}},
		{exitNotFound, []string{"show", "9"}},
		{exitNotFound, []string{"cancel", "9"}},
		{exitNotFound, []string{"add", "--after", "1,9", "true"}},
	}
	for _, tc := range cases {
		if code, _, _ := c.try(tc.args...); code != tc.want {
			t.Errorf("jobq %s: exit %d, want %d", strings.Join(tc.args, " "), code, tc.want)
		}
	}
}

func TestEveryCommandHasHelp(t *testing.T) {
	c := newCLI(t)
	overview := c.ok("help")
	for name := range commands {
		c.contains(overview, "\n  "+name+" ")
		c.contains(c.ok("help", name), "Usage: jobq "+name)
	}
}
