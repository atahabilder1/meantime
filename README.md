<p align="center">
  <img src="docs/banner.svg" alt="Meantime" width="100%">
</p>

<p align="center">
  <b>Turn research papers into podcast-style audio — and learn in the meantime.</b><br>
  <i>Fully local: your own LLM server + on-device neural TTS. No cloud, no API keys, no paper ever leaves your machine.</i>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="python">
  <img src="https://img.shields.io/badge/TTS-Piper%20(local)-8b7bff" alt="tts">
  <img src="https://img.shields.io/badge/LLM-local%20(vLLM%2FOllama)-6ee7ff" alt="llm">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="license">
</p>

---

## Why Meantime?

Reading keeps up with a field; **listening** fits into the cracks of a day. Meantime converts a
paper (a local PDF or an arХiv id) into a natural, two-host **explainer episode** you can play at
the gym, on a commute, or while doing chores — so your "dead time" becomes review time.

It is built for **researchers, PhD students, and busy technical people**. Episodes are written as
literature-survey / technical explainers, not fluff: they **open with an analogy**, **build the
system's architecture as a picture in words**, and keep the real technical vocabulary (defined once).

Unlike most paper-to-podcast tools, Meantime runs **entirely on your own hardware** — point it at a
local LLM server (vLLM or Ollama) and it synthesizes speech on-device with
[Piper](https://github.com/OHF-Voice/piper1-gpl). Nothing is uploaded; there are no API bills.

## End to end: from a PDF on your desk to your ears at the gym

**1. Generate on your machine.** One command turns a paper (or a whole reading list) into an episode,
using your own GPU for the script and on-device TTS for the voices.

<p align="center">
  <img src="docs/screenshot.svg" alt="Meantime CLI" width="760">
</p>

**2. Listen on your phone.** The episodes folder is published as a *private podcast feed* over your
[Tailscale](https://tailscale.com) network, so every new episode lands in Apple Podcasts on your
iPhone automatically. It downloads for offline play, with lock-screen controls, speed and resume.
No screen needed: press play and put the phone away.

<p align="center">
  <img src="docs/iphone/show.jpg" alt="Meantime show in Apple Podcasts" width="250">
  &nbsp;
  <img src="docs/iphone/episodes.jpg" alt="Episode list with paper titles" width="250">
  &nbsp;
  <img src="docs/iphone/player.jpg" alt="Now playing an episode" width="250">
</p>
<p align="center"><sub>Real screenshots: the Meantime feed in Apple Podcasts on an iPhone, served from a Linux workstation.</sub></p>

## How it works

```
  paper.pdf / arxiv id          local LLM (vLLM or Ollama)          Piper neural TTS
        │                              │                                  │
   ┌────▼─────┐     text        ┌──────▼───────┐   two-host script  ┌─────▼──────┐   episode
   │ extract  │ ───────────────▶│   script     │ ──────────────────▶│    tts     │ ─────────▶  .mp3
   │ (pdftotext)                │ (dialogue gen)│   [{speaker,text}] │ (2 voices) │
   └──────────┘                 └──────────────┘                    └─────┬──────┘
                                                                          │ episodes/*.mp3
   iPhone (Apple Podcasts)     Tailscale HTTPS (tailnet-only)       ┌─────▼──────┐
   offline · lock screen  ◀─────────────────────────────────────────│    feed    │  feed.xml
   speed · resume                                                   │ (RSS + art)│
                                                                    └────────────┘
```

| Stage | File | What it does |
|-------|------|--------------|
| 1. Extract | `meantime/extract.py` | Fetches a PDF (path, arХiv id, or URL), pulls clean text, trims references, finds the full title |
| 2. Script | `meantime/script.py` | Prompts a **local** LLM to write a 24–40 turn two-host dialogue (analogy-first, architecture-in-words) |
| 3. TTS | `meantime/tts.py` | Renders each turn with a per-speaker Piper voice, stitches to one **MP3** |
| 4. Feed | `meantime/feed.py` | Turns the episodes folder into a private podcast RSS feed (titles, durations, cover art, full script as show notes) |
| LLM client | `meantime/llm.py` | OpenAI-compatible client pointing at your local models |
| CLI | `meantime/cli.py` | `python -m meantime.cli <paper>` runs stages 1–3; `python -m meantime.feed` runs stage 4 |

## Quick start

```bash
git clone <this-repo> meantime && cd meantime
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. get two neural voices (~120 MB, one time)
scripts/get_voices.sh

# 2. point at your local LLM server (edit meantime/llm.py if needed) and run
python -m meantime.cli 2308.03314 --model glm --minutes 18      # GPTScan, from arXiv
python -m meantime.cli path/to/paper.pdf --out my_episode       # from a local PDF
python -m meantime.cli paper.pdf --script-only                  # just the script, no audio
```

Output lands in `examples/` (or `--outdir`): a readable `.md` script and a `.mp3` episode.

### Build a whole reading list

`scripts/batch.sh` converts a curated list of papers into an `episodes/` library in one go
(re-running skips episodes already made):

```bash
scripts/batch.sh glm 18
```

## Listen on your iPhone (private podcast feed)

Meantime can publish `episodes/` as a **private podcast feed**, so episodes show up in a normal
podcast app with offline downloads, lock-screen controls, playback speed and resume — ideal for
the gym. It's served only inside your [Tailscale](https://tailscale.com) network, never on the
public internet.

**On the computer (once):**

```bash
scripts/serve_feed.sh    # writes episodes/feed.xml + cover art, serves the folder (asks for sudo the first time)
# -> subscribe to: https://<this-pc>.<tailnet>.ts.net/meantime/feed.xml
```

Serving a folder through Tailscale needs root once. After that it persists across reboots and
always serves the live folder, so new episodes need no further setup.

**On the iPhone (once):**

1. Install the **Tailscale** app, sign in to the same tailnet, and keep it connected.
2. **Apple Podcasts → Library → ⋯ → Follow a Show by URL**, then paste the feed URL.
3. Open the show → **⋯ → Settings → Automatic Downloads** on.

**Every day:** make episodes (`scripts/batch.sh` refreshes the feed for you, or run
`python -m meantime.feed episodes`). Your phone downloads them when it can reach the computer, and
they play offline at the gym. Stop serving with `scripts/serve_feed.sh off`.

## Configuration

Models are declared in [`meantime/llm.py`](meantime/llm.py) as `name -> (base_url, model_id)` over
any OpenAI-compatible endpoint:

```python
MODELS = {
    "glm":        ("http://127.0.0.1:8000/v1",  "glm-4.7-flash"),   # vLLM
    "qwen3":      ("http://127.0.0.1:11435/v1", "qwen3:30b-a3b"),   # Ollama
    "qwen-coder": ("http://127.0.0.1:11435/v1", "qwen2.5-coder:14b"),
}
```

Remote GPU box? Forward its port first, e.g. `ssh -fNL 8000:127.0.0.1:8000 gpu-host`
(`scripts/tunnels.sh` has a template).

Voices live in `voices/` as Piper `.onnx` + `.onnx.json` pairs; change the mapping in
`meantime/tts.py` (`VOICE_FILES`) to swap hosts. Browse more voices at the
[Piper voices samples](https://rhasspy.github.io/piper-samples/).

## Requirements

- **Python 3.10+**
- A reachable **OpenAI-compatible LLM** (local [vLLM](https://github.com/vllm-project/vllm) or
  [Ollama](https://ollama.com) recommended)
- `pdftotext` (from `poppler-utils`) on `PATH`
- Everything else (Piper TTS + a bundled `ffmpeg`) installs from `requirements.txt`

## Roadmap

- [ ] Intro/outro music and chapter markers
- [x] RSS feed output so a folder of episodes becomes a private podcast feed
- [ ] Multi-paper "survey" episodes that compare several papers in one show
- [ ] Optional higher-fidelity local voices (Kokoro / XTTS)
- [ ] Simple web UI

## Prior art & positioning

Several good projects turn papers into audio — [Podcastfy](https://github.com/souzatharsis/podcastfy),
[Open NotebookLM](https://huggingface.co/spaces/gabrielchua/open-notebooklm),
[PDF2Audio](https://github.com/lamm-mit/PDF2Audio), Meta's NotebookLlama. Most assume a **cloud API**
(OpenAI / Gemini / ElevenLabs). Meantime's niche is **local-first, privacy-preserving, research-grade
explainers** that you own end to end.

## License

MIT — see [LICENSE](LICENSE).
