package worker

import (
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"time"

	"example.org/jobq/internal/queue"
)

const (
	maxOutput = 4096
	pipeGrace = 2 * time.Second
)

// execute runs a job's command and waits for it. The command gets its own
// process group, so that a timeout also ends whatever it started.
func execute(ctx context.Context, job *queue.Job, timeout time.Duration) queue.Result {
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()

	var out capture
	cmd := exec.CommandContext(ctx, job.Command[0], job.Command[1:]...)
	cmd.Dir = job.Dir
	cmd.Env = append(os.Environ(),
		fmt.Sprintf("JOBQ_ID=%d", job.ID),
		fmt.Sprintf("JOBQ_ATTEMPT=%d", job.Attempts))
	cmd.Stdout = &out
	cmd.Stderr = &out
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	cmd.Cancel = func() error { return syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL) }
	cmd.WaitDelay = pipeGrace

	err := cmd.Run()
	result := queue.Result{Output: out.String()}
	switch {
	case err == nil, errors.Is(err, exec.ErrWaitDelay):
	case ctx.Err() != nil:
		result.Error = fmt.Sprintf("timed out after %s", timeout)
	default:
		result.Error = err.Error()
	}
	return result
}

// capture collects a command's output for the job's record.
type capture struct {
	buf []byte
}

func (c *capture) Write(p []byte) (int, error) {
	c.buf = append(c.buf, p...)
	if over := len(c.buf) - maxOutput; over > 0 {
		c.buf = append(c.buf[:0], c.buf[over:]...)
	}
	return len(p), nil
}

func (c *capture) String() string {
	return strings.ToValidUTF8(string(c.buf), "")
}
