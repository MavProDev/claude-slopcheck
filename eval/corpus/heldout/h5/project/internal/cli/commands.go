package cli

import (
	"errors"
	"fmt"
	"os"
	"time"

	"example.com/logtidy/internal/rotate"
	"example.com/logtidy/internal/state"
	"example.com/logtidy/internal/units"
)

func (a *app) run() error {
	unlock, err := state.Lock(a.cfg.StatePath)
	if err != nil {
		return err
	}
	defer unlock()
	st, err := state.Load(a.cfg.StatePath)
	if err != nil {
		return err
	}
	r := rotate.Runner{State: st, Now: a.now, Force: a.force, Out: a.out}
	if err := a.eachLog(r.Process); err != nil {
		return err
	}
	return st.Save()
}

func (a *app) status() error {
	st, err := state.Load(a.cfg.StatePath)
	if err != nil {
		return err
	}
	return a.eachLog(func(t rotate.Target) error { return a.printStatus(t, st) })
}

// eachLog calls do for every configured log and gathers what went wrong.
func (a *app) eachLog(do func(rotate.Target) error) error {
	targets, err := rotate.Targets(a.cfg.Groups)
	if err != nil {
		return err
	}
	var errs []error
	for _, t := range targets {
		if err := do(t); err != nil {
			errs = append(errs, fmt.Errorf("[%s] %s: %w", t.Group.Name, t.Path, err))
		}
	}
	return errors.Join(errs...)
}

func (a *app) printStatus(t rotate.Target, st *state.State) error {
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
	since := "not seen yet"
	if when, ok := st.Since[t.Path]; ok {
		since = "since " + when.UTC().Format(time.RFC3339)
	}
	var total int64
	for _, old := range list {
		total += old.Size
	}
	fmt.Fprintf(a.out, "[%s] %s  %s  %s  archives: %d, %s\n", t.Group.Name, t.Path,
		units.FormatSize(info.Size()), since, len(list), units.FormatSize(total))
	for _, old := range list {
		mark := ""
		if st.Held(old.Path) {
			mark = "  held"
		}
		fmt.Fprintf(a.out, "    %s  %s%s\n", old.Path, units.FormatSize(old.Size), mark)
	}
	return nil
}

func (a *app) hold(st *state.State, path string) error {
	st.Hold(path)
	fmt.Fprintf(a.out, "holding %s\n", path)
	return nil
}

func (a *app) release(st *state.State, path string) error {
	if !st.Release(path) {
		return fmt.Errorf("%s is not held", path)
	}
	fmt.Fprintf(a.out, "released %s\n", path)
	return nil
}

// changeHolds applies change to every named archive and saves the result only
// if all of them went well.
func (a *app) changeHolds(names []string, change func(*state.State, string) error) error {
	unlock, err := state.Lock(a.cfg.StatePath)
	if err != nil {
		return err
	}
	defer unlock()
	st, err := state.Load(a.cfg.StatePath)
	if err != nil {
		return err
	}
	for _, name := range names {
		path, err := a.findArchive(name)
		if err != nil {
			return err
		}
		if err := change(st, path); err != nil {
			return err
		}
	}
	return st.Save()
}

// findArchive looks up a file among the archives of all configured logs and
// returns the path it is known by.
func (a *app) findArchive(name string) (string, error) {
	want, err := os.Stat(name)
	if err != nil {
		return "", err
	}
	targets, err := rotate.Targets(a.cfg.Groups)
	if err != nil {
		return "", err
	}
	for _, t := range targets {
		list, err := t.Archives()
		if err != nil {
			return "", err
		}
		for _, old := range list {
			if info, err := os.Stat(old.Path); err == nil && os.SameFile(info, want) {
				return old.Path, nil
			}
		}
	}
	return "", fmt.Errorf("%s is not an archive of a configured log", name)
}
