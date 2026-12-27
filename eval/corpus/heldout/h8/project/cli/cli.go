// Package cli implements the quanta command line.
package cli

import (
	"bufio"
	"errors"
	"fmt"
	"io"
)

// Exit codes.
const (
	exitOK    = 0
	exitInput = 1
	exitUsage = 2
)

// usageError is a mistake in how the command was called, not in its data.
type usageError struct{ message string }

func (e usageError) Error() string { return e.message }

func usagef(format string, args ...any) error {
	return usageError{fmt.Sprintf(format, args...)}
}

// Run executes one command line, without the program name, and returns the
// exit code.
func Run(args []string, stdin io.Reader, stdout, stderr io.Writer) int {
	out := bufio.NewWriter(stdout)
	err := dispatch(args, stdin, out)
	if err == nil {
		err = out.Flush()
	}
	if err == nil {
		return exitOK
	}
	fmt.Fprintln(stderr, "quanta:", err)
	var usage usageError
	if errors.As(err, &usage) {
		fmt.Fprintln(stderr, `Run "quanta help" for usage.`)
		return exitUsage
	}
	return exitInput
}

func dispatch(args []string, stdin io.Reader, out io.Writer) error {
	if len(args) == 0 {
		return usagef("no command given")
	}
	name, rest := args[0], args[1:]
	if name == "help" || name == "--help" || name == "-h" {
		return help(rest, out)
	}
	cmd, ok := findCommand(name)
	if !ok {
		return usagef("unknown command %q", name)
	}
	opts, operands, err := parseOptions(cmd, rest)
	if err != nil {
		return err
	}
	if opts.help {
		return help([]string{name}, out)
	}
	if len(operands) < cmd.min || cmd.max >= 0 && len(operands) > cmd.max {
		return usagef("wrong number of arguments, expected: quanta %s", cmd.usage)
	}
	return cmd.run(request{opts: opts, args: operands, stdin: stdin, out: out})
}
