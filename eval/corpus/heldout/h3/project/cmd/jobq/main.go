// Command jobq keeps a queue of shell-free commands in a file and runs them.
package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"time"

	"example.org/jobq/internal/backoff"
	"example.org/jobq/internal/queue"
	"example.org/jobq/internal/store"
)

const (
	exitOK       = 0
	exitError    = 1
	exitUsage    = 2
	exitNotFound = 3
)

// usageError marks mistakes in how the program was called.
type usageError struct{ msg string }

func (e usageError) Error() string { return e.msg }

func usagef(format string, args ...any) error {
	return usageError{fmt.Sprintf(format, args...)}
}

type app struct {
	stdout io.Writer
	stderr io.Writer
	now    func() time.Time
	queue  *queue.Queue
}

var commands = map[string]func(*app, []string) error{
	"add":    (*app).add,
	"list":   (*app).list,
	"show":   (*app).show,
	"work":   (*app).work,
	"cancel": (*app).cancel,
	"retry":  (*app).retry,
	"purge":  (*app).purge,
}

func main() {
	a := &app{stdout: os.Stdout, stderr: os.Stderr, now: time.Now}
	os.Exit(a.run(os.Args[1:]))
}

func (a *app) run(args []string) int {
	err := a.dispatch(args)
	var usage usageError
	switch {
	case err == nil:
		return exitOK
	case errors.As(err, &usage):
		fmt.Fprintf(a.stderr, "jobq: %v\nRun 'jobq help' for usage.\n", err)
		return exitUsage
	case errors.Is(err, queue.ErrNotFound):
		fmt.Fprintf(a.stderr, "jobq: %v\n", err)
		return exitNotFound
	default:
		fmt.Fprintf(a.stderr, "jobq: %v\n", err)
		return exitError
	}
}

func (a *app) dispatch(args []string) error {
	global := newFlags("jobq")
	dir := global.String("dir", defaultDir(), "")
	if err := global.Parse(args); err != nil {
		if errors.Is(err, flag.ErrHelp) {
			return a.help(nil)
		}
		return usagef("%v", err)
	}
	if global.NArg() == 0 {
		return usagef("no command given")
	}
	name, rest := global.Arg(0), global.Args()[1:]
	if name == "help" {
		return a.help(rest)
	}
	command, ok := commands[name]
	if !ok {
		return usagef("unknown command %q", name)
	}

	a.queue = queue.New(store.Open(filepath.Join(*dir, "jobs.json")), backoff.Default)
	err := command(a, rest)
	if errors.Is(err, flag.ErrHelp) {
		return a.help([]string{name})
	}
	return err
}

func defaultDir() string {
	if dir := os.Getenv("JOBQ_DIR"); dir != "" {
		return dir
	}
	return ".jobq"
}

func newFlags(name string) *flag.FlagSet {
	flags := flag.NewFlagSet(name, flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	return flags
}
