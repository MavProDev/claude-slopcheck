package cli

import (
	"slices"
	"strconv"
	"strings"

	"example.com/quanta/amount"
	"example.com/quanta/unit"
)

// options are the parsed --options of one command line.
type options struct {
	format amount.Format
	in     *unit.Unit
	help   bool
}

// parseOptions separates options from operands. They may come in any order.
func parseOptions(cmd command, args []string) (options, []string, error) {
	opts := options{format: amount.Format{Places: amount.DefaultPlaces}}
	var operands []string
	for i := 0; i < len(args); i++ {
		arg := args[i]
		if arg == "--" {
			operands = append(operands, args[i+1:]...)
			break
		}
		if !isOption(arg) {
			operands = append(operands, arg)
			continue
		}
		if arg == "--help" || arg == "-h" {
			opts.help = true
			return opts, nil, nil
		}
		name, value, attached := strings.Cut(arg, "=")
		if !slices.Contains(cmd.options, name) {
			return opts, nil, usagef("%s has no option %s", cmd.name, name)
		}
		if name == "--fixed" {
			if attached {
				return opts, nil, usagef("--fixed takes no value")
			}
			opts.format.Fixed = true
			continue
		}
		if !attached {
			i++
			if i == len(args) {
				return opts, nil, usagef("%s needs a value", name)
			}
			value = args[i]
		}
		if err := opts.set(name, value); err != nil {
			return opts, nil, usagef("%s: %v", name, err)
		}
	}
	return opts, operands, nil
}

func (o *options) set(name, value string) error {
	switch name {
	case "--places":
		n, err := strconv.Atoi(value)
		if err != nil || n < 0 || n > amount.MaxPlaces {
			return usagef("%q is not a number from 0 to %d", value, amount.MaxPlaces)
		}
		o.format.Places = n
	case "--mode":
		mode, err := amount.ParseMode(value)
		if err != nil {
			return err
		}
		o.format.Mode = mode
	case "--in":
		u, err := unit.Find(value)
		if err != nil {
			return err
		}
		o.in = &u
	}
	return nil
}

func isOption(arg string) bool {
	if len(arg) < 2 || arg[0] != '-' {
		return false
	}
	c := arg[1]
	return c == '-' || 'a' <= c && c <= 'z' || 'A' <= c && c <= 'Z'
}
