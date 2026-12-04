"""Meantime command-line entry point.

Examples:
  python -m meantime.cli 2308.03314 --model glm           # from an arXiv id
  python -m meantime.cli paper.pdf --minutes 25 --out ep1 # from a local PDF
  python -m meantime.cli paper.pdf --script-only          # skip audio, just the script
"""
import argparse
from pathlib import Path

from . import extract, script, tts


def main(argv=None):
    ap = argparse.ArgumentParser(prog="meantime",
                                 description="Research paper -> podcast-style audio (fully local).")
    ap.add_argument("paper", help="PDF path, arXiv id (e.g. 2308.03314), or URL")
    ap.add_argument("--model", default="glm",
                    help="local LLM key from meantime/llm.py (glm, qwen3, qwen-coder, ...)")
    ap.add_argument("--minutes", type=int, default=20, help="target episode length")
    ap.add_argument("--out", default=None, help="output basename (default: from title)")
    ap.add_argument("--script-only", action="store_true", help="write the script but skip audio")
    ap.add_argument("--outdir", default="examples", help="where to write outputs")
    a = ap.parse_args(argv)

    outdir = Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    print(f"[1/3] extracting text from {a.paper}")
    pdf = extract.fetch(a.paper)
    text = extract.to_text(pdf)
    title = extract.title_of(text, pdf)
    print(f"      title: {title}  ({len(text)} chars)")

    print(f"[2/3] writing script with model '{a.model}' (~{a.minutes} min)")
    turns = script.build(text, title, model=a.model, minutes=a.minutes)
    base = a.out or "".join(c if c.isalnum() else "_" for c in title)[:50].strip("_").lower()
    md = outdir / f"{base}.md"
    md.write_text(script.to_markdown(turns, title))
    print(f"      {len(turns)} turns -> {md}")

    if a.script_only:
        print("done (script only).")
        return
    print("[3/3] synthesizing audio with Piper (local)")
    mp3 = tts.synth(turns, outdir / f"{base}.mp3")
    size = mp3.stat().st_size / 1e6
    print(f"done -> {mp3}  ({size:.1f} MB)")


if __name__ == "__main__":
    main()
