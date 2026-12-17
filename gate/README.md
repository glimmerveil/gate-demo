# Chat-turn gate — a demonstration copy: old bugs are put back on purpose here; Anchor itself is fine.

This is a small, self-contained demonstration of a CI gate for Anchor's core chat turn,
based on Anchor's `main` (commit `88611c1`). It is not Anchor itself and says nothing is
wrong with Anchor: the `bug/*` branches in this demonstration repo put back bugs that were
already fixed in Anchor's history, so the gate can be seen stopping them.

- The gate: `gate/test_chat_turn_gate.py` — plain pass/fail checks, Python standard library
  only, no model, no AI, no network.
- The workflow: `.github/workflows/gate.yml` — runs the gate on every pull request.
- The report: `gate/PILOT_REPORT.md` — the one workflow chosen, the replay and true count,
  what was missed, run time, and the proof each check can go red.

Run it locally from the repo root:

```sh
python3 gate/test_chat_turn_gate.py
```

This harmless documentation line is the good change that must pass the gate green.
