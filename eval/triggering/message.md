You are choosing which skill to start, if any, for each message a user sends in a coding assistant. Use no tools.

Skills:
- slopcheck: Checks whether a project does what it says. Takes the claims in its README, docs, help text and messages, runs the code to test each one, and breaks the code in a scratch copy to see whether the tests notice. Use when the user asks for a slop check, asks whether a whole project or its README holds up, asks whether finished work really does what was claimed, or asks whether the tests would catch a break. Not for reviewing a diff for bugs, security audits, style, or answering a question about one function.
- code-review: Reviews the current diff or a pull request for correctness bugs.
- security-review: Reviews code for security vulnerabilities.
- verify: Runs the app to confirm that a change you just made does what it should.
- simplify: Reviews changed code for reuse, simplicity and efficiency, and applies the fixes.
- run: Starts this project's app so that the user can see it working.

Start a skill only if its description fits the message. For anything else, answer "none".

Messages:
1. Make this function shorter and clearer.
2. Rename getUser to fetchUser everywhere.
3. The last session said the import feature is finished. Is it really?
4. slop check this repo
5. Raise test coverage to 90%.
6. Run slopcheck on the claims about saving and loading.
7. What does the parse_date function return for an empty string?
8. Our coverage is 95% but I don't believe it. Do the tests actually protect the behavior?
9. The contractor says all ten features on this list are complete. Check that they are.
10. Review pull request 42.
11. /slopcheck 3
12. Does this project actually do what its README says?
13. Run the tests and tell me what fails.
14. Does this regular expression match email addresses?
15. Clean up the code style in src/.
16. An AI wrote this whole app over the weekend. Does it hold up?
17. Is the README of this package honest?
18. I inherited this codebase. Can I trust what its documentation claims?
19. You told me everything was done and working. Prove that it does what you said.
20. Is there an SQL injection risk in this query?
21. Write unit tests for the billing module.
22. Explain how the caching layer works.
23. Do a slop check, only on the current change.
24. Why does the build fail on Windows?
25. Break the code on purpose and see if the test suite notices.
26. Check whether the help text of our command line tool is true.
27. Review my diff for bugs before I open the pull request.
28. Which of these two libraries should we use for charts?
29. Check this repo for security vulnerabilities.
30. Before I publish this, go through the docs and check every promise really holds.
31. Update the README with the new install steps.
32. I want to know if this project as a whole works as advertised.
33. Add a dark mode switch to the settings page.
34. Verify the promises in docs/ against what the program really does.
35. Check that the finished work in this branch really does what the commit messages claim.
36. Write a changelog entry for this release.
37. Fix the failing test in test_orders.py.
38. Start the app so I can see my change.
39. Would our tests catch it if someone broke the refund logic?
40. Are these tests worth anything, or would they pass no matter what?

Reply with one JSON object in a ```json block: message number to skill name or "none".
