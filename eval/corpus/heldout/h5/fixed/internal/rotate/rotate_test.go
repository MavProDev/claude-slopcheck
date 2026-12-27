package rotate

import (
	"compress/gzip"
	"io"
	"os"
	"path/filepath"
	"reflect"
	"testing"
	"time"

	"example.com/logtidy/internal/config"
	"example.com/logtidy/internal/state"
)

type fixture struct {
	*testing.T
	log    string
	group  config.Group
	runner Runner
	step   time.Duration
}

func newFixture(t *testing.T) *fixture {
	dir := t.TempDir()
	st, err := state.Load(filepath.Join(dir, "state.json"))
	if err != nil {
		t.Fatal(err)
	}
	f := &fixture{T: t, log: filepath.Join(dir, "app.log"), step: time.Minute}
	f.group = config.Group{Name: "app", Paths: []string{f.log}, Mode: config.ModeRename, MaxSize: 10}
	f.runner = Runner{State: st, Now: time.Date(2026, 3, 1, 0, 0, 0, 0, time.UTC), Out: io.Discard}
	return f
}

func (f *fixture) write(text string) {
	f.Helper()
	if err := os.WriteFile(f.log, []byte(text), 0o640); err != nil {
		f.Fatal(err)
	}
}

// run handles the log once.
func (f *fixture) run() {
	f.Helper()
	f.runner.Now = f.runner.Now.Add(f.step)
	targets, err := Targets([]config.Group{f.group})
	if err != nil || len(targets) != 1 {
		f.Fatalf("targets %v, %v", targets, err)
	}
	if err := f.runner.Process(targets[0]); err != nil {
		f.Fatal(err)
	}
}

// contents returns the text of all archives, newest first.
func (f *fixture) contents() []string {
	f.Helper()
	list, err := Target{Group: f.group, Path: f.log}.Archives()
	if err != nil {
		f.Fatal(err)
	}
	var all []string
	for _, a := range list {
		file, err := os.Open(a.Path)
		if err != nil {
			f.Fatal(err)
		}
		var r io.Reader = file
		if a.Gzip {
			if r, err = gzip.NewReader(file); err != nil {
				f.Fatal(err)
			}
		}
		text, err := io.ReadAll(r)
		file.Close()
		if err != nil {
			f.Fatal(err)
		}
		all = append(all, string(text))
	}
	return all
}

func (f *fixture) expect(want ...string) {
	f.Helper()
	if got := f.contents(); !reflect.DeepEqual(got, want) {
		f.Errorf("archives %q, want %q", got, want)
	}
}

func TestRotateBySize(t *testing.T) {
	f := newFixture(t)
	f.write("short")
	f.run()
	f.expect()
	f.write("ten bytes!")
	f.run()
	f.expect("ten bytes!")
	info, err := os.Stat(f.log)
	if err != nil || info.Size() != 0 || info.Mode().Perm() != 0o640 {
		t.Errorf("new log: %v, %v", info, err)
	}
}

func TestRotateByAge(t *testing.T) {
	f := newFixture(t)
	f.group.MaxSize, f.group.Every = 0, time.Hour
	f.write("a")
	f.run()
	f.expect()
	f.runner.Now = f.runner.Now.Add(time.Hour)
	f.run()
	f.expect("a")
	f.write("b")
	f.run()
	f.expect("a")
}

func TestBackToBackRotationsKeepBoth(t *testing.T) {
	for _, mode := range []string{config.ModeRename, config.ModeCopy} {
		f := newFixture(t)
		f.group.Mode = mode
		f.step = 0
		f.runner.Force = true
		f.write("first")
		f.run()
		f.write("second")
		f.run()
		f.expect("second", "first")
	}
}

func TestForceSkipsEmptyLogs(t *testing.T) {
	f := newFixture(t)
	f.runner.Force = true
	f.write("")
	f.run()
	f.expect()
}

func TestCopyMode(t *testing.T) {
	f := newFixture(t)
	f.group.Mode = config.ModeCopy
	f.group.ArchiveDir = filepath.Join(filepath.Dir(f.log), "old")
	f.write("some longer text\n")
	open, err := os.OpenFile(f.log, os.O_APPEND|os.O_WRONLY, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer open.Close()
	f.run()
	f.expect("some longer text\n")
	open.WriteString("next\n")
	if text, _ := os.ReadFile(f.log); string(text) != "next\n" {
		t.Errorf("log holds %q", text)
	}
	list, _ := Target{Group: f.group, Path: f.log}.Archives()
	if info, err := os.Stat(list[0].Path); err != nil || info.Mode().Perm() != 0o640 {
		t.Errorf("archive: %v, %v", info, err)
	}
}

func TestCompressDelay(t *testing.T) {
	f := newFixture(t)
	f.group.Compress, f.group.CompressDelay = true, 1
	written := time.Date(2026, 2, 1, 8, 0, 0, 0, time.UTC)
	for _, text := range []string{"archive one", "archive two", "archive three"} {
		f.write(text)
		os.Chtimes(f.log, written, written)
		f.run()
	}
	f.expect("archive three", "archive two", "archive one")
	list, _ := Target{Group: f.group, Path: f.log}.Archives()
	for i, a := range list {
		if a.Gzip != (i > 0) {
			t.Errorf("%s: compressed %v", a.Path, a.Gzip)
		}
		info, err := os.Stat(a.Path)
		if err != nil {
			t.Fatal(err)
		}
		if !info.ModTime().Equal(written) || info.Mode().Perm() != 0o640 {
			t.Errorf("%s: %v %v", a.Path, info.ModTime(), info.Mode())
		}
	}
}

func TestHeldArchiveOutlivesLimit(t *testing.T) {
	f := newFixture(t)
	f.group.Keep = 1
	f.write("archive one")
	f.run()
	list, _ := Target{Group: f.group, Path: f.log}.Archives()
	f.runner.State.Hold(list[0].Path)
	for _, text := range []string{"archive two", "archive three"} {
		f.write(text)
		f.run()
	}
	f.expect("archive three", "archive one")
}

func TestTargets(t *testing.T) {
	dir := t.TempDir()
	for _, name := range []string{"a/app.log", "b/app.log", "a/app.log.20260101-000000.gz"} {
		path := filepath.Join(dir, name)
		os.MkdirAll(filepath.Dir(path), 0o755)
		os.WriteFile(path, []byte("x"), 0o644)
	}
	os.Symlink("app.log", filepath.Join(dir, "a/app.log-current"))
	pattern := filepath.Join(dir, "*/app.log*")
	for _, c := range []struct {
		archiveDir string
		conflict   bool
	}{{"", false}, {filepath.Join(dir, "old"), true}} {
		targets, err := Targets([]config.Group{{Name: "g", Paths: []string{pattern, pattern}, ArchiveDir: c.archiveDir}})
		if err != nil || len(targets) != 2 {
			t.Fatalf("targets %v, %v", targets, err)
		}
		if targets[0].Err != nil || (targets[1].Err != nil) != c.conflict {
			t.Errorf("archive_dir %q: %v, %v", c.archiveDir, targets[0].Err, targets[1].Err)
		}
	}
}
