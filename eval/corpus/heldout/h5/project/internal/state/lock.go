package state

import (
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"syscall"
)

// ErrBusy means that the lock could not be had.
var ErrBusy = errors.New("another logtidy is running")

// Lock takes the lock that belongs to a state file and returns the function
// that gives it back.
func Lock(statePath string) (func(), error) {
	path := statePath + ".lock"
	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		return nil, err
	}
	f, err := os.OpenFile(path, os.O_CREATE|os.O_RDWR, 0o644)
	if err != nil {
		return nil, err
	}
	if err := syscall.Flock(int(f.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); err != nil {
		f.Close()
		return nil, fmt.Errorf("%w (%s: %v)", ErrBusy, path, err)
	}
	return func() { f.Close() }, nil
}
