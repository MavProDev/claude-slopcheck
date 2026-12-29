package cli

import (
	"bytes"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

type sandbox struct {
	*testing.T
	dir string
	now time.Time
}

func newSandbox(t *testing.T, settings string) *sandbox {
	s := &sandbox{T: t, dir: t.TempDir(), now: time.Date(2026, 3, 1, 0, 0, 0, 0, time.UTC)}
	s.write("logtidy.conf", settings)
	return s
}

func (s *sandbox) write(name, text string) string {
	s.Helper()
	path := filepath.Join(s.dir, name)
	if err := os.WriteFile(path, []byte(text), 0o644); err != nil {
		s.Fatal(err)
	}
	return path
}

func (s *sandbox) logtidy(wantCode int, command string, args ...string) string {
	s.Helper()
	var out strings.Builder
	line := append([]string{command, "-config", filepath.Join(s.dir, "logtidy.conf")}, args...)
	if code := Run(line, &out, &out, s.now); code != wantCode {
		s.Fatalf("%v: exit %d, want %d\n%s", line, code, wantCode, out.String())
	}
	return out.String()
}

func TestRunStatusHoldRelease(t *testing.T) {
	s := newSandbox(t, "[app]\npath = *.log\nevery = 1h\nkeep = 1\ncompress_delay = 0\n")
	s.write("app.log", "one")
	s.logtidy(0, "run")
	if out := s.logtidy(0, "status"); !strings.Contains(out, "since 2026-03-01T00:00:00Z  archives: 0") {
		t.Errorf("status:\n%s", out)
	}
	s.now = s.now.Add(time.Hour)
	s.logtidy(0, "run")
	first := filepath.Join(s.dir, "app.log.20260301-010000.gz")
	s.logtidy(0, "hold", first)
	for i := 0; i < 2; i++ {
		s.now = s.now.Add(time.Hour)
		s.write("app.log", "more")
		s.logtidy(0, "run")
	}
	out := s.logtidy(0, "status")
	if !strings.Contains(out, "archives: 2") || !strings.Contains(out, first+"  28B  held") {
		t.Errorf("status:\n%s", out)
	}
	s.logtidy(0, "release", first)
	s.logtidy(1, "release", first)
	s.logtidy(0, "run")
	if _, err := os.Stat(first); !os.IsNotExist(err) {
		t.Errorf("released archive: %v", err)
	}
}

func TestOneFailureDoesNotStopTheRest(t *testing.T) {
	s := newSandbox(t, "[bad]\npath = bad.log\nmax_size = 1\narchive_dir = file/old\n[good]\npath = good.log\nmax_size = 1\n")
	s.write("file", "")
	s.write("bad.log", "x")
	s.write("good.log", "x")
	out := s.logtidy(1, "run")
	if !strings.Contains(out, "[bad]") || strings.Contains(out, "[good]") {
		t.Errorf("output:\n%s", out)
	}
	if _, err := os.Stat(filepath.Join(s.dir, "good.log.20260301-000000")); err != nil {
		t.Error(err)
	}
}

func TestHoldNeedsAnArchive(t *testing.T) {
	s := newSandbox(t, "[app]\npath = *.log\nmax_size = 1\n")
	path := s.write("app.log", "one")
	s.logtidy(1, "hold", path)
	s.logtidy(1, "hold", path+".20260101-000000")
	s.logtidy(2, "hold")
}

func TestUsage(t *testing.T) {
	s := newSandbox(t, "[app]\npath = *.log\nmax_size = 1\n")
	s.logtidy(0, "run", "-force")
	s.logtidy(2, "run", "app.log")
	s.logtidy(2, "run", "-nope")
	s.logtidy(2, "status", "-force")
	s.logtidy(2, "rotate")
	s.write("logtidy.conf", "[app]\n")
	s.logtidy(2, "status")
}

func TestHelp(t *testing.T) {
	for _, line := range [][]string{{"help"}, {"-h"}, {"run", "-h"}} {
		var out bytes.Buffer
		if code := Run(line, &out, &out, time.Time{}); code != 0 || out.String() != helpText {
			t.Errorf("%v: exit %d\n%s", line, code, out.String())
		}
	}
}
