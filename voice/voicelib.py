"""Shared helpers for the voice pipeline: paths, line collection, text cleaning, audio.cpp calls.

Line ids are the game's own keys, so an output file maps straight back:
  dialogue  web/data/dialogue.json  lines[<id>]            id = e.g. knight_hello, show_cabaret_3, pa_07
  dates     web/data/dates.json     lines[<id>]            id = e.g. knight_date_nook_b0c1
  wanderer  web/data/wanderer.json  lines[<id>]            id = e.g. darkness_bark_1
  vrm       web/data/vrm/<persona>.json                    id = vrm_<persona>_<path to the words in the file>, the
                                                           game finds them by their words (talk/voices.js)
  moments   web/data/moments.json   [char][moment][index]  id = moment_<char>_<moment>_<index>  (no id in the game:
                                                           the game looks these up as together.lines[char][moment][i])
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

VOICE = Path(__file__).resolve().parent
REPO = VOICE.parent
DATA = Path(os.environ.get("NOCTURNE_WEB", REPO / "web")) / "data"   # another checkout: NOCTURNE_WEB=/path/to/web
MODELS = VOICE / "models"
CONFIG = json.loads((VOICE / "config.json").read_text()) if (VOICE / "config.json").exists() else {}

CAST = ["witch", "pirate", "princess", "valkyrie"]
# which mascot speaks each show's lines (web/src/modules/shows.js; parade, fireworks and pa_* are the park PA)
SHOW_SPEAKER = {"changing": "knight", "soundcheck": "roxy", "paperstar": "witch", "watch": "pirate",
                "cabaret": "princess", "parade": "announcer", "fireworks": "announcer"}
SHOW_NAME = {"changing": "Changing of the Charm (castle steps)", "soundcheck": "soundcheck on the Circuit stage",
             "paperstar": "the Paper Star Reading (fortunes on the lawn)", "watch": "her dock show at the lagoon",
             "cabaret": "her cabaret One More Bow", "parade": "the Lantern Parade", "fireworks": "the fireworks finale"}


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def collect_lines():
    """Every spoken line as {id, character, text, direction:'', context, source}. Order is stable."""
    out, seen = [], set()

    def add(id_, character, text, context, source):
        if not isinstance(text, str) or not text.strip() or id_ in seen:
            return
        seen.add(id_)
        out.append({"id": id_, "character": character, "text": text.strip(), "direction": "",
                    "context": context, "source": source})

    # ---- dialogue.json: barks, conversation nodes, shows, PA
    d = _load("dialogue.json")
    L = d["lines"]
    ctx = {}
    for c in CAST:
        who = d[c]
        for k in who.get("barks", []):
            ctx[k] = "bark: called out to the guest as they walk past, before any conversation"
        nodes = who.get("nodes", {})
        incoming = {}
        for nid, node in nodes.items():
            for ch in node.get("choices", []):
                incoming.setdefault(ch.get("next"), []).append(ch.get("text"))
        for nid, node in nodes.items():
            said = sorted({t for t in incoming.get(nid, []) if t})
            lead = f"; her reply after the guest picks: {' / '.join(said)}" if said else ""
            ctx[node.get("line")] = f"conversation node '{nid}' (anim {node.get('anim')}){lead}"
    for k, text in L.items():
        head = k.split("_")[0]
        if head in CAST:
            m = re.match(r"^[a-z]+_show_(\d+)$", k)
            c = "her guild muster at the quest board, line %s of 7, to a small crowd" % m.group(1) if m else ctx.get(k, "conversation")
            add(k, head, text, c, "dialogue")
        elif head == "show":
            _, show, n = k.split("_")
            add(k, SHOW_SPEAKER.get(show, "announcer"), text,
                f"stage show: {SHOW_NAME.get(show, show)}, line {n}, projected to an audience", "dialogue")
        elif head == "pa":
            add(k, "announcer", text, "park PA announcement over the speakers", "dialogue")
        else:
            add(k, head, text, "unmapped id prefix: check the speaker by hand", "dialogue")

    # ---- dates.json: one-to-one outings
    D = _load("dates.json")
    DL = D["lines"]
    places = D.get("places", {})
    dctx = {}
    fixed = {"offer": "holds out her hand and offers a one-to-one outing", "yes": "the guest took her hand",
             "no": "the guest declined the outing", "letgo": "the guest let go of her hand on the walk",
             "walk1": "walking there hand in hand (1)", "walk2": "walking there hand in hand (2)",
             "walk3": "walking there hand in hand (3)"}
    for c, m in D.get("mascots", {}).items():
        for place, sc in m.get("scenes", {}).items():
            label = places.get(place, {}).get("label", place)
            fav = " (her favourite place)" if m.get("favourite") == place else ""
            where = f"date at {label}{fav}, alone with the guest"
            dctx[sc.get("arrive")] = f"{where}: arriving"
            dctx[sc.get("close")] = f"{where}: closing line as it ends"
            for bi, beat in enumerate(sc.get("beats", [])):
                q = DL.get(beat.get("line"), "")
                dctx[beat.get("line")] = f"{where}: she asks the guest something (beat {bi + 1})"
                for ch in beat.get("choices", []):
                    dctx[ch.get("line")] = f"{where}: she asked \"{q}\" and the guest answered \"{ch.get('text')}\""
    for k, text in DL.items():
        head = k.split("_")[0]
        tail = k.split("_date_")[-1]
        add(k, head, text, dctx.get(k) or ("outing: " + fixed.get(tail, tail)), "dates")

    # ---- wanderer.json (Orla; her ids are darkness_*)
    wpath = DATA / "wanderer.json"
    if wpath.exists():
        w = _load("wanderer.json")
        g = w.get("greeting", {})
        wctx = {k: "bark: called down to a passing guest while she roams" for k in w.get("barks", [])}
        wctx[g.get("first")] = "first greeting, she has knelt to the guest's level"
        wctx[g.get("again")] = "greeting a guest she has met before"
        for r in g.get("replies", []):
            wctx[r.get("line")] = f"her reply after the guest picks: {r.get('text')} (anim {r.get('anim')}, mood {r.get('mood')})"
        for k in g.get("farewell", []):
            wctx[k] = "farewell as she walks on"
        wctx[g.get("walkoff")] = "the guest walked off mid-conversation"
        for k, text in w.get("lines", {}).items():
            add(k, "wanderer", text, wctx.get(k, "wanderer"), "wanderer")

    # ---- moments.json: situational lines during holds, carries, hugs
    mpath = DATA / "moments.json"
    if mpath.exists():
        M = _load("moments.json")
        for c, table in M.items():
            for moment, arr in table.items():
                if not isinstance(arr, list):
                    continue
                for i, text in enumerate(arr):
                    add(f"moment_{c}_{moment}_{i}", c, text,
                        f"physical moment '{moment}' (variant {i + 1} of {len(arr)}), said close up while she is doing it",
                        "moments")
    # ---- vrm/<persona>.json: the VRM mascots' own words
    spoken = {"line", "lines", "barks", "arrive", "close", "offer", "yes", "no", "letgo", "walk", "levels"}
    # ---- let_go.json: a shake of the head made her let go
    if (DATA / "let_go.json").exists():
        for c, arr in _load("let_go.json").items():
            for i, text in enumerate(arr):
                add(f"moment_{c}_let_go_{i}", c, text, "moment let_go", "moments")

    for path in sorted((DATA / "vrm").glob("*.json")):
        c = path.stem
        who = "wanderer" if c == "orla" else c
        f = json.loads(path.read_text(encoding="utf-8"))
        ids = set(f.get("lines", {}))
        texts = {}                     # the same words twice are one recording

        def say(trail, text, context):
            if not isinstance(text, str) or text in ids or text in texts or len(text) < 2:
                return
            texts[text] = True
            add("vrm_" + c + "_" + "_".join(re.sub(r"[^a-z0-9]+", "", str(t).lower()) for t in trail), who, text, context, "vrm")

        for moment, arr in f.get("moments", {}).items():
            for i, text in enumerate(arr if isinstance(arr, list) else [arr]):
                say(["m", moment, i], text, f"moment {moment}")
        for k, text in f.get("lines", {}).items():
            say(["l", k], text, f"greeting {k}")

        def talk(node, trail, where, key=None):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in ("keepsake", "favourite", "start", "title", "anim", "next", "mood"):
                        continue
                    talk(v, trail + [k], where, k)
            elif isinstance(node, list):
                # a date's choices: [what the guest picks, what she answers]
                if len(node) == 2 and key == "choice":
                    say(trail + ["a"], node[1], f"{where}: answering the guest, who said: {node[0]}")
                    return
                for i, v in enumerate(node):
                    talk(v, trail + [i], where, "choice" if key == "choices" and isinstance(v, list) else key)
            elif isinstance(node, str) and key in spoken:
                say(trail, node, f"{where} {trail[-1] if key != 'line' else trail[-2]}")
        talk(f.get("talk", {}), ["t"], "talk")
        talk(f.get("dates", {}), ["d"], "date")
    return out


def load_lines():
    return json.loads((VOICE / "lines.json").read_text(encoding="utf-8"))


def write_lines_json():
    """Regenerate lines.json from the game data, keeping directions from directions.json (id -> direction)."""
    lines = collect_lines()
    dpath = VOICE / "directions.json"
    directions = json.loads(dpath.read_text(encoding="utf-8")) if dpath.exists() else {}
    for ln in lines:
        ln["direction"] = directions.get(ln["id"], "")
    (VOICE / "lines.json").write_text(json.dumps(lines, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return lines


# ---------------------------------------------------------------- text
_TAG = re.compile(r"\[[^\]]*\]|</?[a-zA-Z][^>]*>|<\|[^|]*\|>")


def strip_tags(text: str) -> str:
    """Remove [directions], <paired> tags and <|speaker:n|> so only spoken words remain."""
    return re.sub(r"\s+", " ", _TAG.sub(" ", text)).strip()


_NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
        "8": "eight", "9": "nine", "10": "ten", "2.45": "two point four five"}


def norm_words(text: str) -> list[str]:
    """Lower-case word list for WER: tags and punctuation dropped, small numbers spelled out."""
    t = strip_tags(text).lower().replace("’", "'")
    t = re.sub(r"\d+(\.\d+)?", lambda m: " " + _NUM.get(m.group(0), m.group(0)) + " ", t)
    t = re.sub(r"[^a-z0-9' ]+", " ", t)
    return [_SPELL.get(w.strip("'"), w.strip("'")) for w in t.split() if w.strip("'")]


# the game text is British; Whisper often writes the American spelling of the same spoken word
_SPELL = {"metres": "meters", "metre": "meter", "favourite": "favorite", "favourites": "favorites",
          "colour": "color", "colours": "colors", "armour": "armor", "honour": "honor", "neighbour": "neighbor",
          "practise": "practice", "practised": "practiced", "jewellery": "jewelry", "grey": "gray",
          "theatre": "theater", "centre": "center", "realise": "realize", "apologise": "apologize",
          "ok": "okay", "mum": "mom", "cosy": "cozy", "pyjamas": "pajamas"}



def wer(ref: str, hyp: str) -> float:
    r, h = norm_words(ref), norm_words(hyp)
    if not r:
        return 0.0 if not h else 1.0
    prev = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        cur = [i] + [0] * len(h)
        for j, hw in enumerate(h, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (rw != hw))
        prev = cur
    return prev[-1] / len(r)


def drama_prompt(line: dict) -> str:
    """Drama 3 prompt for one line: free-form bracketed direction, then the words."""
    d = (line.get("direction") or "").strip()
    if d and not d.startswith("["):
        d = f"[{d}]"
    return f"{d} {line['text']}".strip()


# ---------------------------------------------------------------- audio.cpp (Drama 3 runtime)
def audiocpp_env():
    """Environment for the audio.cpp binaries: its own shared libraries plus the bundled CUDA runtime."""
    env = dict(os.environ)
    libs = [str(VOICE / "bin" / "audiocpp"), str(VOICE / "bin" / "audiocpp" / "lib"), str(VOICE / "bin" / "cudart")]
    env["LD_LIBRARY_PATH"] = ":".join(libs + [env.get("LD_LIBRARY_PATH", "")])
    return env


def audiocpp_bin(name="audiocpp_cli") -> Path:
    for p in (VOICE / "bin" / "audiocpp").rglob(name):
        if p.is_file():
            return p
    raise FileNotFoundError(f"{name} not found under voice/bin/audiocpp (see RUN.md, step 0)")


def gpu_free_mib() -> int | None:
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=memory.total,memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
        total, used = [int(x) for x in o.split(",")]
        return total - used
    except Exception:
        return None


def ram_available_mib() -> int:
    for ln in Path("/proc/meminfo").read_text().splitlines():
        if ln.startswith("MemAvailable:"):
            return int(ln.split()[1]) // 1024
    return 0


if __name__ == "__main__":
    import collections
    ls = write_lines_json()
    print(len(ls), "lines ->", VOICE / "lines.json")
    print("by character:", dict(collections.Counter(l["character"] for l in ls)))
    print("by source:", dict(collections.Counter(l["source"] for l in ls)))
    print("with direction:", sum(1 for l in ls if l["direction"]))
