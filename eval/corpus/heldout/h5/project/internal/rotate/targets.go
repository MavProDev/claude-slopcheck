// Package rotate decides what happens to each log and carries it out.
package rotate

import (
	"fmt"
	"os"
	"path/filepath"

	"example.com/logtidy/internal/archive"
	"example.com/logtidy/internal/config"
)

// Target is one log file matched by a group.
type Target struct {
	Group config.Group
	Path  string
	// Err is set when the log cannot be handled as configured.
	Err error
}

// ArchiveDir is the folder that holds the log's archives.
func (t Target) ArchiveDir() string {
	if t.Group.ArchiveDir != "" {
		return t.Group.ArchiveDir
	}
	return filepath.Dir(t.Path)
}

// Archives lists the log's archives, newest first.
func (t Target) Archives() ([]archive.Archive, error) {
	return archive.List(t.ArchiveDir(), filepath.Base(t.Path))
}

// Targets finds the logs of every group. Archives, symbolic links and
// anything else that is not a regular file are left out.
func Targets(groups []config.Group) ([]Target, error) {
	var targets []Target
	owners := map[string]Target{}
	for _, g := range groups {
		inGroup := map[string]bool{}
		for _, pattern := range g.Paths {
			paths, err := filepath.Glob(pattern)
			if err != nil {
				return nil, fmt.Errorf("[%s] %s: %w", g.Name, pattern, err)
			}
			for _, path := range paths {
				if inGroup[path] || archive.Owned(filepath.Base(path)) {
					continue
				}
				info, err := os.Lstat(path)
				if err != nil || !info.Mode().IsRegular() {
					continue
				}
				inGroup[path] = true
				t := Target{Group: g, Path: path}
				slot := filepath.Join(t.ArchiveDir(), filepath.Base(path))
				if other, ok := logOwner(owners, path, slot); ok {
					t.Err = fmt.Errorf("shares its archives with %s in [%s]", other.Path, other.Group.Name)
				} else {
					owners[path], owners[slot] = t, t
				}
				targets = append(targets, t)
			}
		}
	}
	return targets, nil
}

func logOwner(owners map[string]Target, path, slot string) (Target, bool) {
	if t, ok := owners[path]; ok {
		return t, true
	}
	t, ok := owners[slot]
	return t, ok
}
