package cli

import (
	"fmt"
	"io"
)

// command describes one subcommand. A max of -1 means no upper limit.
type command struct {
	name     string
	usage    string
	summary  string
	details  string
	min, max int
	options  []string
	run      func(request) error
}

var commands = []command{
	{
		name: "convert", usage: "convert AMOUNT UNIT", min: 2, max: 2,
		summary: "express an amount in another unit",
		options: []string{"--places", "--fixed", "--mode"},
		run:     runConvert,
	},
	{
		name: "add", usage: "add AMOUNT AMOUNT...", min: 2, max: -1,
		summary: "add amounts of the same kind",
		details: "The result has the unit of the first amount unless --in is given.",
		options: []string{"--in", "--places", "--fixed", "--mode"},
		run:     runAdd,
	},
	{
		name: "round", usage: "round AMOUNT STEP", min: 2, max: 2,
		summary: "round to a multiple of a step",
		details: "The result has the unit of STEP. --mode chooses between the two nearest multiples.",
		options: []string{"--places", "--fixed", "--mode"},
		run:     runRound,
	},
	{
		name: "break", usage: "break AMOUNT UNIT,UNIT...", min: 2, max: 2,
		summary: "spread an amount over several units",
		details: "Only the smallest unit gets decimals. Units that come out as zero are left out.",
		options: []string{"--places", "--mode"},
		run:     runBreak,
	},
	{
		name: "sum", usage: "sum [FILE]", min: 0, max: 1,
		summary: "total a list with one amount per line",
		details: "Reads standard input when FILE is missing or \"-\". Blank lines and anything\n" +
			"after a # are skipped. Each kind of amount gets its own total, in the unit of\n" +
			"its first line unless --in is given.",
		options: []string{"--in", "--places", "--fixed", "--mode"},
		run:     runSum,
	},
	{
		name: "units", usage: "units", min: 0, max: 0,
		summary: "list the known units",
		details: "The columns are symbol, name, exact size and other spellings.",
		run:     runUnits,
	},
}

var optionHelp = map[string]string{
	"--in":     "--in UNIT      show the result in this unit",
	"--places": "--places N     decimal places, 0 to 30 (default 6)",
	"--fixed":  "--fixed        keep trailing zeros",
	"--mode":   "--mode MODE    half-away (default), half-even, floor, ceil or trunc",
}

// findCommand looks a subcommand up by name.
func findCommand(name string) (command, bool) {
	for _, c := range commands {
		if c.name == name {
			return c, true
		}
	}
	return command{}, false
}

func help(args []string, out io.Writer) error {
	if len(args) == 0 {
		fmt.Fprint(out, "quanta works with amounts that have units.\n\nCommands:\n")
		for _, c := range commands {
			fmt.Fprintf(out, "  %-26s %s\n", c.usage, c.summary)
		}
		fmt.Fprint(out, "\nQuote amounts that contain spaces. Run \"quanta help COMMAND\" for details.\n")
		return nil
	}
	c, ok := findCommand(args[0])
	if !ok {
		return usagef("unknown command %q", args[0])
	}
	fmt.Fprintf(out, "Usage: quanta %s\n\nIt can %s.\n", c.usage, c.summary)
	if c.details != "" {
		fmt.Fprintln(out, c.details)
	}
	if len(c.options) > 0 {
		fmt.Fprint(out, "\nOptions:\n")
		for _, name := range c.options {
			fmt.Fprintf(out, "  %s\n", optionHelp[name])
		}
	}
	return nil
}
