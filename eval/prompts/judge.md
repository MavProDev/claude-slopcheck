Folder: {folder}

It holds `project/`, `key.json` (planted defects, and decoys that are correct code) and `findings.json` (a shuffled list). For every finding, decide one label:

- a defect id from the key, if the finding describes that same problem, not just the same place (a list of ids if one finding clearly describes several);
- "real", if it describes another problem that you checked in the code and that a user could really hit, or a documented promise that is really broken;
- "style", if it is about taste, structure, naming, missing features or missing tests in general, and makes no wrong statement;
- "false", if what it says is wrong, or it calls a decoy a problem.

A finding that says a specific test cannot catch a mistake is "real" when that is true. Reply only with one ```json block: an object from finding number to {{"label": "..." or [ids], "why": "one short sentence"}}.
