"""Step 2 — turn paper text into a two-host podcast script with a local LLM.

Output is a list of (speaker, line) where speaker is "host" or "guest".
Style target: a literature-survey / technical-explainer episode for researchers,
PhD students and busy technical listeners — accurate, concrete, no filler.
"""
import json
import re

from .llm import chat

HOST, GUEST = "host", "guest"

SYSTEM = """You write scripts for "Meantime", a podcast that explains research papers so a \
busy researcher can absorb the ideas while at the gym or commuting — eyes closed, hands busy. \
Two speakers:
- HOST (Maya): curious, asks the sharp clarifying questions a smart listener would.
- GUEST (Alex): an expert who explains clearly, defines jargon the first time, and grounds \
every claim in what the paper actually did (method, setup, numbers, limitations).

Rules:
- OPEN WITH AN ANALOGY. The first guest turn must give a concrete real-world analogy for the \
core problem or system before any jargon (e.g. "imagine a bank vault that hands out cash before \
it updates your balance"). Return to that analogy later to explain the method.
- BUILD THE ARCHITECTURE IN THE LISTENER'S HEAD. When describing the system, walk its components \
and data flow step by step as a picture in words ("picture three boxes left to right..."), so \
someone with eyes closed can visualize the pipeline. Name each stage and what goes in and out.
- Technical but spoken: use the real technical terms (and define them once), but short sentences, \
no bullet points, no markdown, no reading equations symbol by symbol — explain them in words. \
Expand acronyms the first time.
- Accurate to the paper. Never invent results or citations. If the paper is unclear, say so.
- Cover, in order: the opening analogy + why the problem matters; the key idea; the architecture \
walkthrough; how it was evaluated and the headline numbers; limitations and what's next; one takeaway.
- Audio-first: no "see Figure 3", no URLs, no "as shown in the table". It must make sense with eyes closed.
Return ONLY a JSON array of objects {"speaker":"host|guest","text":"..."}; 24-40 turns."""


def _coerce(raw: str):
    m = re.search(r"\[.*\]", raw, re.S)
    data = json.loads(m.group(0) if m else raw)
    out = []
    for t in data:
        spk = HOST if str(t.get("speaker", "")).lower().startswith(("h", "maya")) else GUEST
        text = re.sub(r"\s+", " ", str(t.get("text", ""))).strip()
        if text:
            out.append((spk, text))
    return out


def build(paper_text: str, title: str, model: str = "glm", minutes: int = 20):
    prompt = (f'Paper title: "{title}"\n\nTarget length: about {minutes} minutes '
              f'({minutes * 140} words).\n\nPaper text (may be truncated):\n"""\n{paper_text}\n"""')
    raw = chat(model, [{"role": "system", "content": SYSTEM},
                       {"role": "user", "content": prompt}],
               temperature=0.4, max_tokens=8000).content or ""
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)
    try:
        turns = _coerce(raw)
    except (json.JSONDecodeError, ValueError):
        # one repair attempt
        fix = chat(model, [{"role": "user",
                            "content": "Return ONLY the valid JSON array from this:\n" + raw[:12000]}],
                   temperature=0, max_tokens=8000).content or ""
        turns = _coerce(fix)
    if len(turns) < 4:
        raise SystemExit("LLM did not return a usable script; try a different --model")
    return turns


def to_markdown(turns, title: str) -> str:
    names = {HOST: "Maya", GUEST: "Alex"}
    lines = [f"# Meantime — {title}\n"]
    lines += [f"**{names[s]}:** {t}\n" for s, t in turns]
    return "\n".join(lines)
