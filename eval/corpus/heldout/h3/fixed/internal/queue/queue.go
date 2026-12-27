package queue

import (
	"errors"
	"fmt"
	"slices"
	"time"

	"example.org/jobq/internal/backoff"
)

var (
	// ErrNotFound is returned for an id that is not in the queue.
	ErrNotFound = errors.New("no such job")
	// ErrLostLease is returned for the result of a run that was given up on.
	ErrLostLease = errors.New("job is no longer held by this run")
)

// Store keeps the queue's data. Lock is held from before Load until after
// Save by every operation that changes something.
type Store interface {
	Lock() (unlock func(), err error)
	Load() (*Data, error)
	Save(*Data) error
}

// Queue applies the queue's rules to the data in a store.
type Queue struct {
	store   Store
	backoff backoff.Policy
}

func New(store Store, policy backoff.Policy) *Queue {
	return &Queue{store: store, backoff: policy}
}

func (q *Queue) open() (*Data, func(), error) {
	unlock, err := q.store.Lock()
	if err != nil {
		return nil, nil, err
	}
	data, err := q.store.Load()
	if err != nil {
		unlock()
		return nil, nil, err
	}
	return data, unlock, nil
}

// Add puts a new job in the queue and returns it with its id.
func (q *Queue) Add(job Job, now time.Time) (Job, error) {
	data, unlock, err := q.open()
	if err != nil {
		return Job{}, err
	}
	defer unlock()
	for _, id := range job.After {
		if data.find(id) == nil {
			return Job{}, fmt.Errorf("job %d: %w", id, ErrNotFound)
		}
	}
	job.ID = data.NextID
	job.State = Waiting
	job.AddedAt = now
	data.NextID++
	data.Jobs = append(data.Jobs, job)
	return job, q.store.Save(data)
}

// List returns all jobs, in the order in which ready ones are run.
func (q *Queue) List(now time.Time) ([]Entry, error) {
	data, err := q.store.Load()
	if err != nil {
		return nil, err
	}
	entries := make([]Entry, len(data.Jobs))
	for i := range data.Jobs {
		job := &data.Jobs[i]
		entries[i] = Entry{Job: *job, Status: data.status(job, now)}
	}
	slices.SortFunc(entries, func(a, b Entry) int {
		if before(&a.Job, &b.Job) {
			return -1
		}
		return 1
	})
	return entries, nil
}

// Get returns one job.
func (q *Queue) Get(id int, now time.Time) (Entry, error) {
	data, err := q.store.Load()
	if err != nil {
		return Entry{}, err
	}
	job := data.find(id)
	if job == nil {
		return Entry{}, fmt.Errorf("job %d: %w", id, ErrNotFound)
	}
	return Entry{Job: *job, Status: data.status(job, now)}, nil
}

// Cancel takes a waiting job out of the queue.
func (q *Queue) Cancel(id int, now time.Time) error {
	data, unlock, err := q.open()
	if err != nil {
		return err
	}
	defer unlock()
	job := data.find(id)
	if job == nil {
		return fmt.Errorf("job %d: %w", id, ErrNotFound)
	}
	if job.State != Waiting {
		return fmt.Errorf("job %d is %s, only waiting jobs can be cancelled", id, job.State)
	}
	job.State = Cancelled
	job.FinishedAt = now
	return q.store.Save(data)
}

// Retry puts a dead or cancelled job back in the queue, ready to run.
func (q *Queue) Retry(id int) error {
	data, unlock, err := q.open()
	if err != nil {
		return err
	}
	defer unlock()
	job := data.find(id)
	if job == nil {
		return fmt.Errorf("job %d: %w", id, ErrNotFound)
	}
	if job.State != Dead && job.State != Cancelled {
		return fmt.Errorf("job %d is %s, only dead or cancelled jobs can be retried", id, job.State)
	}
	job.State = Waiting
	job.Attempts = 0
	job.RunAt = time.Time{}
	job.FinishedAt = time.Time{}
	job.Error = ""
	return q.store.Save(data)
}
