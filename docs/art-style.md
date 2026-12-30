# Art Style and Visual Fidelity

Goal: each mob, boss, item icon, and pack icon must be the closest possible 1:1 match to its
Terraria sprite, translated into Minecraft's blocky 3D style.

## Rules

1. **Reference:** use the current Desktop 1.4.x sprite from the Terraria Wiki (`terraria.wiki.gg`)
   as the single visual reference. Do not add sprite files to this repo.
2. **Palettes:** sample exact RGB values from the reference sprite. Keep the highlight, midtone,
   shadow, and outline colors the same as the sprite. Use the tables below.
3. **Silhouette:** the front view of the model must match the sprite outline. Use several cubes
   for stepped shapes: domes, spheres, tendrils, wings, mandibles, and crown points.
4. **Pixel scale:** map 1 logical Terraria pixel to texture pixels on the front face. Paint the
   front face first, then paint all other faces with the same palette.
5. **Face features:** paint eyes, teeth, veins, stripes, and gems on the face that looks forward
   in-game. Paint both head faces when the head can turn (skill rule).
6. **No additions:** do not add eyes, mouths, or faces that the sprite does not have.
7. **Item icons:** 16x16 icons recreate the Terraria item sprite pixel for pixel where the canvas
   allows it.
8. **Pack icons:** 256x256 recreation of the Blue Slime sprite on a dark background
   (`tools/gen_pack_icon.py`, 16x11 logical pixels at x16 scale).
9. **Bosses:** 1:1 silhouette and signature details. Do not simplify boss shapes.

Terraria sprites use 2x2 pixel blocks. The logical sprite grid is half the PNG size
(for example, Blue Slime 32x22 px = 16x11 logical pixels).

## Model patterns

- **Slimes (Blue, Green, King Slime):** three stacked cubes form the stepped dome. Opaque `entity` material.
- **Procedural box mobs (Demon Eye, Servant of Cthulhu, Cave Bat, Hornet):** several boxes with
  hand-painted faces from the sprite palette. Opaque `entity` material.
- **Cutout slab mobs (Eater of Souls, Crimera, Antlion, Eye of Cthulhu):** one box whose front face
  is the logical sprite grid (transparent outside the silhouette) and whose back face is the mirrored
  sprite. Sides, top, and bottom are shaded from the sprite rows. `entity_alphatest` material.
- **Bosses:** King Slime uses the slime dome rig at 4x scale with a gold crown; Eye of Cthulhu uses
  the cutout slab with two textures (phase 1 and phase 2).

## Reference palettes (sampled 2026-12-30)

### Slimes

The slime sprite is fully opaque. Use the opaque `entity` material and opaque pixels. A translucent
variant (`entity_alphablend`, body alpha 0.85) is optional and needs an iOS depth-sorting check.

| Color | Blue Slime | Green Slime |
|---|---|---|
| Outline | `#0A1C42` | `#123A19` |
| Shadow | `#143884` | `#247433` |
| Base | `#1A49AC` | `#2F9842` |
| Light | `#205AD4` | `#3ABB52` |
| Highlight | `#4074E2` | `#57CB6C` |

Sprite shape (logical 16x11): flat-topped stepped dome. Top cap is 6 px wide (columns 5-10).
The body steps out to the full 16 px width at the middle rows. The base is 12 px wide (columns
2-13). Outline is 1 px on all exposed edges. The highlight patch sits at the upper right; the
shadow sits at the lower left and base corners. **No eyes or mouth.**

### Demon Eye

| Part | Colors |
|---|---|
| Sclera | `#F5F5F5`, `#E6E6E6`, `#D7D7D7`, `#BEBEBE` |
| Sclera shadow | `#A0A0A0`, `#767676`, `#323232` |
| Outline | `#141414`, `#080808` |
| Veins, tendrils | `#DC1C1C`, `#EB5F5F`, `#B52525`, `#9D2929`, `#7D2323`, `#651D1D`, `#360909` |
| Iris | `#3D44C7`, `#5F38B8`, `#5534A8`, `#4D2F99`, `#2D329B` |
| Pupil | `#080A2D`, `#202371`, `#281F45` |

Sprite (37x22 px): eyeball that faces left. White sclera with red veins, red iris ring, purple-blue
iris, dark navy pupil. A red jagged nerve tail trails to the right (behind the eye).

### Cave Bat

| Part | Colors |
|---|---|
| Dark | `#001D2E`, `#002438`, `#002E4A` |
| Mid | `#003758`, `#004166` |
| Wing highlight | `#006299`, `#177FBA` |
| Eyes and fangs | `#FFFFFF` |

Sprite (28x24 px): dark navy bat with wings spread in a V. Mid-blue membrane highlights. White
eyes and fangs at the head. The bat is blue-black, not brown.

### Antlion

| Part | Colors |
|---|---|
| Outline | `#363317`, `#1D2010` |
| Dark brown | `#362407`, `#52240A`, `#4B320C` |
| Body orange | `#A43B0C`, `#D15D1A`, `#E3651C`, `#E88536` |
| Gold and tan | `#C39318`, `#BAA854`, `#D3C66F`, `#DFDB93`, `#EAAD53`, `#F1DC8E` |
| Mandibles | `#F8EEC9`, `#DFDB93` |
| Eyes | `#FD1C20` with `#5C0002` ring |

Sprite (36x60 px): front-facing insect. Two large curved cream mandibles rise from the top like
pincers. Orange-brown head with two red eyes. Segmented orange-tan abdomen with pale highlights
and a dark olive outline. Small legs at the base.

### Hornet

| Part | Colors |
|---|---|
| Outline | `#38111D`, `#10091D` |
| Head and thorax | `#591C35`, `#7E2B4F`, `#A0517A`, `#D17F93`, `#EEB19C` |
| Abdomen | `#4E220A`, `#964316`, `#B96B17`, `#DF9B25`, `#CFCD43` |
| Wings | `#496D89`, `#6D90AB`, `#95AFC1`, `#BEDAD8` |
| Eyes | `#20394C`, `#332159` |

Sprite (44x38 px): pink head and thorax with large dark-blue eyes and a pink antenna. Striped
orange and amber abdomen with a yellow stripe (`#CFCD43`) and a stinger at the tip. Pale blue
wings on top.

### Eater of Souls

| Part | Colors |
|---|---|
| Outline and dark plum | `#2D2517`, `#291B1D`, `#141414`, `#432F31`, `#3B292B` |
| Body mauve | `#5E4C4E`, `#745E61`, `#927679`, `#7F5B5B` |
| Olive green | `#3E4436`, `#586842`, `#759149`, `#737F21`, `#889626`, `#93A62A` |
| Horns and legs | `#86724A`, `#5A4C32`, `#5A681A` |
| Teeth | `#B9A57F` |

Sprite (42x78 px): front-facing. Pointed mauve head with olive-green horns on top (tallest at the
center). Two small green eyes. Wide mouth with cream teeth and a dark interior. Olive-green
tendrils on both sides and brown-olive legs at the bottom.

### Crimera

| Part | Colors |
|---|---|
| Outline | `#2B0004`, `#370E0A`, `#460303` |
| Body red-brown | `#521C16`, `#6C261D`, `#762A23`, `#8A372B` |
| Light red | `#9A4440`, `#A94F4A`, `#C16053`, `#D4958D`, `#C6ACA8` |
| Red accents | `#A31623`, `#750D16` |

Sprite (38x76 px): front-facing red insect-like flyer. Pointed top, segmented body, three pairs of
spiky legs at the sides, and two front pincers at the bottom. No large eye.

### King Slime (boss)

| Part | Colors |
|---|---|
| Gel | `#4E88FF`, `#4C8AEB`, `#4878DF`, `#5396FF`, `#59A4FE`, `#79A5FA` |
| Gel outline and shadow | `#202C44`, `#2B5EA6` |
| Ninja silhouette inside gel | `#3D93D9`, `#518CEC`, `#487DEB` |
| Crown gold | `#E4C44A`, `#FFE275` highlight, `#CAA121`, `#A58205`, `#6B5500` |
| Crown outline | `#3D3000` |
| Gems | Red `#A62A32`, `#F16D64`, `#761C37`; green `#1D7650`, `#124E48`, `#3DD955`; blue `#3D93D9` |

Sprite (166x152 px): giant blue slime dome. Gold crown with 5 points: one tall center point, two
medium points, and two outer horn points. Gems: large red oval in the center, one green gem on each
side, one blue gem further out, and small red gems on the outer edges. A ninja silhouette shows
through the translucent gel in the center.

### Eye of Cthulhu (boss)

| Part | Colors |
|---|---|
| Sclera | `#F5F5F5`, `#E6E6E6`, `#D7D7D7` |
| Sclera shadow | `#A0A0A0`, `#767676`, `#323232` |
| Outline | `#141414`, `#080A2D` |
| Flesh, veins, tendrils | `#E52F2F`, `#DC1C1C`, `#EB5F5F`, `#B52525`, `#9C2222`, `#8C1E1E`, `#7D2323`, `#651D1D`, `#360909` |
| Iris | `#545AD8`, `#4346CB`, `#3D44C7`, `#3731B5`, `#392A96`, `#381892`, `#202371` |
| Pupil | `#080A2D` |
| Teeth (phase 2) | `#B9A57F`, `#86724A`, `#5A4C32`, `#403624` |

Phase 1 (110x162 px): large white eyeball with red veins and gray shading at the lower left. A red
flesh crown at the top with 5-6 long red tendrils that rise straight up. Blue iris with a dark
pupil at the lower front.

Phase 2 (110x146 px): the lower front opens into a wide mouth with two rows of long curved teeth.
The iris is gone. The top tendrils and veined sclera stay the same.
