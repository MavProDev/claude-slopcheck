package queue

import "time"

// Purge deletes jobs that were done or cancelled by the cutoff, and dead ones
// too if asked. It returns how many it deleted.
func (q *Queue) Purge(cutoff time.Time, dead bool) (int, error) {
	data, unlock, err := q.open()
	if err != nil {
		return 0, err
	}
	defer unlock()

	kept := make([]Job, 0, len(data.Jobs))
	for _, job := range data.Jobs {
		if !purgeable(&job, cutoff, dead) {
			kept = append(kept, job)
		}
	}
	removed := len(data.Jobs) - len(kept)
	if removed == 0 {
		return 0, nil
	}
	data.Jobs = kept
	return removed, q.store.Save(data)
}

func purgeable(job *Job, cutoff time.Time, dead bool) bool {
	switch job.State {
	case Done, Cancelled:
		return !job.FinishedAt.After(cutoff)
	case Dead:
		return dead && !job.FinishedAt.After(cutoff)
	default:
		return false
	}
}
