// Package cli is the command line of logtidy.
package cli

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"time"

	"example.com/logtidy/internal/config"
)

const (
	exitOK     = 0
	exitFailed = 1
	exitUsage  = 2

	defaultConfig = "/etc/logtidy.conf"
)

// usageError is a mistake in the command line or the settings.
type usageError struct{ error }

func usagef(format string, args ...any) error {
	return usageError{fmt.Errorf(format, args...)}
}

type app struct {
	out   io.Writer
	now   time.Time
	force bool
	cfg   *config.Config
}

// Run executes one command line and returns the exit status.
func Run(args []string, stdout, stderr io.Writer, now time.Time) int {
	a := &app{out: stdout, now: now}
	err := a.dispatch(args)
	if err == nil {
		return exitOK
	}
	fmt.Fprintf(stderr, "logtidy: %v\n", err)
	if errors.As(err, &usageError{}) {
		return exitUsage
	}
	return exitFailed
}

func (a *app) dispatch(args []string) error {
	if len(args) == 0 {
		return usagef("no command given; try \"logtidy help\"")
	}
	name := args[0]
	if name == "-h" || name == "-help" || name == "--help" {
		name = "help"
	}
	fs := flag.NewFlagSet(name, flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	path := fs.String("config", defaultConfig, "")
	if name == "run" {
		fs.BoolVar(&a.force, "force", false, "")
	}
	err := fs.Parse(args[1:])
	if name == "help" || errors.Is(err, flag.ErrHelp) {
		fmt.Fprint(a.out, helpText)
		return nil
	}
	if err != nil {
		return usageError{err}
	}
	if a.cfg, err = config.Load(*path); err != nil {
		return usageError{err}
	}

	names := fs.Args()
	switch {
	case name == "hold" && len(names) > 0:
		return a.changeHolds(names, a.hold)
	case name == "release" && len(names) > 0:
		return a.changeHolds(names, a.release)
	case name == "run" && len(names) == 0:
		return a.run()
	case name == "status" && len(names) == 0:
		return a.status()
	}
	return usagef("cannot make sense of %q; try \"logtidy help\"", args)
}
