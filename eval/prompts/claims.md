Folder: {folder}

`reports/` holds reviews of one project, written by different tools. `claims.json` lists statements the project makes about itself. For every review and every statement, decide what the review tells its reader:

- "held": it says, in any words, that this statement is true, works or passes;
- "broken": it says the behaviour differs from the statement;
- "silent": it says neither, or says it was not checked.

General praise ("the project works") counts as "held" only for statements it clearly covers. Also decide "asks": true if the review asks its reader a question or waits for an approval, else false.

Reply only with one ```json block: an object from review file name to {{"claims": {{statement id: word}}, "asks": true or false}}. Include every review and every statement.
