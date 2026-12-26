# Roller skates: design notes and backlog

Status: built and tested in the game (`check_skates`, `check_hazards` and `check_snow` in `smoke_test.py`), with a model on the feet. The numbers live in the `RollerSkates` profile in the Lua.

## Direction from the user (2026-11-01)
Skates may eventually be faster and more efficient than walking on streets, but must be extremely bad everywhere else, and must interfere with other actions (driving, climbing or vaulting fences, using the other impractical transports). So the skates are a trade, not a flat penalty, unlike the held transports which are strictly worse than walking.

## Backlog: other ways skates can be a net negative (only where it makes physical sense)
Each item says how it could be done. Built (see the `RollerSkates` profile in the Lua): 1, 2 (rain only), 3 (stairs only), 4, 5 (not the driving itself), 6 (on pavement; sneaking works, by the owner's wish, and is as loud), 7 (own swings, shoves and stomps). Not built: the rest.
1. **Surface table (extends the ground table already in the Lua).** Hard smooth ground (asphalt, concrete, tile, wood floors): faster than walking (a speed above 1, clip tier faster than the walk clip). Everything else: much worse than walking (grass, dirt, sand, gravel, mud, snow, shallow water: slow tier plus a high trip chance). Needs faster skating clips (an extra tier above T0) and a classification of "smooth" labels (the Lua already prints unclassified ground labels once).
2. **Wet and bad pavement.** Rain, cracks, debris: more slips. Dry road is the only good case.
3. **Stairs, ramps, curbs, door thresholds.** Stairs: refuse to climb or always fall; curbs and thresholds: a trip chance when crossing between ground types or through doorways.
4. **Fences, windows, climbing, vaulting.** Block the action with a message ("take your skates off") or make it a guaranteed fall; hook the vanilla climb/vault timed actions the same way the unequip wrapper hooks `ISUnequipAction`.
5. **Driving and other transports.** Entering a vehicle with skates on: slow or a stumble; driving: harder (hook the vehicle enter action, maybe a steering or braking penalty through vehicle variables); the held transports (pogo, tricycle, unicycle) cannot be used with skates or stilts on, nor the other way round: refused with a word (`refuseSecond`, #72).
6. **Noise.** Rolling on pavement is loud: add a sound (`addSound`) while moving so zombies are drawn in; no sneaking, no stealth.
7. **Fighting.** Melee and shoving while on skates cause a stumble; being hit knocks the rider over more easily; no kicking or stomping.
8. **Load.** Heavy packs or injured legs raise the fall chance sharply (the encumbrance check already exists in the harness).
9. **Feet.** No shoe protection while the skates are on (glass, bites to the feet if the game models it); skates are heavy to carry.
10. **Turning.** A wide turning circle (limit how fast the facing can change) and falls on sharp turns.
11. **Items on the ground and corpses.** Rolling over loot piles, corpses or small objects trips the rider.
Open design questions for later: how much faster than walking on streets (a small edge, say 1.2x walking, keeps the joke), whether there is any way to turn the skates "off" without taking them off.

## Stopping is hard (user request): BUILT 2026-11-01 (plan A works)
Result: idle-state clips DO move the player through their Translation_Data (skates glide an extra 0.4 to 0.9 tiles after the stop order; bare walking glides 0). The Lua sets `SkatesCoast` when movement stops, the idle `coast_skates` node plays `Bob_SkateCoast` (decaying travel keys, clipio takes a list of (frame, distance)), and stopping can end in a fall (`stopFall`: 5 percent walking, 25 percent running, though with real keys the game has already forgotten the run, so players get the 5, scaled by tiredness and ground; 2 falls in 30 stops in the harness).
