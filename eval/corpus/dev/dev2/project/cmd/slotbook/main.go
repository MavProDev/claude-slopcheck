// Command slotbook edits a calendar file.
package main

import (
	"fmt"
	"os"
	"strconv"

	"example.com/slotbook/slots"
)

func run(args []string) error {
	if len(args) < 2 {
		return fmt.Errorf("usage: slotbook <file> book|cancel|list ...")
	}
	c, err := slots.Load(args[0])
	if err != nil {
		return err
	}
	switch {
	case args[1] == "book" && len(args) == 5:
		start, err := strconv.Atoi(args[3])
		if err != nil {
			return err
		}
		end, err := strconv.Atoi(args[4])
		if err != nil {
			return err
		}
		if err := c.Book(slots.Booking{Name: args[2], Start: start, End: end}); err != nil {
			return err
		}
	case args[1] == "cancel" && len(args) == 3:
		if err := c.Cancel(args[2]); err != nil {
			return err
		}
	case args[1] == "list" && len(args) == 2:
		for _, b := range c.List() {
			fmt.Printf("%02d:%02d-%02d:%02d %s\n", b.Start/60, b.Start%60, b.End/60, b.End%60, b.Name)
		}
		return nil
	default:
		return fmt.Errorf("unknown command")
	}
	return c.Save(args[0])
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, "slotbook:", err)
		os.Exit(1)
	}
}
