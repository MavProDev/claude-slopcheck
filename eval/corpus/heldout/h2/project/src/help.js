const GENERAL = `Usage: quire <command> [options]

Commands:
  build [folder]        write the site
  check [folder]        report links that lead nowhere
  list [folder]         show the address and title of every note
  new <title> [folder]  start a note
  clean [folder]        remove what quire wrote to the output folder
  help [command]        show this text, or more about one command

The folder is the current one unless you name another.

Options:
  -h, --help            show help
  -v, --version         show the version`;

const COMMANDS = {
  build: `Usage: quire build [folder] [options]

Writes one page for each note, an index, a style sheet, redirects for old
addresses and a copy of every other file. Files that are already up to date
are left alone, and files of an earlier build that no longer belong to the
site are removed. Links that lead nowhere are listed as warnings.

Options:
  --out DIR   write the site to DIR, relative to the current folder
  --drafts    include notes marked "draft: true"
  --force     write every file again
  --quiet     leave out the summary; warnings are still shown`,

  check: `Usage: quire check [folder] [options]

Lists every link to a note that does not exist and exits with 1 if there is
one. Writes nothing.

Options:
  --drafts    include notes marked "draft: true"`,

  list: `Usage: quire list [folder] [options]

Shows the address and title of every note, in the order of their paths.

Options:
  --drafts    include notes marked "draft: true"`,

  new: `Usage: quire new <title> [folder] [options]

Starts a note with a title, a fresh id and today's date, and shows its path.
The file is named after the title. An existing file is never replaced.

Options:
  --in DIR    put the note in this folder below the notes folder
  --draft     mark the note as a draft`,

  clean: `Usage: quire clean [folder] [options]

Removes the files that quire wrote to the output folder. Other files there
stay, and so does the address book in the notes folder.

Options:
  --out DIR   the folder the site was written to`,
};

/** The help for a command, or the general help. Undefined if there is none. */
export function helpText(command) {
  if (command === undefined) return GENERAL;
  return Object.hasOwn(COMMANDS, command) ? COMMANDS[command] : undefined;
}
