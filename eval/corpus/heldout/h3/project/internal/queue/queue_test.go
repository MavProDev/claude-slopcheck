package queue

import (
	"errors"
	"testing"
	"time"

	"example.org/jobq/internal/backoff"
)

var (
	start  = time.Date(2024, 3, 1, 12, 0, 0, 0, time.UTC)
	policy = backoff.Policy{Base: 10 * time.Second, Max: time.Minute}
)

const lease = 5 * time.Minute

func newQueue() *Queue {
	return New(newMemStore(), policy)
}

func add(t *testing.T, q *Queue, job Job) int {
	t.Helper()
	job.Command = []string{"true"}
	if job.MaxAttempts == 0 {
		job.MaxAttempts = 3
	}
	added, err := q.Add(job, start)
	if err != nil {
		t.Fatal(err)
	}
	return added.ID
}

func claim(t *testing.T, q *Queue, now time.Time) *Job {
	t.Helper()
	job, err := q.Claim(now, lease)
	if err != nil {
		t.Fatal(err)
	}
	return job
}

func finish(t *testing.T, q *Queue, job *Job, message string, now time.Time) Job {
	t.Helper()
	after, err := q.Finish(job.ID, job.Run, Result{Error: message}, now)
	if err != nil {
		t.Fatal(err)
	}
	return after
}

func get(t *testing.T, q *Queue, id int, now time.Time) Entry {
	t.Helper()
	e, err := q.Get(id, now)
	if err != nil {
		t.Fatal(err)
	}
	return e
}

func TestClaimOrder(t *testing.T) {
	q := newQueue()
	low := add(t, q, Job{Priority: -10})
	first := add(t, q, Job{})
	second := add(t, q, Job{})
	high := add(t, q, Job{Priority: 10})
	for i, want := range []int{high, first, second, low} {
		job := claim(t, q, start)
		if job == nil || job.ID != want {
			t.Fatalf("claim %d = %+v, want job %d", i+1, job, want)
		}
	}
	if job := claim(t, q, start); job != nil {
		t.Errorf("claimed %+v from a queue with nothing ready", job)
	}
}

func TestDelayedJobWaits(t *testing.T) {
	q := newQueue()
	id := add(t, q, Job{RunAt: start.Add(time.Minute)})
	if s := get(t, q, id, start).Status; s != Delayed {
		t.Errorf("status = %s, want delayed", s)
	}
	if job := claim(t, q, start.Add(59*time.Second)); job != nil {
		t.Error("claimed before its time")
	}
	if job := claim(t, q, start.Add(time.Minute)); job == nil {
		t.Error("not claimed at its time")
	}
}

func TestAfter(t *testing.T) {
	q := newQueue()
	a := add(t, q, Job{})
	b := add(t, q, Job{Priority: 10, After: []int{a}})
	if s := get(t, q, b, start).Status; s != Blocked {
		t.Errorf("status = %s, want blocked", s)
	}
	job := claim(t, q, start)
	if job.ID != a {
		t.Fatalf("claimed %d, want %d", job.ID, a)
	}
	if other := claim(t, q, start); other != nil {
		t.Fatalf("claimed %d while %d was running", other.ID, a)
	}
	finish(t, q, job, "", start)
	if job = claim(t, q, start); job == nil || job.ID != b {
		t.Fatalf("claimed %+v, want job %d", job, b)
	}
	if _, err := q.Add(Job{After: []int{99}}, start); !errors.Is(err, ErrNotFound) {
		t.Errorf("Add after an unknown job: %v", err)
	}
}

func TestFailuresBackOffThenDie(t *testing.T) {
	q := newQueue()
	id := add(t, q, Job{MaxAttempts: 3})
	now := start
	for _, wait := range []time.Duration{10 * time.Second, 20 * time.Second} {
		after := finish(t, q, claim(t, q, now), "exit status 1", now)
		if after.State != Waiting || !after.RunAt.Equal(now.Add(wait)) {
			t.Fatalf("after failure: %s until %s, want a wait of %s", after.State, after.RunAt, wait)
		}
		now = after.RunAt
	}
	after := finish(t, q, claim(t, q, now), "exit status 1", now)
	if after.State != Dead || after.Attempts != 3 || !after.FinishedAt.Equal(now) {
		t.Errorf("after the last attempt: %+v", after)
	}
	if err := q.Retry(id); err != nil {
		t.Fatal(err)
	}
	e := get(t, q, id, now)
	if e.Status != Ready || e.Attempts != 0 || e.Error != "" || !e.FinishedAt.IsZero() {
		t.Errorf("after retry: %+v", e)
	}
	if err := q.Retry(id); err == nil {
		t.Error("retried a waiting job")
	}
}

func TestExpiredLease(t *testing.T) {
	q := newQueue()
	id := add(t, q, Job{})
	old := claim(t, q, start)
	if job := claim(t, q, start.Add(lease)); job != nil {
		t.Fatal("claimed twice within the lease")
	}
	later := start.Add(lease + time.Second)
	job := claim(t, q, later)
	if job == nil || job.ID != id || job.Run != 2 {
		t.Fatalf("claim after the lease = %+v", job)
	}
	if _, err := q.Finish(old.ID, old.Run, Result{}, later); !errors.Is(err, ErrLostLease) {
		t.Errorf("result of the old run: %v", err)
	}
	if after := finish(t, q, job, "", later); after.State != Done {
		t.Errorf("state = %s, want done", after.State)
	}
}

func TestCancelIsSaved(t *testing.T) {
	store := newMemStore()
	q := New(store, policy)
	id := add(t, q, Job{})
	if err := q.Cancel(id, start); err != nil {
		t.Fatal(err)
	}

	reopened := New(store, policy)
	e := get(t, reopened, id, start)
	if e.State != Cancelled || !e.FinishedAt.Equal(start) {
		t.Errorf("after reopening: %s, finished %s", e.State, e.FinishedAt)
	}
	if job := claim(t, reopened, start); job != nil {
		t.Errorf("claimed cancelled job %d", job.ID)
	}
}

func TestCancelRefusesRunningJob(t *testing.T) {
	q := newQueue()
	id := add(t, q, Job{})
	claim(t, q, start)
	if err := q.Cancel(id, start); err == nil {
		t.Error("cancelled a running job")
	}
	if err := q.Cancel(99, start); !errors.Is(err, ErrNotFound) {
		t.Errorf("Cancel(99) = %v", err)
	}
}

func TestPurge(t *testing.T) {
	q := newQueue()
	done := add(t, q, Job{})
	finish(t, q, claim(t, q, start), "", start)
	dead := add(t, q, Job{MaxAttempts: 1})
	finish(t, q, claim(t, q, start), "exit status 1", start)
	recent := add(t, q, Job{})
	finish(t, q, claim(t, q, start), "", start.Add(time.Hour))
	waiting := add(t, q, Job{})

	purge := func(cutoff time.Time, withDead bool, want int) {
		t.Helper()
		if n, err := q.Purge(cutoff, withDead); err != nil || n != want {
			t.Fatalf("Purge = %d, %v, want %d", n, err, want)
		}
	}
	purge(start.Add(-time.Second), true, 0)
	purge(start, false, 1)
	if _, err := q.Get(done, start); !errors.Is(err, ErrNotFound) {
		t.Errorf("done job is still there: %v", err)
	}
	purge(start, true, 1)
	if _, err := q.Get(dead, start); !errors.Is(err, ErrNotFound) {
		t.Errorf("dead job is still there: %v", err)
	}
	get(t, q, recent, start)
	get(t, q, waiting, start)
	if id := add(t, q, Job{}); id != waiting+1 {
		t.Errorf("next id = %d, want %d", id, waiting+1)
	}
}
