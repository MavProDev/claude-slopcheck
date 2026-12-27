// Package store keeps the queue's data in a JSON file.
package store

import (
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"

	"example.org/jobq/internal/queue"
)

const version = 1

type document struct {
	Version int `json:"version"`
	queue.Data
}

// File is a queue.Store in a single file.
type File struct {
	path string
}

func Open(path string) *File {
	return &File{path: path}
}

// Load reads the file. A file that does not exist is an empty queue.
func (f *File) Load() (*queue.Data, error) {
	raw, err := os.ReadFile(f.path)
	if errors.Is(err, fs.ErrNotExist) {
		return &queue.Data{NextID: 1}, nil
	}
	if err != nil {
		return nil, err
	}
	var doc document
	if err := json.Unmarshal(raw, &doc); err != nil {
		return nil, fmt.Errorf("%s: %w", f.path, err)
	}
	if doc.Version != version {
		return nil, fmt.Errorf("%s: version %d is not supported", f.path, doc.Version)
	}
	return &doc.Data, nil
}

// Save replaces the file in one step.
func (f *File) Save(data *queue.Data) error {
	raw, err := json.MarshalIndent(document{Version: version, Data: *data}, "", "  ")
	if err != nil {
		return err
	}
	tmp, err := os.CreateTemp(filepath.Dir(f.path), "jobs-*.tmp")
	if err != nil {
		return err
	}
	defer os.Remove(tmp.Name())
	_, err = tmp.Write(append(raw, '\n'))
	if err == nil {
		err = tmp.Sync()
	}
	if closeErr := tmp.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		return err
	}
	return os.Rename(tmp.Name(), f.path)
}
