// Command logtidy rotates, compresses and prunes log files.
package main

import (
	"os"
	"time"

	"example.com/logtidy/internal/cli"
)

func main() {
	os.Exit(cli.Run(os.Args[1:], os.Stdout, os.Stderr, time.Now()))
}
