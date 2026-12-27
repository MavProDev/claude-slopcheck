// Package queue holds the rules of the job queue: which job runs next, and
// what happens to it afterwards.
package queue

import "time"

// State is the stored state of a job.
type State string

const (
	Waiting   State = "waiting"
	Running   State = "running"
	Done      State = "done"
	Dead      State = "dead"
	Cancelled State = "cancelled"
)

// Status is what users see: the state, with waiting jobs told apart by what
// they are waiting for.
type Status string

const (
	Ready   Status = "ready"
	Delayed Status = "delayed"
	Blocked Status = "blocked"
)

// Job is one command in the queue.
type Job struct {
	ID          int       `json:"id"`
	Command     []string  `json:"command"`
	Dir         string    `json:"dir"`
	Priority    int       `json:"priority"`
	State       State     `json:"state"`
	Attempts    int       `json:"attempts"`
	MaxAttempts int       `json:"max_attempts"`
	Run         int       `json:"run"`
	After       []int     `json:"after,omitempty"`
	AddedAt     time.Time `json:"added_at"`
	RunAt       time.Time `json:"run_at,omitzero"`
	LeaseUntil  time.Time `json:"lease_until,omitzero"`
	FinishedAt  time.Time `json:"finished_at,omitzero"`
	Error       string    `json:"error,omitempty"`
	Output      string    `json:"output,omitempty"`
}

// Entry is a job together with its status at the time of asking.
type Entry struct {
	Job
	Status Status
}

// Data is everything the queue file holds. Jobs are in order of id.
type Data struct {
	NextID int   `json:"next_id"`
	Jobs   []Job `json:"jobs"`
}

func (d *Data) find(id int) *Job {
	for i := range d.Jobs {
		if d.Jobs[i].ID == id {
			return &d.Jobs[i]
		}
	}
	return nil
}

func (d *Data) status(job *Job, now time.Time) Status {
	if job.State != Waiting {
		return Status(job.State)
	}
	for _, id := range job.After {
		if dep := d.find(id); dep == nil || dep.State != Done {
			return Blocked
		}
	}
	if job.RunAt.After(now) {
		return Delayed
	}
	return Ready
}

// before reports whether a is to run before b when both are ready.
func before(a, b *Job) bool {
	if a.Priority != b.Priority {
		return a.Priority > b.Priority
	}
	return a.ID < b.ID
}
