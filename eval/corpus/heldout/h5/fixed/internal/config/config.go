// Package config loads the settings file and the files it includes.
package config

import (
	"fmt"
	"path/filepath"
	"strconv"
	"time"

	"example.com/logtidy/internal/units"
)

const (
	ModeRename = "rename"
	ModeCopy   = "copy"
)

// Group is a set of logs that share the same settings.
type Group struct {
	Name          string
	Paths         []string
	ArchiveDir    string
	Mode          string
	MaxSize       int64
	Every         time.Duration
	Compress      bool
	CompressDelay int
	Keep          int
	KeepFor       time.Duration
	KeepTotal     int64
}

// Config is everything read from the settings file and its includes.
type Config struct {
	StatePath string
	Groups    []Group
}

// Load reads the settings file at path. All paths in the result are absolute.
func Load(path string) (*Config, error) {
	path, err := filepath.Abs(path)
	if err != nil {
		return nil, err
	}
	sections, err := parseFile(path)
	if err != nil {
		return nil, err
	}
	top, sections := sections[0], sections[1:]
	cfg := &Config{StatePath: filepath.Join(top.dir(), "logtidy.state.json")}
	for _, e := range top.entries {
		switch e.key {
		case "state":
			cfg.StatePath = resolve(top.dir(), e.value)
		case "include":
			included, err := loadIncludes(resolve(top.dir(), e.value))
			if err != nil {
				return nil, fmt.Errorf("%s:%d: %w", path, e.line, err)
			}
			sections = append(sections, included...)
		default:
			return nil, fmt.Errorf("%s:%d: %s must be inside a section", path, e.line, e.key)
		}
	}

	defaults := &section{file: path}
	var groups []*section
	seen := map[string]bool{}
	for _, s := range sections {
		if seen[s.name] {
			return nil, fmt.Errorf("%s:%d: section [%s] appears twice", s.file, s.line, s.name)
		}
		seen[s.name] = true
		if s.name != "defaults" {
			groups = append(groups, s)
			continue
		}
		if s.has("path") {
			return nil, fmt.Errorf("%s:%d: path cannot be set in [defaults]", s.file, s.line)
		}
		defaults = s
	}
	for _, s := range groups {
		g, err := buildGroup(s, defaults)
		if err != nil {
			return nil, err
		}
		cfg.Groups = append(cfg.Groups, g)
	}
	return cfg, nil
}

func loadIncludes(pattern string) ([]*section, error) {
	files, err := filepath.Glob(pattern)
	if err != nil {
		return nil, fmt.Errorf("include %s: %w", pattern, err)
	}
	var all []*section
	for _, file := range files {
		sections, err := parseFile(file)
		if err != nil {
			return nil, err
		}
		if top := sections[0]; len(top.entries) > 0 {
			e := top.entries[0]
			return nil, fmt.Errorf("%s:%d: %s must be inside a section", file, e.line, e.key)
		}
		all = append(all, sections[1:]...)
	}
	return all, nil
}

func buildGroup(s, defaults *section) (Group, error) {
	g := Group{Name: s.name, Mode: ModeRename, Compress: true, CompressDelay: 1}
	if err := g.apply(defaults); err != nil {
		return g, err
	}
	if g.ArchiveDir != "" {
		g.ArchiveDir = resolve(defaults.dir(), g.ArchiveDir)
	}
	if err := g.apply(s); err != nil {
		return g, err
	}
	for i, p := range g.Paths {
		g.Paths[i] = resolve(s.dir(), p)
	}
	if g.ArchiveDir != "" {
		g.ArchiveDir = resolve(s.dir(), g.ArchiveDir)
	}
	if len(g.Paths) == 0 {
		return g, fmt.Errorf("%s:%d: [%s] has no path", s.file, s.line, s.name)
	}
	if g.MaxSize == 0 && g.Every == 0 {
		return g, fmt.Errorf("%s:%d: [%s] needs max_size or every", s.file, s.line, s.name)
	}
	return g, nil
}

// apply sets every entry of a section on the group.
func (g *Group) apply(s *section) error {
	for _, e := range s.entries {
		if err := g.set(e.key, e.value); err != nil {
			return fmt.Errorf("%s:%d: %s: %w", s.file, e.line, e.key, err)
		}
	}
	return nil
}

func (g *Group) set(key, value string) (err error) {
	switch key {
	case "path":
		if _, err := filepath.Match(value, ""); err != nil {
			return err
		}
		g.Paths = append(g.Paths, value)
	case "archive_dir":
		g.ArchiveDir = value
	case "mode":
		if value != ModeRename && value != ModeCopy {
			return fmt.Errorf("%q is neither rename nor copy", value)
		}
		g.Mode = value
	case "max_size":
		g.MaxSize, err = units.ParseSize(value)
	case "every":
		g.Every, err = units.ParseAge(value)
	case "compress":
		g.Compress, err = parseBool(value)
	case "compress_delay":
		g.CompressDelay, err = parseCount(value)
	case "keep":
		g.Keep, err = parseCount(value)
	case "keep_for":
		g.KeepFor, err = units.ParseAge(value)
	case "keep_total":
		g.KeepTotal, err = units.ParseSize(value)
	default:
		return fmt.Errorf("unknown setting")
	}
	return err
}

func parseBool(value string) (bool, error) {
	if value != "yes" && value != "no" {
		return false, fmt.Errorf("%q is neither yes nor no", value)
	}
	return value == "yes", nil
}

func parseCount(value string) (int, error) {
	n, err := strconv.Atoi(value)
	if err != nil || n < 0 {
		return 0, fmt.Errorf("%q is not a whole number", value)
	}
	return n, nil
}

func resolve(dir, path string) string {
	if filepath.IsAbs(path) {
		return filepath.Clean(path)
	}
	return filepath.Join(dir, path)
}
