#!/usr/bin/env python3
"""Front (and back) modelling references for the five mascots, generated in parallel.

Usage: gen_mascots.py front|back
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFS = f"{ROOT}/art/refs"
OUT = f"{ROOT}/art/concepts"

COMMON = ("full-body 3D-modelling reference of an adult theme-park walkaround mascot character, "
          "a tall adult woman performer in a soft plush anime mascot suit with a large sculpted "
          "anime head, fleece skin texture, real fabric costume. ")
POSE = ("Pose: straight-on front view, symmetrical A-pose, arms held 40 degrees away from the "
        "body, hands empty, fingers slightly apart, legs straight and clearly separated with a "
        "visible gap, feet flat. Hair and any coat or skirt stay behind and clear of the arms and "
        "legs. Plain flat white background, soft even studio light, no floor shadow, no props, no "
        "text, whole figure inside the frame, portrait aspect ratio.")

CHARS = {
    "roxy": (["7_roxy_selfie.webp", "2_velvet_circuit.webp"],
             "Design: punk rockstar. Spiky hot-pink high ponytail with blonde and violet streaks, "
             "violet eyes, fanged grin, studded choker with gold lightning charm, goggles pushed up "
             "on the hair, black leather bustier with pink lacing, cropped open black-and-magenta "
             "jacket, black shorts with studded belts, fishnet stockings, fingerless gloves, chunky "
             "black buckled boots with pink lightning bolts."),
    "witch": (["3_hexwood.webp"],
              "Design: enchantress witch. Long wavy crimson hair swept behind the shoulders, wine-red "
              "eyes, small fang, wide-brimmed deep purple witch hat with gold filigree and a red gem, "
              "elegant purple-and-gold corset gown with a sweetheart neckline, skirt short at the "
              "front and open so both legs are visible, longer only at the back, black stockings, "
              "long black gloves, purple heeled ankle boots."),
    "pirate": (["4_sirens_lagoon.webp"],
               "Design: pirate captain. Long wavy teal hair swept behind, blue-violet eyes, crimson "
               "tricorn hat with gold trim and a skull emblem and red ribbon, crimson long coat with "
               "gold epaulettes open at the front with tails behind the legs, white ruffled "
               "sweetheart blouse, brown leather corset with gold buckles, short black skirt, dark "
               "thigh-high stockings, black gloves, brown buckled captain boots."),
    "princess": (["4_sirens_lagoon.webp"],
                 "Design: cabaret princess. Big pink ringlet twin curls, rose-pink eyes, one gold "
                 "crown with ruby gems, a rose in the hair, pink-and-cream satin ballgown with gold "
                 "chain trim and a sweetheart neckline, ruffled skirt short above the knees at the "
                 "front with a longer train only behind, white long gloves, white stockings, pink "
                 "heeled shoes with bows."),
}
KNIGHT_BACK_NOTE = "knight"


def gen(job):
    name, kind = job
    if kind == "front":
        refs, design = CHARS[name]
        prompt = COMMON + design + " " + POSE
        ref_args = [x for r in refs for x in ("--ref", f"{REFS}/{r}")]
    else:
        prompt = ("The attached image is the front view of a mascot character reference. Draw the "
                  "BACK view of exactly the same character, same A-pose, same proportions, same "
                  "scale and framing, seen from directly behind (no face visible). Plain flat white "
                  "background, no floor shadow, no text, portrait aspect ratio.")
        ref_args = ["--ref", f"{OUT}/{name}_front.jpg"]
    r = subprocess.run([sys.executable, f"{ROOT}/tools/gen_image.py", f"{OUT}/{name}_{kind}.jpg",
                        prompt, *ref_args], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()[-600:]


kind = sys.argv[1]
names = list(CHARS) + (["knight"] if kind == "back" else [])
with ThreadPoolExecutor(5) as ex:
    for line in ex.map(gen, [(n, kind) for n in names]):
        print(line)
