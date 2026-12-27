package config

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

type entry struct {
	key   string
	value string
	line  int
}

type section struct {
	name    string
	file    string
	line    int
	entries []entry
}

func (s *section) dir() string {
	return filepath.Dir(s.file)
}

// parseFile splits a settings file into sections. The first section has no
// name and holds whatever stands above the first header.
func parseFile(path string) ([]*section, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()

	current := &section{file: path}
	sections := []*section{current}
	scanner := bufio.NewScanner(f)
	for n := 1; scanner.Scan(); n++ {
		line := strings.TrimSpace(scanner.Text())
		if line == "" || line[0] == '#' || line[0] == ';' {
			continue
		}
		if line[0] == '[' {
			name := strings.TrimSpace(strings.Trim(line, "[]"))
			if line[len(line)-1] != ']' || name == "" {
				return nil, fmt.Errorf("%s:%d: bad section header", path, n)
			}
			current = &section{name: name, file: path, line: n}
			sections = append(sections, current)
			continue
		}
		key, value, found := strings.Cut(line, "=")
		key, value = strings.TrimSpace(key), strings.TrimSpace(value)
		if !found || key == "" {
			return nil, fmt.Errorf("%s:%d: expected \"key = value\"", path, n)
		}
		if value == "" {
			return nil, fmt.Errorf("%s:%d: %s has no value", path, n, key)
		}
		if !repeatable[key] && current.has(key) {
			return nil, fmt.Errorf("%s:%d: %s is set twice", path, n, key)
		}
		current.entries = append(current.entries, entry{key, value, n})
	}
	if err := scanner.Err(); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	return sections, nil
}

var repeatable = map[string]bool{"path": true, "include": true}

func (s *section) has(key string) bool {
	for _, e := range s.entries {
		if e.key == key {
			return true
		}
	}
	return false
}
