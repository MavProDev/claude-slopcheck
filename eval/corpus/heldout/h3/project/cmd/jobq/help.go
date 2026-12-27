package main

import (
	"embed"
	"fmt"
)

//go:embed help/*.txt
var helpTexts embed.FS

func (a *app) help(args []string) error {
	topic := "overview"
	if len(args) > 0 {
		topic = args[0]
	}
	text, err := helpTexts.ReadFile("help/" + topic + ".txt")
	if err != nil {
		return usagef("no help for %q", topic)
	}
	fmt.Fprintf(a.stdout, "%s", text)
	return nil
}
