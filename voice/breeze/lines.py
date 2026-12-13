"""What is to be said, by whom and in what mood. Shared by render.py and finish.py (both environments have what it needs)."""
import hashlib, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; VOICE = HERE.parent
sys.path.insert(0, str(VOICE))
from voicelib import collect_lines
REFS = VOICE / "refs" / "breeze"; TAKES = VOICE / "takes_breeze"
CAST = {k: v for k, v in json.loads((HERE / "voices.json").read_text()).items() if not k.startswith("_")}
CHOICE = json.loads((REFS / "choices.json").read_text()) if (REFS / "choices.json").exists() else {}
MOODS = [  # the first that fits the end of the id; said close by unless it says otherwise
    (r"hunted", "Shouting excitedly in the middle of a chase."),
    (r"bark|noticedlooking|noticed_looking", "Calling out playfully to somebody walking past, inviting them over."),
    (r"walkedoff|walked_off|walkoff|letgo|let_go", "Calling after somebody who is leaving, mock offended."),
    (r"wriggle|heels|bounce", "Amused, straining a little, holding on to somebody who is wriggling."),
    (r"tug", "Pulling hard in a tug of war, competitive, with effort in the voice."),
    (r"hug(start|_start)|carry(start|_start)|drag(start|_start)|grouphugstart|groupcarrystart|smush_start", "Excited and warm, grabbing hold of somebody."),
    (r"hug|wrap|handsmid|hands|smush", "Very close, tender and cosy, speaking quietly into somebody's ear."),
    (r"carry|drag|groupcarry", "Cheerful and a little out of breath, on the move."),
    (r"hide|steps|dance|cheer", "Excited and playful, in the middle of a game."),
    (r"jealous|ignored", "Jealous and pouting, half joking."),
    (r"vow|secret|stroll|seen|listened|nook|evening", "Soft, sincere and intimate, a quiet confession."),
    (r"flirt|bold|sweet|photo|wheel|offer", "Flirtatious and close, smiling."),
    (r"pin", "Close, face to face, playful and intent."),
]


def mood(id_):
    t = id_.lower()
    return next((m for rx, m in MOODS if re.search(rx, t)), "Natural, lively conversation, full of character.")


def lines(only=None):
    """One per character and words: [{id, character, text, spoken, mood, key}]."""
    out, seen = [], set()
    for l in collect_lines():
        c = l["character"]
        if c not in CAST or re.match(r"(pa|show)_", l["id"]) or (only and c not in only) or (c, l["text"]) in seen: continue
        seen.add((c, l["text"]))
        spoken = re.sub(r"\b(Mwah ha ha|Ha ha ha|Ha ha|Teehee)\b", r"(laugh) \1", l["text"], count=1)
        key = hashlib.sha1(f"{l['text']}|{CHOICE.get(c, {}).get('from')}".encode()).hexdigest()[:8]
        out.append({"id": l["id"], "character": c, "text": l["text"], "spoken": spoken, "mood": mood(l["id"]), "key": key})
    return out


def take(l, k):
    return TAKES / l["character"] / f"{l['key']}_t{k}.wav"
