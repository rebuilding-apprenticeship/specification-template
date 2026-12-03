# Spec: <short imperative title>

**Author:** <name>   **Date:** <date>   **Status:** draft
**Estimated size:** <hours/days for a competent engineer>

<!-- Every section stays. Short is fine. If one doesn't apply, write "None, because …". -->

## 1. Goal

<!-- One or two sentences: what will be true when this is done that is not true now, and for whom.
An outcome, not a list of tasks. -->

## 2. Context

<!-- What the implementer needs to know that is not obvious from the code: why now, related
systems, prior decisions, relevant files. Links rather than paste. -->

## 3. Non-goals

<!-- What this change deliberately does not do, including tempting adjacent work. Each one should be
something a reasonable implementer might otherwise do. A list. -->

## 4. Constraints

<!-- Hard limits, each with a number or a yes/no test. One bullet per constraint, and end each with
"Check: <how it could fail>", e.g.
- Performance: p99 < 50 ms for GET /x with 200,000 accounts on a laptop. Check: acceptance/test_x.py::test_p99
Cover performance, security and privacy, compatibility, operational, code. -->

## 5. Interfaces

<!-- The exact externally visible shape: endpoints, request/response schemas, function signatures,
events, schema changes, CLI flags, error codes. Precise enough to write a client against now. -->

## 6. Acceptance criteria

<!-- Numbered, testable statements. Each is an executable test (name the file and test) or a precise
manual check with the expected result. Include unhappy paths: invalid input, wrong caller,
concurrency, failure mid-way, retry. -->

## 7. Verification plan

<!-- Beyond the acceptance criteria: which levels of test, the breaking cases, what to watch after
deploy, how to roll back. -->

## 8. Open questions

<!-- What you don't know yet, who can answer, and the default you will assume if they don't answer
in time. One bullet per question, each with "Default: …". Or "None, because …". -->

## Questions for the ticket's author

<!-- The three questions you would have asked, most important first, each with the default you chose
in this spec. -->

| # | Question | Default I chose (and where it is in the spec) |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
