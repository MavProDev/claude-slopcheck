package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"os"
	"os/signal"
	"strconv"
	"strings"
	"syscall"
	"text/tabwriter"
	"time"

	"example.org/jobq/internal/queue"
	"example.org/jobq/internal/span"
	"example.org/jobq/internal/worker"
)

const (
	timeLayout      = "2006-01-02 15:04:05"
	defaultAttempts = 5
	pollInterval    = time.Second
)

var namedPriorities = map[string]int{"low": -10, "normal": 0, "high": 10}

func (a *app) add(args []string) error {
	flags := newFlags("add")
	priority := flags.String("priority", "normal", "")
	delay := flags.String("delay", "0s", "")
	attempts := flags.Int("attempts", defaultAttempts, "")
	after := flags.String("after", "", "")
	if err := parse(flags, args); err != nil {
		return err
	}
	if flags.NArg() == 0 {
		return usagef("add needs a program to run")
	}
	level, err := parsePriority(*priority)
	if err != nil {
		return err
	}
	wait, err := span.Parse(*delay)
	if err != nil {
		return usagef("--delay: %v", err)
	}
	if *attempts < 1 {
		return usagef("--attempts must be at least 1")
	}
	var ids []int
	if *after != "" {
		for _, field := range strings.Split(*after, ",") {
			id, err := parseID(field)
			if err != nil {
				return err
			}
			ids = append(ids, id)
		}
	}
	dir, err := os.Getwd()
	if err != nil {
		return err
	}
	job := queue.Job{
		Command:     flags.Args(),
		Dir:         dir,
		Priority:    level,
		MaxAttempts: *attempts,
		After:       ids,
	}
	now := a.now()
	if wait > 0 {
		job.RunAt = now.Add(wait)
	}
	added, err := a.queue.Add(job, now)
	if err != nil {
		return err
	}
	fmt.Fprintln(a.stdout, added.ID)
	return nil
}

func (a *app) list(args []string) error {
	flags := newFlags("list")
	all := flags.Bool("all", false, "")
	if err := parseNoArgs(flags, args); err != nil {
		return err
	}
	entries, err := a.queue.List(a.now())
	if err != nil {
		return err
	}
	table := tabwriter.NewWriter(a.stdout, 0, 0, 2, ' ', 0)
	fmt.Fprintln(table, "ID\tSTATUS\tPRIORITY\tATTEMPTS\tCOMMAND")
	for _, e := range entries {
		if !*all && (e.State == queue.Done || e.State == queue.Cancelled) {
			continue
		}
		fmt.Fprintf(table, "%d\t%s\t%d\t%d/%d\t%s\n",
			e.ID, e.Status, e.Priority, e.Attempts, e.MaxAttempts, commandLine(e.Command))
	}
	return table.Flush()
}

func (a *app) show(args []string) error {
	id, err := onlyID("show", args)
	if err != nil {
		return err
	}
	e, err := a.queue.Get(id, a.now())
	if err != nil {
		return err
	}
	row := func(label, value string) {
		if value != "" {
			fmt.Fprintf(a.stdout, "%-10s %s\n", label+":", value)
		}
	}
	row("id", strconv.Itoa(e.ID))
	row("status", string(e.Status))
	row("command", commandLine(e.Command))
	row("directory", e.Dir)
	row("priority", strconv.Itoa(e.Priority))
	row("attempts", fmt.Sprintf("%d of %d", e.Attempts, e.MaxAttempts))
	row("after", strings.Trim(fmt.Sprint(e.After), "[]"))
	row("added", formatTime(e.AddedAt))
	row("run at", formatTime(e.RunAt))
	row("finished", formatTime(e.FinishedAt))
	row("error", e.Error)
	if e.Output != "" {
		fmt.Fprintf(a.stdout, "\n%s\n", strings.TrimSuffix(e.Output, "\n"))
	}
	return nil
}

func (a *app) work(args []string) error {
	flags := newFlags("work")
	drain := flags.Bool("drain", false, "")
	limit := flags.String("timeout", "10m", "")
	if err := parseNoArgs(flags, args); err != nil {
		return err
	}
	timeout, err := span.Parse(*limit)
	if err != nil {
		return usagef("--timeout: %v", err)
	}
	if timeout == 0 {
		return usagef("--timeout must be more than zero")
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	w := worker.Worker{
		Queue:   a.queue,
		Timeout: timeout,
		Poll:    pollInterval,
		Drain:   *drain,
		Now:     a.now,
		Log:     a.stdout,
	}
	return w.Run(ctx)
}

func (a *app) cancel(args []string) error {
	id, err := onlyID("cancel", args)
	if err != nil {
		return err
	}
	return a.queue.Cancel(id, a.now())
}

func (a *app) retry(args []string) error {
	id, err := onlyID("retry", args)
	if err != nil {
		return err
	}
	return a.queue.Retry(id)
}

func (a *app) purge(args []string) error {
	flags := newFlags("purge")
	older := flags.String("older-than", "7d", "")
	dead := flags.Bool("dead", false, "")
	if err := parseNoArgs(flags, args); err != nil {
		return err
	}
	age, err := span.Parse(*older)
	if err != nil {
		return usagef("--older-than: %v", err)
	}
	removed, err := a.queue.Purge(a.now().Add(-age), *dead)
	if err != nil {
		return err
	}
	fmt.Fprintf(a.stdout, "purged %d\n", removed)
	return nil
}

func parse(flags *flag.FlagSet, args []string) error {
	err := flags.Parse(args)
	if err == nil || errors.Is(err, flag.ErrHelp) {
		return err
	}
	return usagef("%s: %v", flags.Name(), err)
}

func parseNoArgs(flags *flag.FlagSet, args []string) error {
	if err := parse(flags, args); err != nil {
		return err
	}
	if flags.NArg() > 0 {
		return usagef("%s: unexpected argument %q", flags.Name(), flags.Arg(0))
	}
	return nil
}

func onlyID(name string, args []string) (int, error) {
	flags := newFlags(name)
	if err := parse(flags, args); err != nil {
		return 0, err
	}
	if flags.NArg() != 1 {
		return 0, usagef("%s needs exactly one job id", name)
	}
	return parseID(flags.Arg(0))
}

func parseID(text string) (int, error) {
	id, err := strconv.Atoi(strings.TrimSpace(text))
	if err != nil || id < 1 {
		return 0, usagef("%q is not a job id", text)
	}
	return id, nil
}

func parsePriority(text string) (int, error) {
	if level, ok := namedPriorities[text]; ok {
		return level, nil
	}
	level, err := strconv.Atoi(text)
	if err != nil || level < -100 || level > 100 {
		return 0, usagef("--priority must be low, normal, high, or a number from -100 to 100")
	}
	return level, nil
}

func commandLine(command []string) string {
	parts := make([]string, len(command))
	for i, arg := range command {
		if arg == "" || strings.ContainsAny(arg, " \t\n\"'\\") {
			arg = strconv.Quote(arg)
		}
		parts[i] = arg
	}
	return strings.Join(parts, " ")
}

func formatTime(t time.Time) string {
	if t.IsZero() {
		return ""
	}
	return t.Local().Format(timeLayout)
}
