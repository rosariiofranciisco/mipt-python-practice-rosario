# PROMPTS.md: AI usage documentation

This file documents how AI was used in this repository. The section below covers
the **Durak tournament bot** (`tempo_bot.py` and its test tools).

> **TODO (author):** add a second section for the main card game, with its own tools,
> prompts, failures and AI share. Only the Durak bot is described here.

---

## 1. Tools

| Tool | Used for |
|------|----------|
| Claude (Anthropic, chat interface with a code sandbox) | Reading the course engine, probing its behaviour, designing and writing the bot, the arena and the tests, and guiding the Git/GitHub steps |

No other assistants (Copilot, ChatGPT, Cursor, local models) were used for the Durak bot.
The bot itself does not call any external API; it is a pure algorithmic bot.

---

## 2. Successful prompts

**1. Give the whole repository and ask to study it first**
> *(uploaded the course repo as a ZIP)* "Read the README, study the files and let's start development."

Why it worked: the first attempt (a bare GitHub link, see failed prompts) gave the AI nothing
to read. With the real files it read `game.py`, `runner.py` and the example bots, and
**tested the engine instead of trusting the README**. That produced the most useful findings:
`on_opponent_move` is never called, the real `on_game_start` signature has two arguments,
partial defence is accepted although the README forbids it, a mixed-rank six-card opening is
legal, and about 1% of games never finish (both hands empty at once).

**2. Ask for collaboration and a concrete deliverable**
> "I only have the Durak bot left and I want us to do it together."

Why it worked: it fixed the scope (one bot file, loadable by the official runner) and let the
AI work in small verified steps: probe the engine, build baseline opponents, then build the bot.
The result was measured against opponents at every step, not just written once.

**3. Short "continue" prompts after a verified checkpoint**
> "Continue."

Why it worked: each checkpoint ended with measured results and a list of next steps, so a
one-word prompt was enough. The AI used it to validate a tuning change on fresh random seeds,
run a legality audit, and test the bot through the official runner.

**4. Pasting the exact terminal output**
> *(pasted the PowerShell error from `copy /Y ...` and later the `Select-String` output)*

Why it worked: the AI could see the real cause immediately (the command was Command Prompt
syntax, and `Select-String` is case-insensitive so `_DRAW` matched `_draw_after_round`)
instead of guessing.

**5. Asking for step-by-step Git and test instructions for the actual environment**
> "Guide me how to test the bot and upload the project to GitHub", followed by a screenshot of VS Code.

Why it worked: the screenshot revealed a "10K" change badge in Source Control, which pointed to
a possible parent Git repository. That was checked before pushing.

---

## 3. Failed prompts / failed attempts

**1. Link only: "Can you access this repository?"**
The GitHub URL could not be opened (the site blocks automated access) and a search found no
trace of it. The AI said so honestly instead of inventing contents. Fix: download the repo as a
ZIP and upload it.

**2. Windows commands that did not work**
The AI first gave `copy /Y a b` for restoring a file. In PowerShell this fails, because `copy` is
an alias of `Copy-Item`. Fix: pasted the error, and the AI replaced it with
`Copy-Item -Force`. Lesson: always say which shell is being used, and test commands in it.

**3. Engine timeout swallowed during testing**
The AI's first engine probe used a timeout exception, but the engine catches every `Exception`
inside its safe-move wrapper, so the timeout was swallowed and the test hung for 300 seconds.
Fix: raise a `BaseException` subclass instead. Related: a tuning run started in the background
was killed as soon as the tool call returned, so it produced no results until it was rerun in
the foreground in chunks.

**4. A scary-looking number that was a false alarm**
A legality audit reported 780 illegal moves out of about 25,000 (3%). Instead of ignoring it or
panicking, the AI categorised them: all were the same case, an empty-hand opening inside games
that were already stuck in the engine's infinite loop. Outside those games the bot made zero
illegal moves.

**5. Tuning gains that were mostly noise**
A random parameter search first looked like a big win. Re-checking on fresh seeds showed the
real gain from the "take instead of cover" rule was only about +0.8 points, inside the
statistical noise, and sample counts made no difference. The rule was kept only because it was
harmless, and it is described as unproven.

---

## 4. Conclusions

**What AI did well**
- Reading unfamiliar code **and testing it**: the engine bugs were found by running small
  experiments, not by reading the README.
- Building infrastructure quickly: a safe arena, a family of opponent bots, and a test that
  checks the card tracker against the engine's real hidden state.
- Explaining its own results with their limits (opponents are self-made; ±1 point noise).

**What AI did badly, or where it needed checking**
- Environment details (Windows/PowerShell syntax, what survives between tool calls).
- It over-trusted small differences until they were re-measured on new seeds.
- It cannot decide questions of rule and integrity for you. For example, the engine accepts
  partial defence, which the README forbids. The decision not to exploit it was made
  explicitly and the bug was reported to the instructor instead.

**Rules I will follow next time**
1. Make the AI test claims in code, not only reason about them.
2. Re-validate any improvement on fresh random seeds before keeping it.
3. Paste exact errors, and state the OS and shell.
4. Read and be able to explain every part of generated code before defending it.

---

## 5. Usage volume

**Approximately 95% of the Durak bot code was generated by Claude** (`tempo_bot.py`,
`dev_arena.py`, `gym.py`, `opp_family.py`, `test_tracker.py` and the baseline bots).
My own contribution was: choosing the task and its scope, deciding not to use the
partial-defence engine bug, running every test on my machine, checking the official runner
results, restoring the unmodified engine, and creating the repository and commits.

> **TODO (author):** adjust this percentage and description so they match your real
> contribution before submitting, and make sure you can explain `CardTracker`,
> `can_cover` and `_attack_score` during the defence.
