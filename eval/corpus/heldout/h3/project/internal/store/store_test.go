package store

import (
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync"
	"testing"
	"time"

	"example.org/jobq/internal/backoff"
	"example.org/jobq/internal/queue"
)

func TestSaveAndLoad(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, "jobs.json")
	if data, err := Open(path).Load(); err != nil || data.NextID != 1 || len(data.Jobs) != 0 {
		t.Fatalf("missing file: %+v, %v", data, err)
	}
	at := time.Date(2024, 3, 1, 12, 0, 0, 0, time.UTC)
	want := &queue.Data{NextID: 8, Jobs: []queue.Job{{
		ID: 7, Command: []string{"cp", "a b", "c"}, Dir: "/srv", Priority: 10, State: queue.Dead,
		Attempts: 2, MaxAttempts: 2, Run: 3, After: []int{4}, AddedAt: at, FinishedAt: at,
		Error: "exit status 1", Output: "cp: no such file\n",
	}}}
	if err := Open(path).Save(want); err != nil {
		t.Fatal(err)
	}
	got, err := Open(path).Load()
	if err != nil || !reflect.DeepEqual(got, want) {
		t.Errorf("Load = %+v, %v, want %+v", got, err, want)
	}
	names, err := os.ReadDir(dir)
	if err != nil || len(names) != 1 {
		t.Errorf("files left behind: %v, %v", names, err)
	}
}

func TestLoadRefusesBadFiles(t *testing.T) {
	path := filepath.Join(t.TempDir(), "jobs.json")
	for text, want := range map[string]string{
		`{"version": 2}`: "version 2 is not supported",
		`{"version": 1`:  "unexpected end",
	} {
		if err := os.WriteFile(path, []byte(text), 0o600); err != nil {
			t.Fatal(err)
		}
		if _, err := Open(path).Load(); err == nil || !strings.Contains(err.Error(), want) {
			t.Errorf("Load of %s: %v, want %q", text, err, want)
		}
	}
}

func TestConcurrentAdds(t *testing.T) {
	path := filepath.Join(t.TempDir(), "new", "jobs.json")
	var wg sync.WaitGroup
	for range 8 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			q := queue.New(Open(path), backoff.Policy{})
			for range 10 {
				if _, err := q.Add(queue.Job{Command: []string{"true"}}, time.Now()); err != nil {
					t.Error(err)
				}
			}
		}()
	}
	wg.Wait()
	data, err := Open(path).Load()
	if err != nil {
		t.Fatal(err)
	}
	if len(data.Jobs) != 80 {
		t.Fatalf("%d jobs, want 80", len(data.Jobs))
	}
	for i, job := range data.Jobs {
		if job.ID != i+1 {
			t.Fatalf("job at position %d has id %d", i, job.ID)
		}
	}
}
