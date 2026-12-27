package worker

import (
	"bytes"
	"context"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"example.org/jobq/internal/backoff"
	"example.org/jobq/internal/queue"
	"example.org/jobq/internal/store"
)

func sh(script string) *queue.Job {
	return &queue.Job{ID: 7, Attempts: 2, Command: []string{"sh", "-c", script}}
}

func TestExecute(t *testing.T) {
	job := sh(`echo "$JOBQ_ID $JOBQ_ATTEMPT"; pwd; echo oops >&2; exit 3`)
	job.Dir = "/"
	got := execute(context.Background(), job, time.Minute)
	if got.Error != "exit status 3" || got.Output != "7 2\n/\noops\n" {
		t.Errorf("execute = %+v", got)
	}
	got = execute(context.Background(), &queue.Job{Command: []string{"/no/such/program"}}, time.Minute)
	if !strings.Contains(got.Error, "no such file") {
		t.Errorf("missing program: %+v", got)
	}
}

func TestExecuteLimitsOutput(t *testing.T) {
	got := execute(context.Background(), sh("yes | head -c 10000"), time.Minute)
	if got.Error != "" || len(got.Output) != maxOutput {
		t.Errorf("error %q, %d bytes of output, want %d", got.Error, len(got.Output), maxOutput)
	}
}

func TestExecuteTimeout(t *testing.T) {
	began := time.Now()
	got := execute(context.Background(), sh("echo begun; sleep 30 & sleep 30"), 300*time.Millisecond)
	if got.Error != "timed out after 300ms" || got.Output != "begun\n" {
		t.Errorf("execute = %+v", got)
	}
	if took := time.Since(began); took > pipeGrace {
		t.Errorf("took %s", took)
	}
}

func TestStopFinishesCurrentJob(t *testing.T) {
	q := queue.New(store.Open(filepath.Join(t.TempDir(), "jobs.json")), backoff.Policy{Base: time.Second, Max: time.Second})
	for range 2 {
		job := queue.Job{Command: []string{"sleep", "0.5"}, MaxAttempts: 1}
		if _, err := q.Add(job, time.Now()); err != nil {
			t.Fatal(err)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer cancel()
	var log bytes.Buffer
	w := Worker{Queue: q, Timeout: time.Minute, Poll: time.Second, Now: time.Now, Log: &log}
	if err := w.Run(ctx); err != nil {
		t.Fatal(err)
	}
	if log.String() != "job 1: done\n" {
		t.Errorf("log = %q", log.String())
	}
	if e, err := q.Get(2, time.Now()); err != nil || e.State != queue.Waiting {
		t.Errorf("second job: %+v, %v", e, err)
	}
}
