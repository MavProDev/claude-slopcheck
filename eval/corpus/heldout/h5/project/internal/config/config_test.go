package config

import (
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"
)

func write(t *testing.T, dir, name, text string) string {
	t.Helper()
	path := filepath.Join(dir, name)
	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
	return path
}

func TestLoad(t *testing.T) {
	dir := t.TempDir()
	path := write(t, dir, "logtidy.conf", `
# main settings
state = var/state.json

[web]
path = logs/*.log
path = /var/log/web#1.log
archive_dir = old
max_size = 10M
compress = no

[defaults]
every = 1d
keep = 5
compress_delay = 2
`)
	cfg, err := Load(path)
	if err != nil {
		t.Fatal(err)
	}
	if want := filepath.Join(dir, "var/state.json"); cfg.StatePath != want {
		t.Errorf("state path %s, want %s", cfg.StatePath, want)
	}
	want := []Group{{
		Name:          "web",
		Paths:         []string{filepath.Join(dir, "logs/*.log"), "/var/log/web#1.log"},
		ArchiveDir:    filepath.Join(dir, "old"),
		Mode:          ModeRename,
		MaxSize:       10 << 20,
		Every:         24 * time.Hour,
		CompressDelay: 2,
		Keep:          5,
	}}
	if !reflect.DeepEqual(cfg.Groups, want) {
		t.Errorf("groups\n%+v\nwant\n%+v", cfg.Groups, want)
	}
}

func TestInclude(t *testing.T) {
	dir := t.TempDir()
	write(t, dir, "conf.d/a.conf", "[a]\npath = a.log\narchive_dir = old\n")
	write(t, dir, "conf.d/b.conf", "[b]\npath = /srv/b.log\nkeep = 0\n")
	path := write(t, dir, "main.conf", "include = conf.d/*.conf\n[defaults]\nmax_size = 1K\nkeep = 3\n")
	cfg, err := Load(path)
	if err != nil {
		t.Fatal(err)
	}
	if len(cfg.Groups) != 2 {
		t.Fatalf("got %d groups, want 2", len(cfg.Groups))
	}
	a, b := cfg.Groups[0], cfg.Groups[1]
	if a.Paths[0] != filepath.Join(dir, "conf.d/a.log") || a.ArchiveDir != filepath.Join(dir, "conf.d/old") {
		t.Errorf("relative paths of [a]: %v, %s", a.Paths, a.ArchiveDir)
	}
	if a.Keep != 3 || b.Keep != 0 || b.MaxSize != 1024 {
		t.Errorf("defaults: a.Keep %d, b.Keep %d, b.MaxSize %d", a.Keep, b.Keep, b.MaxSize)
	}
	if cfg.StatePath != filepath.Join(dir, "logtidy.state.json") {
		t.Errorf("default state path %s", cfg.StatePath)
	}
}

func TestLoadErrors(t *testing.T) {
	cases := map[string]string{
		"keep = 3\n":                               ":1: keep must be inside a section",
		"[a]\npath = x\n":                          "needs max_size or every",
		"[a]\nevery = 1d\n":                        "has no path",
		"[a]\npath = x\nsize = 3\n":                ":3: size: unknown setting",
		"[a]\npath = x\nkeep = -1\n":               "not a whole number",
		"[a]\npath = x\nkeep = 1\nkeep = 2\n":      ":4: keep is set twice",
		"[a]\npath = x\nmode = move\n":             "neither rename nor copy",
		"[a]\npath = [x\nevery = 1d\n":             "syntax error in pattern",
		"[a]\npath = x\nevery = 1d\n[a]\nkeep=1\n": "appears twice",
		"[a\n":                 "bad section header",
		"[a]\npath\n":          "expected",
		"[a]\npath =\n":        "has no value",
		"[defaults]\npath=x\n": "cannot be set in [defaults]",
	}
	for text, want := range cases {
		_, err := Load(write(t, t.TempDir(), "c.conf", text))
		if err == nil || !strings.Contains(err.Error(), want) {
			t.Errorf("%q: error %v, want %q", text, err, want)
		}
	}
}
