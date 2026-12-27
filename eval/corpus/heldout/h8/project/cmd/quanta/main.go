// Command quanta parses, converts, adds and rounds amounts with units.
package main

import (
	"os"

	"example.com/quanta/cli"
)

func main() {
	os.Exit(cli.Run(os.Args[1:], os.Stdin, os.Stdout, os.Stderr))
}
