# Testing pilot — chat-turn gate (demonstration copy)

This is a demonstration copy built on Anchor's `main` (commit `88611c1`). The `bug/*` branches
put old bugs back on purpose; Anchor itself is fine. `main` holds the gate and
this report; the bug branches are listed below.

## The ONE workflow

**A chat turn with the assistant, on whatever brain the user points Anchor at.**

Every reply goes through it: the prompt shape for the brain's family, the assistant's newest
reply kept once, the assistant's time coordinate, the parrot re-roll, and the unknown-brain
format warning. If it breaks, every conversation is quietly wrong: the assistant loses the
thread, asks earlier questions again, greets you as if you'd been away, gives a canned answer, or
loses the warning that says how to set the format.

## Gate and workflow

- `gate/test_chat_turn_gate.py` — plain pass/fail checks, Python standard library only, no
  model, no AI, no network.
- `.github/workflows/gate.yml` — runs the gate on `pull_request` (ubuntu-latest, Python 3.12,
  10 minute cap).
- Run locally from the repo root: `python3 gate/test_chat_turn_gate.py`.

## Replay (five real fixed bugs from Anchor's history, put back one per branch)

| Branch | Fix put back | Gate |
|---|---|---|
| `bug/keep-last-reply` | `099e305` — family keep-last-reply default off for Qwen/Gemma/Mistral/Phi/DeepSeek | **RED** (6 checks) |
| `bug/time-tail-default` | `f8f58bd` — `VEIL_TIME_TAIL` default 0 (false arrival) | **RED** (3 checks) |
| `bug/parrot-reroll` | `30c7920` — re-roll keeps the kept assistant turn, ends in the fallback stub | **RED** (3 checks) |
| `bug/unknown-format-note` | `d2dab71` — unknown brain loses the `VEIL_CHAT_FORMAT` line | **RED** (1 check) |
| `bug/dial-announce` | `6a80bd3` — prompt-shape line omits the `keep-last-reply` dial | **GREEN — MISSED** |

**True count: 4 stopped / 1 missed out of 5 put back.**

The miss is diagnostic-only: the gate checks what a reply needs, not that the prompt-shape
announcement line carries every dial. A missing dial line does not break a reply, though it
makes a comparison of two settings harder to trust. Left in on purpose as the honest miss.

Good harmless change: `good/gate-docs` adds one harmless line to `gate/README.md` → **GREEN**.

## Honest note

I knew these five bugs when I wrote the checks, and one still got past. This shows how many old
bugs the gate stops when they come back; it does not show how many new ones it would catch.

## Run time

Local wall time of `python3 gate/test_chat_turn_gate.py`: **0.73–0.80 s** (three runs, Linux,
Python 3.12). The workflow timeout is 10 minutes; a full GitHub-hosted run is not measured here.

## Our rule: a check does not count until it has been seen to fail

Every check in the gate, the small fault planted for it in a throwaway copy, and whether the
gate went red. All 22 checks went red on their planted fault; none is counted without a red.

| # | Check in the gate | Small fault planted | Red? |
|---:|---|---|---|
| 1 | chatml keeps the assistant's newest reply | family keep-last hook ignored (old `_keep_last_reply_on`) | yes |
| 2 | qwen3 keeps the assistant's newest reply | same family keep-last fault | yes |
| 3 | gemma keeps the assistant's newest reply | same family keep-last fault | yes |
| 4 | mistral keeps the assistant's newest reply | same family keep-last fault | yes |
| 5 | phi3 keeps the assistant's newest reply | same family keep-last fault | yes |
| 6 | deepseek keeps the assistant's newest reply | same family keep-last fault | yes |
| 7 | llama3 answers the newest note: no kept assistant turn | `keeps_last_for` no longer exempts llama3 | yes |
| 8 | a Coder file (by name) stays off | `keeps_last_for` drops the Coder-name check | yes |
| 9 | `VEIL_KEEP_LAST_REPLY=0` forces it off | env "0" no longer forces off (falls through to family) | yes |
| 10 | `VEIL_KEEP_LAST_REPLY=1` forces it on (llama3) | env "1" no longer forces on | yes |
| 11 | a precise card turns it on (llama3) | `KEEP_LAST_REPLY` card flag ignored | yes |
| 12 | `VEIL_TIME_TAIL` unset -> tail is ON | default `VEIL_TIME_TAIL` flipped to "0" | yes |
| 13 | memory dates stay OFF | default `VEIL_MEMORY_DATES` flipped to "1" | yes |
| 14 | the assistant's newest turn ends on the time coordinate | default time tail flipped to "0" | yes |
| 15 | the user's words still come before it | default time tail flipped to "0" | yes |
| 16 | `VEIL_TIME_TAIL=0` still turns it off | `_guide_tail` ignores `TIME_TAIL_ON` | yes |
| 17 | the parrot is still caught (one loop kill) | re-roll keeps the kept assistant turn (drop the loop_prompt swap) | yes |
| 18 | the re-roll prompt drops the kept reply | same re-roll fault | yes |
| 19 | the assistant answers fresh instead of the fallback stub | same re-roll fault | yes |
| 20 | the user's words are still in the re-roll | `bare_prompt` blanks the user turns | yes |
| 21 | no kept turn -> `bare_prompt` returns None | `bare_prompt` always returns a prompt | yes |
| 22 | unknown brain says how to override the format | fit-notes block reordered so the unknown-brain `else` binds to `if capable` | yes |

The missed `dial-announce` bug has no gate check; the gate stays green on that branch by design.
