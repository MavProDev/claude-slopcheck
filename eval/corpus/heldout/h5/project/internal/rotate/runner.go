package rotate

import (
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"time"

	"example.com/logtidy/internal/archive"
	"example.com/logtidy/internal/config"
	"example.com/logtidy/internal/state"
	"example.com/logtidy/internal/units"
)

// Runner applies the settings to one log at a time.
type Runner struct {
	State *state.State
	Now   time.Time
	Force bool
	Out   io.Writer
}

// Process rotates the log if it is due, then compresses and prunes its
// archives. Trouble with one archive does not stop work on the others.
func (r *Runner) Process(t Target) error {
	if t.Err != nil {
		return t.Err
	}
	info, err := os.Stat(t.Path)
	if err != nil {
		return err
	}
	list, err := t.Archives()
	if err != nil {
		return err
	}
	if reason := r.due(t, info.Size()); reason != "" {
		a := archive.New(t.ArchiveDir(), filepath.Base(t.Path), r.Now)
		a.Size = info.Size()
		r.say("rotate", "%s -> %s (%s)", t.Path, a.Path, reason)
		if err := rotateLog(t, a.Path, info); err != nil {
			return err
		}
		r.State.Rotated(t.Path, r.Now)
		list = append([]archive.Archive{a}, list...)
	}

	var errs []error
	if t.Group.Compress {
		for i := range list {
			if i < t.Group.CompressDelay || list[i].Gzip {
				continue
			}
			if err := r.compress(&list[i]); err != nil {
				errs = append(errs, err)
			}
		}
	}
	for _, old := range expired(list, t.Group, r.State.Held, r.Now) {
		r.say("remove", "%s (%s)", old.Path, old.reason)
		if err := os.Remove(old.Path); err != nil {
			errs = append(errs, err)
		}
	}
	return errors.Join(errs...)
}

// due returns why the log has to be rotated now, or "" if it does not.
func (r *Runner) due(t Target, size int64) string {
	started := r.State.Started(t.Path, r.Now)
	g := t.Group
	switch {
	case size == 0:
		return ""
	case r.Force:
		return "forced"
	case g.MaxSize > 0 && size >= g.MaxSize:
		return "size " + units.FormatSize(size)
	case g.Every > 0 && r.Now.Sub(started) >= g.Every:
		return "age"
	}
	return ""
}

func rotateLog(t Target, dest string, info os.FileInfo) error {
	if err := os.MkdirAll(t.ArchiveDir(), 0o755); err != nil {
		return err
	}
	if t.Group.Mode == config.ModeCopy {
		return copyLog(t.Path, dest, info)
	}
	return moveLog(t.Path, dest, info)
}

func (r *Runner) compress(a *archive.Archive) error {
	r.say("compress", "%s", a.Path)
	path, err := compress(a.Path)
	if err != nil {
		return err
	}
	info, err := os.Stat(path)
	if err != nil {
		return err
	}
	a.Path, a.Gzip, a.Size = path, true, info.Size()
	return nil
}

func (r *Runner) say(action, format string, args ...any) {
	fmt.Fprintf(r.Out, "%s %s\n", action, fmt.Sprintf(format, args...))
}
