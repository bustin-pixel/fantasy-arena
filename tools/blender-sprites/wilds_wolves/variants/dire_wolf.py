"""The Wilds' DIRE WOLF (unit id dire_wolf): a RECOLOUR of the approved Spirit Wolf, by the owner's own request.
The body, the poses, the clips and the markings ARE the Spirit Wolf's: this file loads the table next to it (wolf.py, a
byte-identical copy of ../druid_beasts/variants/wolf.py) and replaces nothing but colours -- the outline, the ramps, the
eyes. scratch/proof.cjs checks the result against the game's wolf_* files, pixel by pixel.

COLOURS  (the data's #5b6470 / #c7ccd4) a colder, darker slate pelt; the saddle, the hackles and the tail's back go near
black (the Spirit Wolf's are only a shade darker than his flanks: this is what tells the two apart first); the belly,
throat and muzzle are a dull grey, not white; a neutral near-black outline, not the spirit's green; dull amber eyes.
Every NEW colour stands for exactly one OLD colour, so the proof can also show that no tone boundary moved.

It has one clip the Spirit Wolf has not: the LEAP (out/dire_wolf/enter/, facing e and w), how it enters the battle."""
import os
import runpy

_W = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wolf.py"))
V, paint = dict(_W["V"]), _W["paint"]

V.update(
    id="dire_wolf",
    current={},
    outline="0e0f13",
    ramps=dict(  # shadow, base, light, highlight
        fur=("2c313a", "3a414c", "4d5664", "6c7684"),
        furdk=("101115", "1a1c21", "23262c", "33373f"),          # saddle, hackles, the back of the tail
        furdp=("101115", "1a1c21", "23262c", "33373f"),
        pale=("444a54", "646a73", "828891", "a1a7b0"),
        nose=("08080b", "101015", "2a2830", "2a2830"),
        claw=("6c7079", "8f949c", "c7ccd4", "c7ccd4"),
        mouth=("4f2a26", "4f2a26", "4f2a26", "4f2a26"),
        teeth=("a7a89f", "d6d7cd", "d6d7cd", "d6d7cd"),
        earin=("2c1f22", "2c1f22", "2c1f22", "2c1f22"),
    ),
    eye=("d8a03c", "8a5c1f"),
    trail=("444b56", "8f949c", "c7ccd4"),
)

# ---- the leap: out of hiding and down among the fighters. The game carries the picture through the air; here the body only
# flies in place (in the air its lowest point stands on the ground row: frames named in "air").
V["extra"] = dict(leap=dict(dirs=("e", "w"), cell=80, air=(3, 4, 5), per_row=4, frames=[
    # 0 crouched low in hiding, the head down, the eyes ahead
    dict(bzu=-0.300, p_z=1, c_z=-1, head=(0.0, -0.13, -0.27), h=(0, 5, 0), jaw=-8, ears=(34, 34), tail=(0.0, 20.0),
         paws=dict(fl=(0, -0.10, 0), fr=(0, -0.10, 0), hl=(0, -0.05, 0), hr=(0, -0.05, 0))),
    # 1 it gathers: the weight goes back, the rump sinks
    dict(bzu=-0.300, by=0.10, rise=9, p=(0, -4, 0), head=(0.0, 0.0, -0.20), h=(0, 4, 0), jaw=-6, ears=(44, 44), tail=(0.0, 10.0),
         paws=dict(fl=(0, 0.00, 0), fr=(0, 0.00, 0), hl=(0, -0.05, 0), hr=(0, -0.05, 0))),
    # 2 launching: the hind legs drive, the forelegs are off the ground
    dict(bzu=0.02, by=-0.08, rise=27, head=(0.0, -0.10, -0.09), h=(0, 22, 0), jaw=8, ears=(48, 48), tail=(0.0, -6.0),
         paws=dict(fl=(0, 0.02, 0.62, 55), fr=(0, -0.06, 0.52, 55), hl=(0, 0.06, 0), hr=(0, 0.06, 0))),
    # 3 rising, stretched
    dict(bzu=0.20, by=-0.05, rise=17, head=(0.0, -0.13, -0.12), h=(0, 13, 0), jaw=14, ears=(50, 50), tail=(0.0, 22.0),
         paws=dict(fl=(0, -0.24, 0.72, 30), fr=(0, -0.22, 0.62, 30), hl=(0, 0.42, 0.18, 105), hr=(0, 0.42, 0.10, 105))),
    # 4 the full stretch
    dict(bzu=0.20, by=-0.03, rise=1, head=(0.0, -0.13, -0.15), h=(0, 5, 0), jaw=22, ears=(50, 50), tail=(0.0, 48.0),
         paws=dict(fl=(0, -0.38, 0.46, 10), fr=(0, -0.36, 0.36, 10), hl=(0, 0.42, 0.42, 110), hr=(0, 0.42, 0.34, 110))),
    # 5 coming down, the forelegs reaching for the ground
    dict(bzu=0.20, by=0.0, rise=-15, head=(0.0, -0.10, -0.11), h=(0, -8, 0), jaw=26, ears=(46, 46), tail=(0.0, 58.0),
         paws=dict(fl=(0, -0.28, 0.06, -6), fr=(0, -0.22, 0.00, -6), hl=(0, 0.26, 0.66, 95), hr=(0, 0.26, 0.58, 95))),
    # 6 landed: the front low, the rump high, taking it up
    dict(bzu=-0.06, by=-0.02, rise=-17, c_z=-1, head=(0.0, -0.07, -0.13), h=(0, -8, 0), jaw=12, ears=(30, 30), tail=(0.0, 38.0),
         paws=dict(fl=(0, -0.10, 0), fr=(0, -0.10, 0), hl=(0, -0.04, 0), hr=(0, -0.04, 0))),
    None]))
