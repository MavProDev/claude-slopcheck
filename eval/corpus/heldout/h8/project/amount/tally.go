package amount

import "slices"

// Tally keeps one running total for each dimension. The zero Tally is empty
// and ready to use.
type Tally struct {
	totals []Amount
}

// Add counts an amount. The first amount of a dimension sets the unit of its
// total.
func (t *Tally) Add(a Amount) {
	for i, total := range t.totals {
		if total.Dimension() == a.Dimension() {
			t.totals[i], _ = total.Add(a)
			return
		}
	}
	t.totals = append(t.totals, a)
}

// Totals returns the totals in the order their dimensions were first seen.
func (t *Tally) Totals() []Amount {
	return slices.Clone(t.totals)
}
