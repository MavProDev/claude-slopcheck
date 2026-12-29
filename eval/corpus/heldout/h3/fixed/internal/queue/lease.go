package queue

import (
	"fmt"
	"time"
)

// Result is the outcome of one run. Error is empty when the run succeeded.
type Result struct {
	Error  string
	Output string
}

// Claim marks the next ready job as running until the lease ends and returns
// it. It returns nil when no job is ready.
func (q *Queue) Claim(now time.Time, lease time.Duration) (*Job, error) {
	data, unlock, err := q.open()
	if err != nil {
		return nil, err
	}
	defer unlock()
	releaseExpired(data, now)

	var next *Job
	for i := range data.Jobs {
		job := &data.Jobs[i]
		if data.status(job, now) == Ready && (next == nil || before(job, next)) {
			next = job
		}
	}
	if next == nil {
		return nil, nil
	}
	next.State = Running
	next.Attempts++
	next.Run++
	next.LeaseUntil = now.Add(lease)
	if err := q.store.Save(data); err != nil {
		return nil, err
	}
	claimed := *next
	return &claimed, nil
}

// releaseExpired returns jobs to the queue whose worker went away.
func releaseExpired(data *Data, now time.Time) {
	for i := range data.Jobs {
		job := &data.Jobs[i]
		if job.State == Running && job.LeaseUntil.Before(now) {
			job.State = Waiting
			job.Attempts--
			job.LeaseUntil = time.Time{}
		}
	}
}

// Finish records the result of a run and returns the job as it is afterwards:
// done, waiting for another attempt, or dead.
func (q *Queue) Finish(id, run int, result Result, now time.Time) (Job, error) {
	data, unlock, err := q.open()
	if err != nil {
		return Job{}, err
	}
	defer unlock()
	job := data.find(id)
	if job == nil || job.State != Running || job.Run != run {
		return Job{}, fmt.Errorf("job %d: %w", id, ErrLostLease)
	}
	job.LeaseUntil = time.Time{}
	job.RunAt = time.Time{}
	job.Error = result.Error
	job.Output = result.Output
	switch {
	case result.Error == "":
		job.State = Done
		job.FinishedAt = now
	case job.Attempts >= job.MaxAttempts:
		job.State = Dead
		job.FinishedAt = now
	default:
		job.State = Waiting
		job.RunAt = now.Add(q.backoff.Delay(job.Attempts))
	}
	return *job, q.store.Save(data)
}
