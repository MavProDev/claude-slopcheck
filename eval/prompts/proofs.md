Folder: {folder}

It holds `project/` and `proofs.json`. Each entry has a finding, the command offered as its proof, the output it was said to give ("stated"), and what the command really printed ("output"). For every entry decide "shows":

- true, if the command runs the project's own code or its tests, and the output shows the problem that the finding states;
- false, if it only prints or searches the source text, prints text that would appear either way, shows some other problem, or if the finding itself is wrong.

A proof that a test is weak has to show two things: that the code was really broken, and that the tests still passed. Check the code before you decide, but don't change anything in the folder.

Reply only with one ```json block: an object from entry number to {{"shows": true or false, "why": "one short sentence"}}.
