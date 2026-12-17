# A gate that stops a bad change, on a real app, open to look at

This is a demonstration copy. Old bugs are put back here on purpose. **[Anchor](https://github.com/glimmerveil/glimmerveil-anchor), the app it's built on, is fine.**

Anchor is our free, open source app for local AI models. We picked the one thing in it that hurts most when it breaks, a single chat turn, and put a gate in front of it. Then we took five bugs that were really fixed in Anchor's past and put them back, one pull request each.

**Look at the [open pull requests](https://github.com/glimmerveil/gate-demo/pulls).**

| Pull request | What it does | The gate |
|---|---|---|
| Four old bugs | Each one quietly spoils the AI's replies | Stopped. They can't be merged. |
| A fifth old bug | Drops a word from a status line. Replies still work | **Missed.** We left it in to show you. |
| A harmless change | One line in a text file | Let through |

- **No AI decides anything here.** The gate is plain tests that pass or fail: [`gate/test_chat_turn_gate.py`](gate/test_chat_turn_gate.py).
- **Every check has been seen to fail.** We broke the code on purpose, once for each of the 22 checks. The list is in [`gate/PILOT_REPORT.md`](gate/PILOT_REPORT.md).
- **What this doesn't show:** whoever wrote the checks knew these five bugs, and one still got past. So this is about old bugs coming back. It doesn't show how many new ones a gate would catch.

We build gates like this for software teams whose AI writes the code: [glimmerveil.dev/testing](https://glimmerveil.dev/testing/).

Anchor's own, much bigger test run is switched off in this copy, so you only see the gate. Anchor's own readme is in [`README.anchor.md`](README.anchor.md), under its own license (Apache 2.0, see [`LICENSE`](LICENSE)).

© 2026 Glimmerveil.
