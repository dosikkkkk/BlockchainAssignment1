# PROMPTS.md — use of AI tools

**Tool used:** Claude (Anthropic), in the claude.ai chat interface, December 20-21, 2026.
**Language of the chat:** Russian (the student's messages are summarised here in English).

I used an AI tool for most of this assignment. Below is what I asked and what I received.

| # | What I asked | What I got | What I did with it |
|---|--------------|------------|--------------------|
| 1 | I uploaded the assignment PDF and asked Claude to do the assignment and to give me full instructions. | A complete Python project: `mysha256/sha256.py` (SHA-256 written by hand), `bc/merkle.py`, `bc/block.py`, `bc/storage.py`, `bc/verify.py`, `main.py` (console client), `demo_avalanche.py`, unit tests in `tests/`, a README and a zip archive; plus step-by-step instructions. | Unpacked it, ran the tests, ran the program. |
| 2 | I asked how to create and fill the Git repository, including uploading files through the GitHub web page, and how to run the program (I did not know how to use the terminal). | Instructions for Git, GitHub upload and for running Python commands on Windows. | Created the repository, created the branch `assignment-1`, uploaded the files, ran the commands. |
| 3 | I showed screenshots where two clients mined the same block number. | An explanation of the problem and a fixed `main.py`: the file is re-read after the command is typed. | Replaced `main.py` (commit `c163fb2`), repeated the demo. |
| 4 | I asked for the report in English and gave the last commit hash. | A PDF report with my screenshots, code snippets and explanations. | Checked and submitted it. |
| 5 | I asked to add what was missing in the report (contribution statement, contribution table, "Written by" and "Use of tools", PROMPTS.md, draft, interface line, honest explanation of the history). | This file, `report/draft.md`, the `interface:` field in the menu header and the updated report. | Added them to the repository. |

## Who wrote what
- **Claude wrote:** all source code, the tests, the README and the text of the report (including code explanations).
- **I did:** created the GitHub repository and the branch, uploaded the files (web interface), ran the unit tests and the program in two windows, tested the tampering scenario by editing `chain.json`, took the screenshots, reported the duplicate block number problem, put my name in `AUTHOR`, and submitted the work.
- **Other people:** nobody else.

## Not used
No other tools or people. No cryptographic library was used by the code (SHA-256 is written by hand in `mysha256/sha256.py`; `hashlib` was only used by Claude in its own sandbox to cross-check results and is not in the repository).

## Assignment 2

**Tool used:** Claude (Anthropic), claude.ai chat, December 27, 2026.

| # | What I asked | What I got |
|---|--------------|------------|
| 1 | I uploaded the Assignment 2 PDF, asked Claude to do it, and gave the link to my repository. | The Assignment 2 code (`myrsa/`, `mysignature/`, `bc/`, `main.py`, demo, experiment and attack scripts), tests, README and a draft of the report. |

**Claude wrote:** the code, tests, README and report draft listed above. Claude also ran the tests, the demonstration scenario and the attacks in its own sandbox.
