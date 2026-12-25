# A2 — Defects in AI-written code, and what makes a finding trustworthy

Fetched 2026-12-24. Read as abstracts, except E8, where the paper's text was searched. Quotes are verbatim.

| ID | Quote | Source |
|---|---|---|
| E1 | 333 bugs, ten patterns: "Misinterpretations, Syntax Error, Silly Mistake, Prompt-biased code, Missing Corner Case, Wrong Input Type, Hallucinated Object, Wrong Attribute, Incomplete Generation, and Non-Prompted Consideration" | https://arxiv.org/abs/2403.08937 |
| E2 | "the average percentage of hallucinated packages is at least 5.2% for commercial models and 21.7% for open-source models" (2024 models) | https://arxiv.org/abs/2406.10279 |
| E3 | Buggy code in the prompt "significantly increases 'misguided tests' that assert incorrect behavior while simultaneously suppressing the generation of effective, bug-finding tests". Replacing the code with "an LLM-generated specification docstring" instead "effectively reduces misguided tests" | https://arxiv.org/abs/2607.22883 |
| E4 | "Across 145 pull requests from SciPy, Qiskit, and pandas, 8%-17% of the generated tests are fault-enforcing, while only 2.4%-4.8% reveal faults" | https://arxiv.org/abs/2610.11835 |
| E5 | Agents "cleared the warning and kept the bug in 22.5-75.0% of cases" (synthetic traps with a swallowed exception); "A passing build does not test the documented error path" | https://arxiv.org/abs/2612.02421 |
| E6 | "an LLM agent with access to unit tests may delete failing tests rather than fix the underlying bug" (the paper's example; it measures cheating on tasks made impossible on purpose) | https://arxiv.org/abs/2510.20270 |
| E7 | "LLMs struggle to self-correct their responses without external feedback, and at times, their performance even degrades after self-correction" (reasoning tasks, 2023) | https://arxiv.org/abs/2310.01798 |
| E8 | "bugs reproduced end-to-end were judged real 82% of the time, those reproduced only in a unit test 4 of 18" (100 sampled bugs in one study, rated by one of its authors) | https://arxiv.org/html/2611.15596v1, RQ3 |
| E9 | A few targeted mutants instead of many: Meta's system "generates relatively few mutants" and focuses on "currently undetected faults that are specific to an issue of concern" | https://arxiv.org/abs/2501.12862 |
| E10 | Existing review agents together "can solve only around 40%" of a benchmark built from human reviews | https://arxiv.org/abs/2603.23448 |

## Run here on 2026-12-24

| ID | Result |
|---|---|
| X1 | mypy 2.3.1 and tsc 6.0.3 each caught both invented calls in a four-call sample, with exit codes 1 and 2 |
| X1b | With default settings, mypy passed an invented call inside an unannotated function, and tsc passed one on an `any` value (both exit 0). A clean type check isn't proof |
| X2 | `npm ls` exits 0 for a package whose called function doesn't exist; running the code raises TypeError |
| X3 | A test asserting "is not None" passed on the right code and on two deliberately broken versions. A test with real values passed on the right code and failed on both |

QuixBugs (40 one-line-defect programs, MIT licence text checked) was considered as an external benchmark. It is a set
of classic algorithms, public since 2017, so models may have memorised it, and it has no project claims to check.
