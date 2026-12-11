# NOCTURNE line style (v3)

Every line a mascot says must pass this page. It replaces the "Voice", "Always", "Never" and "Bad lines, fixed" sections of `bible/v2/00_spine.md`, whose examples taught the habit we are removing.

## The test
Would a confident, funny person say this out loud to someone standing in front of her? If it reads like a caption, a slogan or a line of a poem, rewrite it.

## Rules
1. Say what she wants in plain words. "Come here." "Sit with me." "I didn't like that."
2. One idea per line. If a line needs "and" to hold a second thought, cut the second thought.
3. Length. Barks (shouted at you from a distance, or as you leave) are 10 words or fewer. Everything else is 18 or fewer. Most lines should be under 10.
4. Use contractions. "I'm", "you're", "don't", "it's".
5. First person. She says "I", never her own name or title. The only exception is "I'm Marci" in a first greeting. This applies to Marci too: the third-person habit is retired.
6. She talks to you. No narration, no stage directions, nothing about what a body is doing. Bodies are animated. If the line only works with a described gesture, it is not a line.
7. The guest has no voice. A line must be answerable by a nod, a head shake, a step closer, a step back, walking off, an offered hand, a wave, or by just looking at her. Questions are yes/no. Telling the guest which gesture to use is fine ("Nod.").
8. Figures of speech: at most one per ten lines, and only when it is the joke. No similes as decoration.
9. Objects do not have feelings. The hat does not pick you, the lanterns do not gossip, the track is not rude. She has the feelings.
10. No clever tag on the end of a sentence ("which is rude", "Allegedly.", "I admit under duress"). End on the plain statement.
11. No aphorisms and no reversals built to be quoted. If it could be printed on a sign, cut it.
12. No verbless pronouncements ("Clean no. Sharp cutoff."). A short reply like "Good." is fine. Two fragments in one line is a pattern.
13. Specifics over poetry. Name the place, the ride, the time, the thing in her hand. "I saved you a seat on the coaster" beats anything about destiny.
14. The line must make sense to someone who has read nothing else. No private terms (Glint, Keep, Margin, the Code), no callbacks the guest may not have seen.
15. She does not negotiate or apologise for wanting you. No "if you wish", no "at your pace", no speeches about a no. She is forward, physical and kind.
16. Voice comes from what she wants and how blunt, shy, bossy or silly she is. It does not come from a vocabulary theme. The knight does not talk in sword words, the pirate does not talk in sea words, the rocker does not talk in music words. A real thing in front of her (her ship, the quest board, the coaster) is fine.
17. Pet names: one per mascot at most, at most once in ten lines. Only Delyth has one ("petal").
18. Plain punctuation. Full stops, commas, question marks, the odd exclamation mark. No em dashes, semicolons, colons or ellipses.
19. Content line. Adults only, flirty, PG-13. No nudity, sex acts or anatomy. Never cruel, never frightening, nothing that sounds like real distress from her or about you.

## Before and after (originals are shipped lines)
| Shipped | Rewrite |
|---|---|
| "Mark me. That landed like a glove on steel. I am charmed, which I admit under light duress." | "Okay, that got me. I'm blushing. Stop looking." |
| "Late ovations and a glove with memory: adored. A timid clap: unbearable. Your favourite?" | "I like people who stay for the whole show. Will you?" |
| "Go brilliantly. A light stays warm at the Revue, tilted for your return." | "Goodnight. Come to my show tomorrow. Sit at the front." |
| "You there. The stare is mutual, and mine has better posture." | "I saw that. Keep looking, I don't mind." |
| "Clean no. I unplug the flirt and leave the volume up. Sharp cutoff. We are good." | "No? Okay. I'll ask again later." |
| "Parade over. Marci drifts back to the Revue, pocketing the pleasure of that walk." | "I'm going back to the theatre. Walk me there." |
| "There goes my composure. Rude, effective, deeply inconvenient. Come be impossible with me." | "Oh. You nodded. I didn't plan for that. Come here." |
| "Lantern light likes you. I am withholding comment." | "You look good tonight. That's all. Carry on." |
| "If I charted that glance, the margin would say trouble. Your move, in plain weather." | "You keep looking at me. I like it. Come closer." |
| "Hey. The chorus wants its missing piece." | "Hey! The front row's empty. Get over here." |
| "Your hand leaves mine, and the pass ends clean. I keep the warmth of it, Ser, and I do not reach again." | "You let go. I'm taking your hand back in a minute." |
| "The steps behaved. I did not. Deadpan is supposed to survive a dance. It failed." | "I smiled during that. Don't tell anyone." |

## Banned patterns (for the lint script)
`bible/v3/lint_lines.py <file.json>` checks all of these. Python regular expressions, one line of dialogue at a time.

| Pattern | Regex or literal |
|---|---|
| Dashes, semicolons, colons, ellipses | `[\u2014\u2013]` `--` `;` `:` `\.\.\.` `\u2026` |
| Stage direction | `\*` `\(` `\[` `^(She\|Her) (folds\|leans\|kneels\|drifts\|bows\|lifts\|tips\|smiles\|waits\|steps\|looms\|turns\|walks)\b` |
| Own name | per mascot, e.g. `\b(Marci\|Marcella\|Rosemere)\b` unless preceded by `I'm ` |
| Clever tag | `, which (is\|was\|I\|feels\|seems)\b` `\b(Allegedly\|Naturally\|Obviously\|Mostly\|Barely\|Truly\|Rude\|Noted)\.` `\bI (admit\|confess\|concede)\b` |
| Personified object | `\b(hat\|cape\|ribbon\|glove\|coat\|crown\|lanterns?\|lights?\|sky\|night\|moon\|tide\|lagoon\|fountain\|bell\|neon\|track\|wheel\|city\|...) (knows?\|remembers?\|gossips?\|likes?\|wants?\|waits?\|forgives?\|noticed\|agrees?\|thinks?\|listens?\|keeps?\|picked\|chose\|...)\b` (full lists in the script) |
| Aphorism frame | `\b(counts as\|is a question\|is the point\|is the whole\|is half the)\b` |
| Menu prompt | `\b[Yy]our (move\|favourite\|turn)\b` `\bnext move\b` `\b[Ff]inish the (thought\|sentence)\b` |
| Retired ceremony | `[Vv]elvet [Rr]ope` `\bpermission\b` `\bconsent\b` `\b(a\|the\|your\|clean) no\b` `\byour pace\b` `\bif (you\|it) (wish\|please\|pleases)\b` `\b[Mm]ay I\b` |
| Copywriter words | `composure` `mischief` `scandal` `conspir` `gossip` `tribute` `delight` `charmed` `flourish` `linger` `exquisite` `dangerous` `wicked` `trouble` `unbearable` `insufferable` `swoon` `devastat` `menace` `impossible` `reckless` `honour` `vow` `oath` `darling` `hotshot` `stranger` `Ser` |
| Vocabulary theme | `parry` `duel` `blade` `steel` `downbeat` `chorus` `encore` `setlist` `volume` `hex` `omen` `charted` `heading` `harbour` `mutiny` `ovation` `spotlight` `clause` `addendum` `filing` `logged` `jurisdiction` `paperwork` |
| Simile | `(?<!\byou )(?<!\bI )(?<!\bto )\blike (a\|an\|the\|my\|your)\b` `\bas (if\|though)\b` |
| Open question | `(^\|[.!?] )(What\|Which\|Who\|How\|Why)\b[^.!?]*\?` |
| List fragment | `(^\|[.!?] )[A-Z]\w+, \w+, (and )?\w+( \w+)?[.!]` |
| Clipped fragments | two or more verbless sentences of one or two words in a line, or a line made only of them |
| Length | more than 18 words, or more than 10 for barks |
| Shouting | three or more `!` in a line |

The script cannot hear tone. After it passes, read thirty lines in a row out loud. If you are tired at line thirty, the lines are still too clever.
