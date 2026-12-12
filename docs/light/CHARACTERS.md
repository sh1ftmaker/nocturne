# Characters: plush, and lit by the park

**2026-12-12: the fleece texture (the nap) is out.** It read as blotches and dirt on skin, white cloth and armour. Do not put a
grain over the mascots' own pictures again. The light, the soft edge and the shadows stay; what is said about the nap below is history.

Every mascot (VRM or old GLB) and every guest (the instanced crowd, its physical copies, the guest's own body) is one
kind of surface: cloth with a nap, lit only by what reaches the place where it stands.

| what | where |
|---|---|
| the cloth: nap picture, the shader edit, which material is what | `web/src/people/cloth.js` |
| the light on it: `NK_CHARACTER` in the light grid's shader | `web/src/core/lighting.js` |
| whatever a VRM brings (glTF or MToon) turned into it at load | `web/src/people/vrmLoad.js` `dressMesh` |
| the shadow at everybody's feet | `web/src/people/shade.js` (mascots: `modules/lights.js`, crowd: `modules/guests.js`) |

## The cloth

- **Nap.** One 256 px tiling picture, drawn at start from 9,000 short fibres (no file): slope, height, a faint mottle. It is
  laid on in the rest pose in metres (0.15 m a tile), on the two planes the surface faces most, so texture coordinates do
  not matter (Tripo cuts them into hundreds of islands), there are no seams, and it stays put as she moves. It bends the
  normal, darkens the gaps between tufts and lightens the tips. It fades out with the size of a pixel, some 6 m away.
- **No shine on cloth**, skin or hair. What the file's own maps call metal, or smooth (gems, glass, lacquer, polished
  leather: roughness under about 0.3), keeps its highlights from the four brightest lamps and a small reflection, dimmed
  and tinted to the place.
- **Fuzzy edge.** Lamps behind and beside her shine through the pile along her outline, in their own colours.
- **Which is which** goes by material name (`KINDS` in `cloth.js`): eyes, lashes, lips (`FaceDetail`): no cloth; `HeadSkin`:
  a shallow nap; hair; leather; chains and gems; everything else is fleece.

Knobs, in a mascot's entry in `people/vrmCast.js`, by material name or `'*'`:

```js
// steel 0..1: for a file without metal maps (Erza), how much the greys of this material are armour, not cloth
cloth: { Outfit: { cloth: 0.8, nap: 1.2, fuzz: 1 }, '*': { nap: 0.8 } }
// cloth 0..1 how much of it is cloth; nap depth; fuzz of the edge; face 0..1 light it never goes without; metal 0..1
```

For all of them at once, live from the console: `(await import('./src/people/cloth.js')).PILE.value.set(relief, contrast, fuzz, all)`.

## The light

Nothing on a character is a light of its own. The fill that keeps faces readable, the fuzzy edge and the reflections all
scale with the lamps, the bounce map and the land's ambient at that spot, so she is dark where the park is dark.
Less light comes from below, near the ground and between the tufts. Light from lamps at arm's length rolls off, so white
stays cloth. Coloured light is drawn back a little towards her own colours, most on a face (`face`).
`uniforms.uNkChar`: rgb the fill where the park is bright, w the strength of the edge.

Guests must all use `GUEST_CLOTH` (`people/figures.js`): an instanced guest and its physical copy swap in plain sight.

## Shadows

The lamps have no shadow maps and the moon's holds only fixed scenery. `lights.from(x, y, z, out)` says from which side
most lamp light comes, how one-sided it is and how high; `shade.js` draws a dark spot under the soles and a soft shape
lying away from those lamps. All mascots are one draw call, the whole crowd another.

## Cost

Measured on an RTX 4090 that was also busy with other work (so +-0.5 ms), 1280 x 720, 15 VRM mascots and the crowd in the
Circuit; before is the MToon / glTF mix with sheen:

| | medium before | medium after | low before | low after |
|---|---|---|---|---|
| frame, everybody | 6.6 ms | 7.3 ms | 6.7 ms | 5.9 ms |
| frame, no mascots | 4.7 ms | 4.5 ms | 4.1 ms | 4.3 ms |
| draw calls | 461 | 453 | 410 | 406 |
| shader programs in the park | 159 | 153 | 161 | 156 |

One mascot filling most of a 4096 x 2304 picture: 0.6 to 0.8 ms before and after. The nap's two texture reads pay for
themselves: the sheen, the toon pass and the reflections on cloth are gone. Textures: one of 256 px.

A mascot's first sight: 5 to 20 ms (it was some 50): her shaders are compiled (mostly shared: a newcomer brings none)
and her textures sent to the card, one a frame, before she steps out. Pictures over 2048 px are halved
on the way (Orla and both Erzas came with three or four of 4096 px each): all the mascots' textures together take 0.8 GB
on the card instead of 1.6.

## Real shadows on the ground (people/cast.js)

Everybody near the camera (the guest's own figure, mascots, physical guests, the crowd) is drawn once more per frame, flattened onto the ground away from ONE
lamp, into a picture of the ground seen from above (2048, phone 1024; 40 m, phone 28 m across). `modules/post.js` darkens the ground with it, so the lit
materials need no texture for it (an iPhone's 16 are all taken) and their shader text stays as it is.

- The lamp: `ctx.lights.lampAt()`, a place between the lamps around, weighted by strength cubed: one lamp's shadow nearly everywhere, and it swings to the next
  one while somebody walks. It follows with 3.5 / s on top of that.
- Mascots cast with their coarse copy (`people/farbody.js`), at most 16 bodies with a skeleton (phone 8); a crowd type is one draw call.
- The shadow lies on ground within half a metre of the feet's height; it does not climb walls. Further off, and with `?cast=0`, the soft shape of `people/shade.js` stays.
- Cost, measured in the crowded court at 1920 x 1080: 0.1 ms of graphics time on the desktop. Not timed on a phone.
- The player's figure has a picture of its own (1024, phone 768, for 8 m: about 1 cm a pixel), sharp at the feet and softer with the distance.
- Nobody with a real shadow has the soft patch at the feet as well.
