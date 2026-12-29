package cli

const helpText = `logtidy rotates, compresses and prunes log files.

Usage:
  logtidy run     [-config FILE] [-force]
  logtidy status  [-config FILE]
  logtidy hold    [-config FILE] ARCHIVE...
  logtidy release [-config FILE] ARCHIVE...
  logtidy help

run      Rotates every log that is due, then compresses and prunes archives.
         With -force, logs that are not due are rotated too, unless empty.
         If one log fails, the others are still handled.
status   Shows each log with its size, the time since which its age is
         counted (UTC), and its archives, newest first.
hold     Protects archives from removal. Name them by path, as status prints
         them. If one of the names is wrong, none of the archives is held.
release  Ends the protection. The next run may remove the archives.

The settings are read from /etc/logtidy.conf unless -config is given.

Exit status: 0 if all went well, 1 if something failed, 2 for a mistake in
the command line or the settings.
`
