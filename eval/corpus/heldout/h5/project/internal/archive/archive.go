// Package archive names, recognises and lists rotated logs.
package archive

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"
)

const (
	stamp = "20060102-150405"

	// GzipExt is added to the name of a compressed archive.
	GzipExt = ".gz"
	// TempExt marks a file that is still being written.
	TempExt = ".logtidy-tmp"
)

var pattern = regexp.MustCompile(`^(.+)\.(\d{8}-\d{6})(?:-(\d+))?(\.gz)?$`)

// Archive is one rotated log on disk.
type Archive struct {
	Path string
	Time time.Time
	Seq  int
	Gzip bool
	Size int64
}

// parse splits an archive's file name into the log's name and the details.
func parse(name string) (base string, a Archive, ok bool) {
	m := pattern.FindStringSubmatch(name)
	if m == nil {
		return "", Archive{}, false
	}
	when, err := time.Parse(stamp, m[2])
	if err != nil {
		return "", Archive{}, false
	}
	seq := 1
	if m[3] != "" {
		if seq, err = strconv.Atoi(m[3]); err != nil {
			return "", Archive{}, false
		}
	}
	return m[1], Archive{Time: when, Seq: seq, Gzip: m[4] != ""}, true
}

// Owned reports whether a file name was produced by logtidy itself.
func Owned(name string) bool {
	_, _, ok := parse(name)
	return ok || strings.HasSuffix(name, TempExt)
}

// New picks an unused archive path in dir for a log rotated at now.
func New(dir, base string, now time.Time) Archive {
	now = now.UTC().Truncate(time.Second)
	first := filepath.Join(dir, base+"."+now.Format(stamp))
	a := Archive{Path: first, Time: now, Seq: 1}
	for taken(a.Path) {
		a.Seq++
		a.Path = fmt.Sprintf("%s-%d", first, a.Seq)
	}
	return a
}

func taken(path string) bool {
	for _, p := range []string{path, path + GzipExt} {
		if _, err := os.Lstat(p); err == nil {
			return true
		}
	}
	return false
}

// List returns the archives of the log called base in dir, newest first.
func List(dir, base string) ([]Archive, error) {
	entries, err := os.ReadDir(dir)
	if errors.Is(err, fs.ErrNotExist) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	var found []Archive
	for _, e := range entries {
		owner, a, ok := parse(e.Name())
		if !ok || owner != base || !e.Type().IsRegular() {
			continue
		}
		info, err := e.Info()
		if err != nil {
			return nil, err
		}
		a.Path = filepath.Join(dir, e.Name())
		a.Size = info.Size()
		found = append(found, a)
	}
	sort.Slice(found, func(i, j int) bool {
		a, b := found[i], found[j]
		if !a.Time.Equal(b.Time) {
			return a.Time.After(b.Time)
		}
		if a.Seq != b.Seq {
			return a.Seq > b.Seq
		}
		return !a.Gzip && b.Gzip
	})
	unique := found[:0]
	for _, a := range found {
		if n := len(unique); n > 0 && unique[n-1].Time.Equal(a.Time) && unique[n-1].Seq == a.Seq {
			continue
		}
		unique = append(unique, a)
	}
	return unique, nil
}
