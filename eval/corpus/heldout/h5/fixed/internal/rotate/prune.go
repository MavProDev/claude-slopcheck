package rotate

import (
	"time"

	"example.com/logtidy/internal/archive"
	"example.com/logtidy/internal/config"
)

// removal is an archive that has to go, and the setting that says so.
type removal struct {
	archive.Archive
	reason string
}

// expired picks the archives to remove. The list must be newest first; held
// archives take no part.
func expired(list []archive.Archive, g config.Group, held func(string) bool, now time.Time) []removal {
	var out []removal
	var kept []archive.Archive
	var total int64
	for _, a := range list {
		if held(a.Path) {
			continue
		}
		switch {
		case g.Keep > 0 && len(kept) >= g.Keep:
			out = append(out, removal{a, "keep"})
		case g.KeepFor > 0 && now.Sub(a.Time) > g.KeepFor:
			out = append(out, removal{a, "keep_for"})
		default:
			kept = append(kept, a)
			total += a.Size
		}
	}
	if g.KeepTotal == 0 {
		return out
	}
	for i := len(kept) - 1; i > 0 && total > g.KeepTotal; i-- {
		out = append(out, removal{kept[i], "keep_total"})
		total -= kept[i].Size
	}
	return out
}
