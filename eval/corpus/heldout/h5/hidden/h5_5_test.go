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
	write(t, filepath.Join(dir, "main.conf"), "[app]\npath = app.log\nmax_size = 1G\ncompress = no\nkeep = 2\nkeep_total = 250\n")
	write(t, log, "")
	for _, day := range []string{"01", "02", "03", "04"} {
		write(t, log+".202602"+day+"-000000", strings.Repeat("x", 100))
	}
	tidy(t, 0, dir, "run")
	if !exists(log+".20260204-000000") || !exists(log+".20260203-000000") {
		t.Fatal("two archives of 100 bytes fit both limits, but one was removed")
	}
	if exists(log + ".20260202-000000") {
		t.Fatal("keep = 2 left a third archive")
	}
}
