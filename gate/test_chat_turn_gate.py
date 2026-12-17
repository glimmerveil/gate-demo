#!/usr/bin/env python3
"""Chat-turn gate for Anchor (testing pilot).

The ONE workflow: one chat turn with the assistant, on whatever model the user pointed Anchor at.
If this breaks, every reply is wrong: wrong prompt shape, its own
newest reply missing (re-answering every question), no time coordinate (false
"I've been waiting for you"), a parrot loop that ends in the fallback stub, or an
unknown model that never says how to fix its format. Most other failures are
visible at once; this one quietly ruins every conversation.

Plain tests only - pass or fail, no model, no AI, no network, no third-party packages.
Run from the repo root:  python3 gate/test_chat_turn_gate.py
"""
import os
import struct
import sys
sys.dont_write_bytecode = True   # a saved copy of old code can outlive a quick switch between branches and give a false red
import tempfile
import traceback

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "src")
_SBX = tempfile.mkdtemp(prefix="anchor_chat_gate_")
for _k, _sub in [("VEIL_DB", "veil.db"), ("VEIL_CARD_JSON", "card.json"),
                 ("VEIL_PEEPS", "peeps"), ("VEIL_PLACE", "place"),
                 ("VEIL_HEARTBEAT", "hb"), ("VEIL_NOTEBOOK", "notebook"),
                 ("VEIL_ROOMS", "rooms"), ("VEIL_EMBER", "ember")]:
    os.environ[_k] = os.path.join(_SBX, _sub)
for _k in ("VEIL_CHAT_FORMAT", "VEIL_KEEP_LAST_REPLY", "VEIL_TIME_TAIL", "VEIL_MEMORY_DATES"):
    os.environ.pop(_k, None)
sys.path.insert(0, SRC)

import veil_spine as spine
import veil_template

fails = []


def check(label, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + label + ("" if ok or not detail else "  -- " + str(detail)))
    if not ok:
        fails.append(label)


# ---------------------------------------------------------------------------
# 1. Every kind of model keeps the assistant's newest reply as ONE turn by default
#    (Qwen2.5/Qwen3/Gemma/Mistral re-answered every ritual question without it;
#     Llama 3 answers the newest note and stays off; Coder brains stay off).
# ---------------------------------------------------------------------------
HISTORY = ["The user said: Tell me your name, and mine.",
           "Wren said: I am Wren, and you are Sam.",
           "The user said: Tell me how we met.",
           "Wren said: In the reading room of an old library, during a thunderstorm.",
           "The user said: Tell me who you are, Wren."]
NEWEST = "In the reading room of an old library, during a thunderstorm."


def keep_arm(fmt, model="wren.gguf", env=None, card_keeps=False):
    os.environ.pop("VEIL_KEEP_LAST_REPLY", None)
    if env is not None:
        os.environ["VEIL_KEEP_LAST_REPLY"] = env
    os.environ["VEIL_CHAT_FORMAT"] = fmt
    spine.MODEL_PATH = os.path.join(_SBX, model)
    spine.KEEP_LAST_REPLY = card_keeps
    turns = spine.build_chat_turns("Wren", "Look around and tell me one small thing.", list(HISTORY), [])
    mine = [t for t in turns if t["role"] == "assistant"]
    return (len(mine) == 1 and mine[0]["content"] == NEWEST
            and turns[-2]["role"] == "assistant" and turns[-1]["role"] == "user")


print("\n[1] the assistant's newest reply is kept once, for every kind of model")
veil_template.install(spine, say=lambda *_: None)
for fmt in ("chatml", "qwen3", "gemma", "mistral", "phi3", "deepseek"):
    check("%s keeps the assistant's newest reply" % fmt, keep_arm(fmt))


def keep_arm_off(fmt, model="wren.gguf", env=None):
    os.environ.pop("VEIL_KEEP_LAST_REPLY", None)
    if env is not None:
        os.environ["VEIL_KEEP_LAST_REPLY"] = env
    os.environ["VEIL_CHAT_FORMAT"] = fmt
    spine.MODEL_PATH = os.path.join(_SBX, model)
    spine.KEEP_LAST_REPLY = False
    turns = spine.build_chat_turns("Wren", "Tell me who you are, Wren.", list(HISTORY), [])
    return not [t for t in turns if t["role"] == "assistant"]


check("llama3 answers the newest note: no kept assistant turn", keep_arm_off("llama3"))
check("a Coder file (by name) stays off", keep_arm_off("chatml", model="Qwen2.5-Coder-7B-Q8_0.gguf"))
check("VEIL_KEEP_LAST_REPLY=0 forces it off", keep_arm_off("chatml", env="0"))
check("VEIL_KEEP_LAST_REPLY=1 forces it on (llama3)", keep_arm("llama3", env="1"))

os.environ.pop("VEIL_KEEP_LAST_REPLY", None)
os.environ["VEIL_CHAT_FORMAT"] = "llama3"
spine.MODEL_PATH = os.path.join(_SBX, "wren.gguf")
spine.KEEP_LAST_REPLY = True
check("a precise card turns it on (llama3)",
      len([t for t in spine.build_chat_turns("Wren", "Hi.", list(HISTORY), [])
           if t["role"] == "assistant"]) == 1)
spine.KEEP_LAST_REPLY = False
os.environ.pop("VEIL_CHAT_FORMAT", None)

# ---------------------------------------------------------------------------
# 2. The time is there by default, after the user's words
# ---------------------------------------------------------------------------
print("\n[2] the time is there by default")
check("VEIL_TIME_TAIL unset -> tail is ON", bool(spine.TIME_TAIL_ON))
check("memory dates stay OFF", not bool(spine.MEMORY_DATES))
spine.TIME_TAIL = "When you are right now: Saturday evening, 19:40. Sam last spoke to you moments ago."
turns = spine.build_chat_turns("Wren", "Hello Wren, are you there with me tonight?", [], [])
last = turns[-1]["content"]
check("the newest turn ends with the time",
      last.rstrip().endswith("Sam last spoke to you moments ago."), last[-80:])
check("the user's words still come before it",
      last.find("are you there with me tonight") < last.find("When you are right now"))
spine.TIME_TAIL_ON = False
check("VEIL_TIME_TAIL=0 still turns it off", "When you are right now" not in spine._guide_tail())
spine.TIME_TAIL_ON = True

# ---------------------------------------------------------------------------
# 3. A repeated reply costs one second try, not the answer (no canned answer)
# ---------------------------------------------------------------------------
print("\n[3] a reply that repeats the last one is tried again without it")
KEPT = ("I remember the day we met - it was a thunderstorm, and the library's reading room had been "
        "emptied early because of the weather. I'd stayed behind to finish some research, huddled by the window.")
FRESH = "You came in out of the rain with your coat soaked through, and I offered you the chair by the radiator."


class Parrot:
    def __init__(self):
        self.prompts = []

    def create_completion(self, prompt, **k):
        self.prompts.append(prompt)
        text = KEPT if KEPT in prompt else FRESH
        return iter([{"choices": [{"text": w + " ", "finish_reason": None}]} for w in text.split()])


def parrot_turn(with_loop_prompt):
    llm = Parrot()
    spine.get_llm = lambda *a, **k: llm
    conn = spine.open_db(":memory:")
    turns = [{"role": "user", "content": "Tell me your name, and mine."},
             {"role": "assistant", "content": KEPT},
             {"role": "user", "content": "Tell me how we met."}]
    prompt = spine.render_chat_turns("You are Wren.", turns)
    loop = spine.bare_prompt("You are Wren.", turns) if with_loop_prompt else None
    out = spine.generate_guarded(conn, 1, prompt, 120, "Wren", recent_replies=[KEPT], loop_prompt=loop)
    killed = conn.execute("SELECT count(*) FROM memory_quarantine WHERE source_table LIKE 'chat_loop%'").fetchone()[0]
    return out.strip(), llm.prompts, killed


try:
    out, prompts, killed = parrot_turn(True)
    check("the parrot is still caught (one loop kill)", killed == 1, killed)
    check("the second try leaves the kept reply out", len(prompts) == 2 and KEPT not in prompts[1])
    check("she answers fresh instead of the fallback stub", out == FRESH, out[:60])
    check("the user's words are still in the second try", "Tell me how we met." in prompts[1])
    check("no kept turn -> bare_prompt returns None",
          spine.bare_prompt("S", [{"role": "user", "content": "hi"}]) is None)
except Exception as e:
    check("parrot re-roll checks ran", False, "%s: %s" % (type(e).__name__, e))

# ---------------------------------------------------------------------------
# 4. An unknown brain still tells the user how to set its format
# ---------------------------------------------------------------------------
print("\n[4] an unknown model gets a warning that says which setting to change")


def write_gguf(path, kv):
    def s(x):
        b = x.encode("utf-8")
        return struct.pack("<Q", len(b)) + b
    out = b"GGUF" + struct.pack("<I", 3) + struct.pack("<QQ", 0, len(kv))
    for k, (t, v) in kv.items():
        out += s(k) + struct.pack("<I", t)
        if t == 8:
            out += s(v)
        elif t == 4:
            out += struct.pack("<I", v)
    with open(path, "wb") as f:
        f.write(out)
    return path


os.environ.pop("VEIL_CHAT_FORMAT", None)
unknown = write_gguf(os.path.join(_SBX, "odd.gguf"), {"general.architecture": (8, "rwkv")})
said = []
veil_template.install(spine, say=said.append)
spine.MODEL_PATH = unknown
try:
    spine.render_chat("You are Wren.", "hello")
    check("unknown brain says how to override the format",
          any("VEIL_CHAT_FORMAT" in str(s) for s in said), said[-1:] or "no output")
except Exception as e:
    traceback.print_exc()
    check("unknown brain format check ran", False, "%s: %s" % (type(e).__name__, e))

print()
if fails:
    print("GATE RED: %d check(s) failed" % len(fails))
    sys.exit(1)
print("GATE GREEN: all chat-turn checks passed")
sys.exit(0)
