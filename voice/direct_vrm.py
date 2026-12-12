#!/usr/bin/env python
"""Writes a direction for every VRM mascot line that has none into directions.json: her manner plus what is going on.
Edit a direction there by hand and it stays.   python direct_vrm.py && python render_lines.py --collect"""
import json, re, zlib
from voicelib import VOICE, collect_lines

MANNER = {
    "sunniva": ["breathless, beaming", "keen, a little too loud", "proud and eager", "bright, words tumbling"],
    "morwenna": ["close to laughing", "theatrical, delighted", "mischievous, chuckling", "grand, then giggling"],
    "erza": ["firm, warm underneath", "commanding, sure of it", "level, leaving no room", "blunt, then softer"],
    "jezza": ["cocky, grinning", "loud, sure she's winning", "brash, teasing", "swaggering, half cackling"],
    "juno": ["dry, quiet", "cool, exact", "low, deadpan", "restrained, kind underneath"],
    "wren": ["drowsy, amused", "slow, unhurried drawl", "lazy, warm", "half asleep, smiling"],
    "plush": ["giddy, bouncing", "squealing with joy", "sunny, giggling", "thrilled, affectionate"],
    "ottoline": ["regal, savouring it", "grand, pleased with herself", "imperious, purring", "stately, amused"],
    "wanderer": ["gentle, a shy breath", "soft, smiling", "warm, unhurried", "quiet, a little shy"],
}
WHAT = {
    "hug_start": "opening her arms", "hug_mid": "murmured close, mid hug", "hug_count": "counting, mid hug", "hug_wriggle": "holding on tighter",
    "hug_end": "letting go, contented", "let_go": "letting go at once, no hard feelings", "carry_start": "scooping you up", "carry_mid": "walking with you in her arms",
    "carry_wriggle": "steadying you as you wriggle", "carry_down": "setting you down", "drag_start": "taking your hand, off already",
    "drag_mid": "over her shoulder, towing you", "drag_heels": "pulling against your heels", "drag_end": "arriving, pleased", "place_start": "moving you where she wants you",
    "place_end": "stepping back to admire it", "pin_start": "leaning over you against a wall", "pin_mid": "close, low, leaning in", "pin_wriggle": "not budging, teasing",
    "pin_end": "straightening up, letting you go", "selfie": "squeezing in for a photo", "dance": "taking both your hands", "noticed_looking": "catching you looking",
    "walked_off": "calling after you", "come_back": "seeing you return", "ignored": "calling across, wanting your attention", "jealous": "pretending not to mind",
    "keepsake": "pressing a small gift on you", "stage": "pulling you into the show", "gift": "delighted by a present", "lead_start": "leading you by the hand",
    "tug_mine": "hauling on your arm", "tug_win": "triumphant", "tug_lose": "sulking, only half", "hands_start": "taking your hands", "hands_mid": "swinging your hand as you walk",
    "hands_end": "letting your hand go", "grouphug_start": "calling her friends over", "grouphug_mid": "squashed in a group hug", "groupcarry_start": "lifting you with her friends",
    "groupcarry_mid": "carrying you along together", "groupcarry_down": "setting you down together",
    "bark": "calling out to a passer-by", "greet_first": "meeting you for the first time", "greet_again": "glad you came back", "reply_a": "pleased by a yes",
    "reply_b": "patient, no hurry", "reply_c": "taking a no kindly", "bye": "saying goodbye", "walkoff": "calling after you as you leave",
    "arrive": "arriving somewhere pretty, alone with you", "close": "the evening ending, reluctant", "offer": "asking you out, hopeful", "yes": "overjoyed you said yes",
    "no": "taking a no kindly", "letgo": "noticing you let go of her hand", "farewell": "saying goodnight", "secret": "whispering a secret", "flirt": "flirting openly",
    "vow": "serious for once, tender", "answering": "answering you, close by", "date": "alone with you, curious", "talk": "in conversation, close by",
}


def what(ln):
    c, k = ln["context"], ln["id"]
    m = re.match(r"moment (\w+)", c)
    if m:
        return WHAT.get(m.group(1), "close up, playful")
    if "answering" in c:
        return WHAT["answering"]
    m = re.match(r"greeting \w+?_(bark|greet_first|greet_again|reply_[abc]|bye|walkoff)", c)
    if m:
        return WHAT[m.group(1)]
    if "_barks_" in k:
        return WHAT["bark"]
    last = c.split()[-1]
    return WHAT.get(last) or WHAT.get(last.split("_")[0]) or WHAT["date" if c.startswith("date") else "talk"]


path = VOICE / "directions.json"
d = json.loads(path.read_text(encoding="utf-8"))
n = 0
for ln in collect_lines():
    if ln["source"] != "vrm" or d.get(ln["id"]):
        continue
    m = MANNER[ln["character"]]
    d[ln["id"]] = f"[{m[zlib.crc32(ln['id'].encode()) % len(m)]}, {what(ln)}]"
    n += 1
path.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(n, "directions written")
