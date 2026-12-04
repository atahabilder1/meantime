"""Turn a folder of episodes into a private podcast feed you can subscribe to on a phone.

Writes <dir>/feed.xml (RSS 2.0 + iTunes tags) and <dir>/cover.png next to the MP3s.
Serve the folder over HTTPS (e.g. `tailscale serve`, see scripts/serve_feed.sh) and add
<base-url>/feed.xml in your podcast app. New episodes appear when you re-run this.

  python -m meantime.feed episodes --base-url https://my-pc.tailnet.ts.net/meantime
"""
import argparse
import html
import re
import shutil
import subprocess
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

import imageio_ffmpeg

COVER = Path(__file__).resolve().parents[1] / "docs" / "cover.png"


def _duration(mp3: Path) -> int:
    """Length in seconds, read from ffmpeg's stream info (0 if unknown)."""
    p = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-i", str(mp3)],
                       capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+)", p.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) if m else 0


def _hms(secs: int) -> str:
    return f"{secs // 3600:d}:{secs // 60 % 60:02d}:{secs % 60:02d}"


def _read_script(md: Path):
    """(title, [(speaker, text)]) from a script written by script.to_markdown."""
    if not md.exists():
        return None, []
    lines = md.read_text(encoding="utf-8").splitlines()
    title = None
    turns = []
    for ln in lines:
        if title is None and ln.startswith("# "):
            title = re.sub(r"^#\s*Meantime\s*[—-]\s*", "", ln).strip()
        m = re.match(r"\*\*(.+?):\*\*\s*(.*)", ln)
        if m:
            turns.append((m[1], m[2]))
    return title, turns


def _episode(mp3: Path, base_url: str) -> str:
    title, turns = _read_script(mp3.with_suffix(".md"))
    title = title or mp3.stem.replace("_", " ")
    # summary: the guest's opening explanation (the analogy) reads well as a teaser
    teaser = next((t for s, t in turns[1:] if t), turns[0][1] if turns else title)
    teaser = teaser if len(teaser) < 600 else teaser[:597].rsplit(" ", 1)[0] + "..."
    notes = "".join(f"<p><b>{html.escape(s)}:</b> {html.escape(t)}</p>" for s, t in turns)
    secs = _duration(mp3)
    when = datetime.fromtimestamp(mp3.stat().st_mtime, timezone.utc)
    url = f"{base_url}/{quote(mp3.name)}"
    return f"""    <item>
      <title>{escape(title)}</title>
      <guid isPermaLink="false">meantime-{escape(mp3.stem)}</guid>
      <pubDate>{format_datetime(when)}</pubDate>
      <enclosure url="{escape(url)}" length="{mp3.stat().st_size}" type="audio/mpeg"/>
      <itunes:duration>{_hms(secs)}</itunes:duration>
      <itunes:summary>{escape(teaser)}</itunes:summary>
      <description>{escape(teaser)}</description>
      <content:encoded><![CDATA[{notes.replace("]]>", "]]&gt;")}]]></content:encoded>
    </item>
"""


def build(folder: Path, base_url: str, title: str = "Meantime") -> Path:
    folder = Path(folder)
    base_url = base_url.rstrip("/")
    mp3s = sorted(folder.glob("*.mp3"), key=lambda p: p.stat().st_mtime, reverse=True)
    if COVER.exists():
        shutil.copyfile(COVER, folder / "cover.png")
    now = format_datetime(datetime.now(timezone.utc))
    desc = "Research papers turned into two-host explainer episodes, generated locally."
    items = "".join(_episode(m, base_url) for m in mp3s)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
     xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>{escape(title)}</title>
    <link>{escape(base_url)}/feed.xml</link>
    <description>{escape(desc)}</description>
    <language>en</language>
    <lastBuildDate>{now}</lastBuildDate>
    <itunes:author>Meantime</itunes:author>
    <itunes:summary>{escape(desc)}</itunes:summary>
    <itunes:image href="{escape(base_url)}/cover.png"/>
    <image><url>{escape(base_url)}/cover.png</url><title>{escape(title)}</title><link>{escape(base_url)}/feed.xml</link></image>
    <itunes:category text="Science"/>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>yes</itunes:block>
{items}  </channel>
</rss>
"""
    out = folder / "feed.xml"
    out.write_text(xml, encoding="utf-8")
    return out


def tailnet_url(path: str = "/meantime") -> str | None:
    """https://<this-machine>.<tailnet>.ts.net<path>, if Tailscale is running."""
    try:
        import json
        st = json.loads(subprocess.run(["tailscale", "status", "--json"], capture_output=True,
                                       text=True, check=True).stdout)
        return f"https://{st['Self']['DNSName'].rstrip('.')}{path}"
    except Exception:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="meantime.feed",
                                 description="Write a private podcast RSS feed for a folder of episodes.")
    ap.add_argument("folder", nargs="?", default="episodes", help="folder with .mp3 (+ .md) episodes")
    ap.add_argument("--base-url", default=None,
                    help="public URL of the folder (default: this machine's Tailscale HTTPS name + /meantime)")
    ap.add_argument("--title", default="Meantime", help="podcast title shown in your app")
    a = ap.parse_args(argv)
    base = a.base_url or tailnet_url()
    if not base:
        raise SystemExit("No --base-url given and Tailscale isn't running; pass --base-url.")
    out = build(Path(a.folder), base, a.title)
    n = len(list(Path(a.folder).glob("*.mp3")))
    print(f"{n} episodes -> {out}\nsubscribe to: {base.rstrip('/')}/feed.xml")


if __name__ == "__main__":
    main()
