package archive

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

func TestListNewestFirst(t *testing.T) {
	dir := t.TempDir()
	for _, name := range []string{
		"app.log",
		"app.log.20260101-000000.gz",
		"app.log.20260103-000000",
		"app.log.20260102-000000-10.gz",
		"app.log.20260102-000000-2.gz",
		"app.log.20260102-000000.gz",
		"app.log.20260101-000000",
		"app.log.20261399-000000",
		"other.log.20260104-000000",
		"app.log.20260105-000000" + TempExt,
	} {
		if err := os.WriteFile(filepath.Join(dir, name), []byte("x"), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	list, err := List(dir, "app.log")
	if err != nil {
		t.Fatal(err)
	}
	var got []string
	for _, a := range list {
		got = append(got, filepath.Base(a.Path))
	}
	want := []string{
		"app.log.20260103-000000",
		"app.log.20260102-000000-10.gz",
		"app.log.20260102-000000-2.gz",
		"app.log.20260102-000000.gz",
		"app.log.20260101-000000",
	}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("got %v\nwant %v", got, want)
	}
}

func TestListMissingFolder(t *testing.T) {
	list, err := List(filepath.Join(t.TempDir(), "none"), "app.log")
	if err != nil || len(list) != 0 {
		t.Errorf("got %v, %v", list, err)
	}
}

func TestOwned(t *testing.T) {
	for name, want := range map[string]bool{
		"app.log":                           false,
		"app.log.1":                         false,
		"app-20260101.log":                  false,
		"app.log.20260101-000000":           true,
		"app.log.20260101-000000-3.gz":      true,
		"app.log.20260101-000000" + TempExt: true,
	} {
		if Owned(name) != want {
			t.Errorf("Owned(%q) = %v", name, !want)
		}
	}
}
