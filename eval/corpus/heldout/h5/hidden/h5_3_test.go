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
	write(t, filepath.Join(dir, "main.conf"), "[app]\npath = app.log\nmax_size = 1\nmode = copy\n")
	write(t, log, "text")
	old := time.Date(2026, 2, 1, 0, 0, 0, 0, time.UTC)
	os.Chtimes(log, old, old)
	tidy(t, 0, dir, "run")
	info, err := os.Stat(log + ".20260301-000000")
	if err != nil {
		t.Fatal(err)
	}
	if !info.ModTime().Equal(old) {
		t.Fatalf("modification time %v, want %v", info.ModTime(), old)
	}
}
