// Package worker takes jobs from a queue and runs them.
package worker

import (
	"context"
	"errors"
	"fmt"
	"io"
	"time"

	"example.org/jobq/internal/queue"
)

// leaseMargin is how much longer than its timeout a job stays claimed.
const leaseMargin = time.Minute

// Worker runs the jobs of one queue, one at a time.
type Worker struct {
	Queue   *queue.Queue
	Timeout time.Duration
	Poll    time.Duration
	Drain   bool
	Now     func() time.Time
	Log     io.Writer
}

// Run works until ctx is cancelled or, when draining, until no job is ready.
// A job that has been started is always finished first.
func (w *Worker) Run(ctx context.Context) error {
	for ctx.Err() == nil {
		job, err := w.Queue.Claim(w.Now(), w.Timeout+leaseMargin)
		if err != nil {
			return err
		}
		if job == nil {
			if w.Drain {
				return nil
			}
			select {
			case <-ctx.Done():
			case <-time.After(w.Poll):
			}
			continue
		}
		result := execute(context.Background(), job, w.Timeout)
		after, err := w.Queue.Finish(job.ID, job.Run, result, w.Now())
		if errors.Is(err, queue.ErrLostLease) {
			continue
		}
		if err != nil {
			return err
		}
		w.report(&after)
	}
	return nil
}

func (w *Worker) report(job *queue.Job) {
	switch job.State {
	case queue.Done:
		fmt.Fprintf(w.Log, "job %d: done\n", job.ID)
	case queue.Dead:
		fmt.Fprintf(w.Log, "job %d: %s, giving up after %d attempts\n", job.ID, job.Error, job.Attempts)
	default:
		fmt.Fprintf(w.Log, "job %d: %s, attempt %d of %d, next at %s\n", job.ID, job.Error,
			job.Attempts, job.MaxAttempts, job.RunAt.Local().Format("15:04:05"))
	}
}
