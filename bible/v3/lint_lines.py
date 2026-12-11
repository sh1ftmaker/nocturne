#!/usr/bin/env python3
"""Lint spoken lines against bible/v3/STYLE.md. Usage: lint.py lines_sample.json"""
import json,re,sys
NAMES={"knight":r"Solina|Dame|Varrow","roxy":r"Fenna|Rask","witch":r"Delyth|Glynn","pirate":r"Nima|Corsen|the Captain","princess":r"Marci|Marcella|Rosemere","valkyrie":r"Revna|Harth"}
OBJ=r"(hat|brim|cape|ribbons?|gloves?|mittens?|coat|crown|gown|dress|armou?r|goggles|guitar|lanterns?|lamps?|lights?|sky|night|evening|moon|stars?|tide|lagoon|sea|water|fountain|bell|marble|neon|chandeliers?|spotlight|sword|board|track|wheel|carousel|ship|boat|room|carpet|city|park|castle|steps|stage|crowd|music|song|silence|quiet)"
VERB=r"(knows?|remembers?|gossips?|likes?|loves?|wants?|waits?|forgives?|noticed|notices?|agrees?|approves?|says?|thinks?|listens?|hears?|keeps?|forgets?|misses|missed|picked|chose|decides?|is jealous|has opinions|owes?|blush\w*|sulks?|behave[sd]?|votes?|takes? notes)"
BAN=[
("dash",r"[—–]|--"),("semicolon",r";"),("colon",r":"),("ellipsis",r"\.\.\.|…"),
("stage direction",r"\*|\(|\[|^(She|Her) (folds|leans|kneels|drifts|bows|curtsies|lifts|tips|smiles|laughs|waits|steps|looms|taps|turns|walks)\b"),
("clever tag",r", which (is|was|I|feels|seems)\b|\b(Allegedly|Naturally|Obviously|Mostly|Barely|Truly|Rude|Noted|Tragic)\.(\s|$)|\bI (admit|confess|concede)\b|under (light )?duress"),
("personified object",r"\b"+OBJ+r" "+VERB+r"\b"),
("aphorism frame",r"\b(counts as|is a question|is the point|is the whole|is half the|is how you|the kind of|there is a difference between)\b|\b(Nothing|Nobody|Everyone|Every \w+|Some \w+) (ever |always |never )\w+"),
("menu prompt",r"\b[Yy]our (move|favourite|turn)\b|\bnext move\b|\b[Ff]inish the (thought|sentence)\b"),
("retired ceremony",r"\b[Vv]elvet [Rr]ope\b|\bpermission\b|\bconsent\b|\b(a|the|your|clean) no\b|\b(at )?your pace\b|\bif (you|it) (wish|please|pleases)\b|\bmay I\b|\bMay I\b"),
("copywriter word",r"\b(composure|mischief|scandal\w*|conspir\w*|gossip\w*|tribute|delight\w*|charmed|flourish\w*|linger\w*|exquisite|delicious\w*|dangerous\w*|wicked\w*|trouble|unbearable|insufferable|implicat\w*|verdict|evidence|allegedly|swoon\w*|devastat\w*|ruinous|menace|impossible|reckless|honou?r\w*|vow\w*|oath\w*|darling|hotshot|stranger|Ser)\b"),
("vocabulary theme",r"\b(parry|duel|blade|steel|fenc\w+|downbeat|chorus|encore|setlist|riff|volume|hex\w*|spell|omen|charted|heading|harbou?r|lee side|mutiny|plunder|ovation|curtain call|spotlight|clause|addendum|filing|filed|logged|logging|jurisdiction|paperwork|on the record)\b"),
("simile",r"(?<!\byou )(?<!\bI )(?<!\bto )\blike (a|an|the|my|your)\b|\bas (if|though)\b"),
("wh-question",r"(^|[.!?] )(What|Which|Who|How|Why)\b[^.!?]*\?"),
("list fragment",r"(^|[.!?] )[A-Z]\w+, \w+, (and )?\w+( \w+)?[.!]"),
("double exclamation",r"!.*!.*!|!!"),
]
OK1=set("hi hello hey yes no nope okay fine good stay sit stop up again mine done there right ready night goodnight scared kidding finally please hush wow hi! well oh nod back already too slow not yet".split())
BARKS={"noticed_looking","walked_off"}
IMP=set("come go sit stay hold look wave nod stop get pick grab hug keep lean stand mind fix excuse continue follow watch take put give let try wait walk run row ride clap listen".split())
def is_fragment(s):
    """A sentence of one or two words with no verb: 'Clean no.' 'Sharp cutoff.' 'Front row.'"""
    w=[x.strip(".,!?").lower() for x in s.split()]
    if len(w)>2 or s.endswith("?") or "'" in s: return False
    if w[0] in IMP or all(x in OK1 for x in w): return False
    return True
def sentences(t): return [s for s in re.split(r"(?<=[.!?])\s+",t.strip()) if s]
def check(mid,sit,text):
    e=[]
    for name,rx in BAN:
        if re.search(rx,text): e.append(name)
    own=re.sub(r"\bI'm ("+NAMES[mid]+r")\b","",text)
    if re.search(r"\b("+NAMES[mid]+r")\b",own): e.append("own name")
    n=len(text.split()); lim=10 if sit in BARKS else 18
    if n>lim: e.append(f"too long ({n}>{lim})")
    fr=[s for s in sentences(text) if is_fragment(s)]
    if len(fr)>=2 or (fr and len(fr)==len(sentences(text))): e.append("clipped fragments "+" / ".join(fr))
    if not re.search(r"[.!?]$",text): e.append("no end punctuation")
    return e
def main(p):
    d=json.load(open(p)); bad=0; tot=0; sim=0; pet=0
    for mid,rows in d.items():
        figs=0
        for r in rows:
            tot+=1; e=check(mid,r["situation"],r["text"])
            if e: bad+=1; print(f"FAIL {mid}/{r['situation']}: {r['text']}\n     -> {', '.join(e)}")
        if len(rows)!=30: print("COUNT",mid,len(rows)); bad+=1
        sits={r["situation"] for r in rows}
        if len(sits)<10: print("SITUATIONS",mid,len(sits)); bad+=1
    texts=[r["text"] for v in d.values() for r in v]
    dup=len(texts)-len(set(texts))
    print(f"{tot} lines, {bad} failing, {dup} duplicates, mean {sum(len(t.split()) for t in texts)/tot:.1f} words")
    return 1 if bad or dup else 0
if __name__=="__main__": sys.exit(main(sys.argv[1]))
