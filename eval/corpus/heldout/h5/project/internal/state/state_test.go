package state

import (
	"errors"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestSaveAndLoad(t *testing.T) {
	path := filepath.Join(t.TempDir(), "sub", "state.json")
	now := time.Date(2026, 3, 1, 12, 0, 0, 0, time.UTC)
	s, err := Load(path)
	if err != nil {
		t.Fatal(err)
	}
	if got := s.Started("/a.log", now); !got.Equal(now) {
		t.Errorf("a new log started %v", got)
	}
	s.Hold("/a.log.20260301-000000.gz")
	if err := s.Save(); err != nil {
		t.Fatal(err)
	}

	s, err = Load(path)
	if err != nil {
		t.Fatal(err)
	}
	if got := s.Started("/a.log", now.Add(time.Hour)); !got.Equal(now) {
		t.Errorf("a known log started %v", got)
	}
	if !s.Release("/a.log.20260301-000000.gz") {
		t.Error("the hold was lost")
	}
	if s.Release("/a.log.20260301-000000.gz") {
		t.Error("released twice")
	}
}

func TestLoadDamagedFile(t *testing.T) {
	path := filepath.Join(t.TempDir(), "state.json")
	os.WriteFile(path, []byte("{"), 0o644)
	if _, err := Load(path); err == nil {
		t.Error("no error for a damaged file")
	}
}

func TestLock(t *testing.T) {
	path := filepath.Join(t.TempDir(), "state.json")
	unlock, err := Lock(path)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := Lock(path); !errors.Is(err, ErrBusy) {
		t.Errorf("second lock: %v", err)
	}
	unlock()
	unlock, err = Lock(path)
	if err != nil {
		t.Fatalf("after unlock: %v", err)
	}
	unlock()
}
