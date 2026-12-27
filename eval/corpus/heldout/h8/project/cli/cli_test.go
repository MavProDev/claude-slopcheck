package cli

import (
	"errors"
	"os"
	"regexp"
	"strings"
	"testing"
)

func quanta(stdin string, args ...string) (code int, stdout, stderr string) {
	var out, errs strings.Builder
	code = Run(args, strings.NewReader(stdin), &out, &errs)
	return code, out.String(), errs.String()
}

var word = regexp.MustCompile(`"[^"]*"|\S+`)

// TestDocs runs every console example in the documents.
func TestDocs(t *testing.T) {
	t.Chdir("..")
	for file, count := range map[string]int{"README.md": 6, "docs/syntax.md": 3, "docs/rounding.md": 9} {
		text, err := os.ReadFile(file)
		if err != nil {
			t.Fatal(err)
		}
		ran := 0
		for _, block := range strings.Split(string(text), "```console\n")[1:] {
			block, _, _ = strings.Cut(block, "```")
			for _, example := range strings.Split(block, "$ quanta ")[1:] {
				line, want, _ := strings.Cut(example, "\n")
				args := word.FindAllString(line, -1)
				for i := range args {
					args[i] = strings.Trim(args[i], `"`)
				}
				_, stdout, stderr := quanta("", args...)
				if got := stdout + stderr; got != want {
					t.Errorf("%s: quanta %s\ngot  %s\nwant %s", file, line, got, want)
				}
				ran++
			}
		}
		if ran != count {
			t.Errorf("%s: ran %d examples, want %d", file, ran, count)
		}
	}
}

func TestOutput(t *testing.T) {
	for _, c := range []struct{ args, stdin, want string }{
		{"convert|1/3 h|min|--places=2|--fixed", "", "20.00 min\n"},
		{"convert|--places|1|-1.25 m|m", "", "-1.3 m\n"},
		{"convert|--|-1 m|cm", "", "-100 cm\n"},
		{"add|1 m|2 m|30 cm", "", "3.3 m\n"},
		{"round|1 m|1/3 m|--mode|floor|--places|2", "", "1 m\n"},
		{"round|2/3 m|1/3 m|--mode|floor|--places|2", "", "0.67 m\n"},
		{"break|1.5 h|h, min", "", "1 h 30 min\n"},
		{"sum", "\ufeff1 km\r\n\r\n500 m # walk\r\n# rest\r\n2 lb\r\n", "1.5 km\n2 lb\n"},
		{"sum|-|--in|m", "1 km\n1 m", "1001 m\n"},
	} {
		code, stdout, stderr := quanta(c.stdin, strings.Split(c.args, "|")...)
		if code != 0 || stdout != c.want || stderr != "" {
			t.Errorf("%s: exit %d, %q, %q, want %q", c.args, code, stdout, stderr, c.want)
		}
	}
}

func TestErrors(t *testing.T) {
	for _, c := range []struct {
		args, stdin string
		code        int
		want        string
	}{
		{"convert|1 m|kg", "", 1, "m is a length, kg is a weight"},
		{"convert|1 m|foo", "", 1, `unknown unit "foo"`},
		{"add|1 m|1 s", "", 1, "different kinds"},
		{"add|1 m|1 m|--in|s", "", 1, "different kinds"},
		{"round|1 m|0 m", "", 1, "more than zero"},
		{"sum", "1 m\n\nfoo\n", 1, "line 3:"},
		{"sum", "# nothing\n", 1, "no amounts"},
		{"sum|--in|m", "1 m\n1 kg\n", 1, "different kinds"},
		{"sum|missing.txt", "", 1, "missing.txt"},
		{"units|speed", "", 2, "wrong number of arguments"},
		{"fly", "", 2, "unknown command"},
		{"help|fly", "", 2, "unknown command"},
		{"convert|1 m", "", 2, "wrong number of arguments"},
		{"convert|1 m|m|-X", "", 2, "no option -X"},
		{"sum", "1 m\n#" + strings.Repeat("x", 1<<17), 1, "too long"},
		{"convert|1 m|m|m", "", 2, "wrong number of arguments"},
		{"units|--fixed", "", 2, "no option --fixed"},
		{"convert|1 m|m|--places|31", "", 2, "from 0 to 30"},
		{"convert|1 m|m|--places|-1", "", 2, "from 0 to 30"},
		{"convert|1 m|m|--places", "", 2, "needs a value"},
		{"convert|1 m|m|--fixed=yes", "", 2, "takes no value"},
		{"convert|1 m|m|--mode|up", "", 2, "unknown mode"},
		{"add|1 m|1 m|--in|foo", "", 2, "unknown unit"},
	} {
		code, stdout, stderr := quanta(c.stdin, strings.Split(c.args, "|")...)
		if code != c.code || stdout != "" || !strings.Contains(stderr, c.want) {
			t.Errorf("%s: exit %d, %q, %q, want %d, %q", c.args, code, stdout, stderr, c.code, c.want)
		}
	}
	if code, _, _ := quanta(""); code != 2 {
		t.Errorf("no command: exit %d", code)
	}
}

func TestHelp(t *testing.T) {
	_, overview, _ := quanta("", "help")
	for _, c := range commands {
		if !strings.Contains(overview, c.usage) || !strings.Contains(overview, c.summary) {
			t.Errorf("overview lacks %s", c.name)
		}
		code, page, _ := quanta("", "help", c.name)
		if code != 0 || !strings.Contains(page, "Usage: quanta "+c.usage+"\n") {
			t.Errorf("help %s: exit %d, %s", c.name, code, page)
		}
		for option, text := range optionHelp {
			listed := strings.Contains(page, "  "+text+"\n")
			code, _, stderr := quanta("", c.name, option)
			accepted := code != 2 || !strings.Contains(stderr, "has no option")
			if listed != accepted {
				t.Errorf("%s %s: listed %t, accepted %t", c.name, option, listed, accepted)
			}
		}
		if _, same, _ := quanta("", c.name, "--help"); same != page {
			t.Errorf("%s --help differs from help %s", c.name, c.name)
		}
	}
}

func TestUnits(t *testing.T) {
	_, all, _ := quanta("", "units")
	if n := strings.Count(all, "\n"); n != 36 {
		t.Errorf("%d units listed", n)
	}
	if tidy := regexp.MustCompile(` +`).ReplaceAllString(all, " "); !strings.Contains(tidy, "\nmin minute 60 s mins, minutes\n") {
		t.Errorf("no line for minutes in %s", all)
	}
}

type brokenWriter struct{}

func (brokenWriter) Write([]byte) (int, error) { return 0, errors.New("disk full") }

func TestFailedOutput(t *testing.T) {
	var errs strings.Builder
	code := Run([]string{"convert", "1 m", "cm"}, strings.NewReader(""), brokenWriter{}, &errs)
	if code != 1 || !strings.Contains(errs.String(), "disk full") {
		t.Errorf("exit %d, %q", code, errs.String())
	}
}
