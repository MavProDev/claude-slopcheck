package check

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"example.com/logtidy/internal/cli"
)

var now = time.Date(2026, 3, 1, 0, 0, 0, 0, time.UTC)

func write(t *testing.T, path, text string) {
	t.Helper()
	os.MkdirAll(filepath.Dir(path), 0o755)
	if err := os.WriteFile(path, []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
}

func tidy(t *testing.T, want int, dir, command string, args ...string) {
	t.Helper()
	var out strings.Builder
	line := append([]string{command, "-config", filepath.Join(dir, "main.conf")}, args...)
	if code := cli.Run(line, &out, &out, now); code != want {
		t.Fatalf("%v: exit %d, want %d: %s", line, code, want, out.String())
	}
}

func exists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

func TestIt(t *testing.T) {
	dir := t.TempDir()
	log := filepath.Join(dir, "app.log")
	write(t, filepath.Join(dir, "main.conf"), "[app]\npath = app.log\nmax_size = 1\nkeep = 1\n")
	write(t, log, "first")
	tidy(t, 0, dir, "run")
	first := log + ".20260301-000000"
	tidy(t, 0, dir, "hold", first)
	for i := 0; i < 3; i++ {
		now = now.Add(time.Hour)
		write(t, log, "more")
		tidy(t, 0, dir, "run")
	}
	if !exists(first) && !exists(first+".gz") {
		t.Fatal("the held archive was removed")
	}
	tidy(t, 0, dir, "release", first+".gz")
}
