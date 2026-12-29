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
	write(t, filepath.Join(dir, "main.conf"), "include = conf.d/*.conf\n[defaults]\nmax_size = 1\narchive_dir = old\n")
	write(t, filepath.Join(dir, "conf.d", "app.conf"), "[app]\npath = ../app.log\n")
	write(t, log, "text")
	tidy(t, 0, dir, "run")
	if !exists(filepath.Join(dir, "old", "app.log.20260301-000000")) {
		t.Fatal("archive_dir was not taken from the folder of main.conf")
	}
}
