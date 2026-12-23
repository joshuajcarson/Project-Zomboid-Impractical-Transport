# Stilts: design notes (issue #7)

Status: built and tested in the game (`check_stilts` and `check_stride` in `smoke_test.py`). How they feel is for a person: `docs/human-testing-queue.md`. The numbers live in the `Stilts` profile in the Lua.

## Choice: worn, like the skates
Worn item in the shoes slot (`ImpracticalTransport.Stilts`, profile `worn = true`). Reasons: nothing is held (hands stay free for flapping balance arms and for the other held transports' rules), and the skates path already does everything needed (skinned clothing model, Lua profile, gait clips, anim nodes, smoke test). A held model could not show poles on the feet at all.
- Model (`tools/blender/stilts_model.py`): per leg a foot-rest plate, a wooden pole `RAISE` (0.35 units, about 0.7 m) long with a rubber tip, a strut up the outside of the shin and two straps. Foot rest, pole and lower strut are skinned to the foot bone, upper strut and straps to the calf bone. The icon is drawn pixel by pixel in the same script.
- Gait (`tools/blender/stilts_gait.py`): the whole rider is lifted by `RAISE`, legs almost straight, short high steps, wide stance, the body rocks 6 degrees side to side, arms out and flapping. Clips: `Bob_StiltsWalk`, `Bob_StiltsWalkRun`, each in tiers T1 and T2 (0.6x and 0.3x travel), and `Bob_StiltsIdle` (a slow sway). Travel is baked in: walk 0.55 tiles/s, run 0.8 (bare walking is about 1.45).
- Nodes: `tools/make_gait_nodes.py` entry `Stilts` (walk, run, sprint, idle), no coast.
- Lua profile: slower than walking, stumble 0.025 per second fresh (a fall every 40 s, more when winded, 3x running, 4x sprinting), higher endurance drain, and `groundPow = 2`: the ground table is squared for stilts, so grass is 0.81, dirt 0.72, snow 0.30, sand 0.25, water 0.09 for speed, and the fall chance is squared the same way (sand 6x, water 9x). Paved ground is neutral. Bushes and trees still multiply the trip chance by 4.

## Limits, stated plainly
The character cannot become taller in the engine. The raise is an animation offset only (the pelvis and feet in the clip are lifted, the rest of the character keeps its real position):
- Collision and hit box: unchanged, zombies and bullets treat the rider as normal height. The engine lets them through every door; the Lua makes them hit their head on the frame (`tall`).
- The raised body is drawn above its square, so it can overlap walls, roofs and the tile above while it walks next to them, and can be drawn through upper floor edges. Shadows stay on the ground.
- Climbing: a low fence is one tall step with its own clips (`strides`, nodes `climbfence/over_stilts*`), and a window always ends in a fall. On stairs and high fences the game's own clips play without the raise, so the character visibly drops to the ground for them.
- Camera: not moved. A 0.7 m raise is small against the isometric view, but the head goes up the screen by that much.
- Only a worn item: wearing other shoes at the same time is refused by the shoes slot.
- The walk sway is baked into the clip; the rider does not really lose balance, the falls come from the Lua stumble chance.
