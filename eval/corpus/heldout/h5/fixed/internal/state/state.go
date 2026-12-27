// Package state keeps what logtidy has to remember between runs.
package state

import (
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
	"time"
)

// State is the content of the state file.
type State struct {
	// Since says, per log, when its current file was started.
	Since map[string]time.Time `json:"since"`
	// Holds lists the archives that must not be removed.
	Holds map[string]bool `json:"holds"`

	path string
}

// Load reads the state file. A missing file gives an empty state.
func Load(path string) (*State, error) {
	s := &State{path: path}
	data, err := os.ReadFile(path)
	if err != nil && !errors.Is(err, fs.ErrNotExist) {
		return nil, err
	}
	if err == nil {
		if err := json.Unmarshal(data, s); err != nil {
			return nil, fmt.Errorf("state file %s: %w", path, err)
		}
	}
	if s.Since == nil {
		s.Since = map[string]time.Time{}
	}
	if s.Holds == nil {
		s.Holds = map[string]bool{}
	}
	return s, nil
}

// Save replaces the state file in one step.
func (s *State) Save() error {
	data, err := json.MarshalIndent(s, "", "  ")
	if err != nil {
		return err
	}
	if err := os.MkdirAll(filepath.Dir(s.path), 0o755); err != nil {
		return err
	}
	tmp := s.path + ".tmp"
	if err := os.WriteFile(tmp, append(data, '\n'), 0o644); err != nil {
		return err
	}
	return os.Rename(tmp, s.path)
}

// Started returns when the log's current file was started. A log that was
// never seen before starts now.
func (s *State) Started(log string, now time.Time) time.Time {
	since, ok := s.Since[log]
	if !ok {
		s.Since[log] = now
		return now
	}
	return since
}

// Rotated records that the log was started afresh.
func (s *State) Rotated(log string, now time.Time) {
	s.Since[log] = now
}

// Hold protects an archive from removal.
func (s *State) Hold(archive string) {
	s.Holds[holdKey(archive)] = true
}

// Release ends the protection. It reports whether the archive was held.
func (s *State) Release(archive string) bool {
	held := s.Held(archive)
	delete(s.Holds, holdKey(archive))
	return held
}

// Held reports whether an archive is protected from removal.
func (s *State) Held(archive string) bool {
	return s.Holds[holdKey(archive)]
}

// holdKey names an archive the same way before and after compression.
func holdKey(archive string) string {
	return strings.TrimSuffix(archive, ".gz")
}
