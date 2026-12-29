package cli

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"os"
	"strings"
	"text/tabwriter"

	"example.com/quanta/amount"
	"example.com/quanta/unit"
)

// request is everything a command needs to do its work.
type request struct {
	opts  options
	args  []string
	stdin io.Reader
	out   io.Writer
}

// print writes an amount in the unit of --in, or in its own.
func (r request) print(a amount.Amount) error {
	if r.opts.in != nil {
		var err error
		if a, err = a.Convert(*r.opts.in); err != nil {
			return err
		}
	}
	_, err := fmt.Fprintln(r.out, a.Format(r.opts.format))
	return err
}

// amounts parses all operands.
func (r request) amounts() ([]amount.Amount, error) {
	parsed := make([]amount.Amount, len(r.args))
	for i, arg := range r.args {
		a, err := amount.Parse(arg)
		if err != nil {
			return nil, err
		}
		parsed[i] = a
	}
	return parsed, nil
}

func runConvert(r request) error {
	a, err := amount.Parse(r.args[0])
	if err != nil {
		return err
	}
	to, err := unit.Find(r.args[1])
	if err != nil {
		return err
	}
	r.opts.in = &to
	return r.print(a)
}

func runAdd(r request) error {
	terms, err := r.amounts()
	if err != nil {
		return err
	}
	total := terms[0]
	for _, term := range terms[1:] {
		if total, err = total.Add(term); err != nil {
			return err
		}
	}
	return r.print(total)
}

func runRound(r request) error {
	pair, err := r.amounts()
	if err != nil {
		return err
	}
	rounded, err := pair[0].Round(pair[1], r.opts.format.Mode)
	if err != nil {
		return err
	}
	r.opts.format.Mode = amount.HalfAway
	return r.print(rounded)
}

func runBreak(r request) error {
	a, err := amount.Parse(r.args[0])
	if err != nil {
		return err
	}
	var units []unit.Unit
	for _, name := range strings.Split(r.args[1], ",") {
		u, err := unit.Find(name)
		if err != nil {
			return err
		}
		units = append(units, u)
	}
	parts, err := a.Break(units, r.opts.format.Places, r.opts.format.Mode)
	if err != nil {
		return err
	}
	fmt.Fprintln(r.out, parts)
	return nil
}

func runSum(r request) error {
	source := r.stdin
	if len(r.args) == 1 && r.args[0] != "-" {
		file, err := os.Open(r.args[0])
		if err != nil {
			return err
		}
		defer file.Close()
		source = file
	}
	tally, err := readTally(source)
	if err != nil {
		return err
	}
	totals := tally.Totals()
	if len(totals) == 0 {
		return errors.New("there are no amounts to sum")
	}
	for _, total := range totals {
		if err := r.print(total); err != nil {
			return err
		}
	}
	return nil
}

// readTally adds up one amount per line. A # starts a comment.
func readTally(source io.Reader) (*amount.Tally, error) {
	var tally amount.Tally
	lines := bufio.NewScanner(source)
	for n := 1; lines.Scan(); n++ {
		text, _, _ := strings.Cut(strings.TrimPrefix(lines.Text(), "\ufeff"), "#")
		if text = strings.TrimSpace(text); text == "" {
			continue
		}
		a, err := amount.Parse(text)
		if err != nil {
			return nil, fmt.Errorf("line %d: %w", n, err)
		}
		tally.Add(a)
	}
	return &tally, lines.Err()
}

func runUnits(r request) error {
	table := tabwriter.NewWriter(r.out, 0, 0, 2, ' ', 0)
	exact := amount.Format{Places: amount.MaxPlaces}
	for _, d := range unit.Dimensions() {
		base := unit.Base(d)
		for _, u := range unit.InDimension(d) {
			size := amount.New(unit.Ratio(u, base), base)
			fmt.Fprintf(table, "%s\t%s\t%s\t%s\n", u.Symbol(), u.Name(),
				size.Format(exact), strings.Join(u.Spellings(), ", "))
		}
	}
	return table.Flush()
}
