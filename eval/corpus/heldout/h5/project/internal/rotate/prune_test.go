package rotate

import (
	"fmt"
	"reflect"
	"testing"
	"time"

	"example.com/logtidy/internal/archive"
	"example.com/logtidy/internal/config"
)

func TestExpired(t *testing.T) {
	now := time.Date(2026, 3, 10, 0, 0, 0, 0, time.UTC)
	var list []archive.Archive
	for i := 1; i <= 5; i++ {
		list = append(list, archive.Archive{
			Path: fmt.Sprint(i),
			Time: now.AddDate(0, 0, -i),
			Size: 100,
		})
	}
	cases := []struct {
		name  string
		group config.Group
		held  string
		want  []string
	}{
		{"no limits", config.Group{}, "", nil},
		{"keep", config.Group{Keep: 3}, "", []string{"4 keep", "5 keep"}},
		{"keep_for", config.Group{KeepFor: 72 * time.Hour}, "", []string{"4 keep_for", "5 keep_for"}},
		{"keep and keep_for", config.Group{Keep: 4, KeepFor: 48 * time.Hour}, "", []string{"3 keep_for", "4 keep_for", "5 keep_for"}},
		{"keep_total", config.Group{KeepTotal: 350}, "", []string{"5 keep_total", "4 keep_total"}},
		{"keep_total spares the newest", config.Group{KeepTotal: 50}, "", []string{"5 keep_total", "4 keep_total", "3 keep_total", "2 keep_total"}},
		{"held", config.Group{Keep: 3}, "5", []string{"4 keep"}},
		{"held is not counted", config.Group{Keep: 3}, "1", []string{"5 keep"}},
		{"held and keep_total", config.Group{KeepTotal: 400}, "2", nil},
	}
	for _, c := range cases {
		held := func(path string) bool { return path == c.held }
		var got []string
		for _, r := range expired(list, c.group, held, now) {
			got = append(got, r.Path+" "+r.reason)
		}
		if !reflect.DeepEqual(got, c.want) {
			t.Errorf("%s: got %v, want %v", c.name, got, c.want)
		}
	}
}
