# How the mod works (developer notes)

## How a transport works (no Java, no real vehicles)
It follows the pattern of the Bicycle and Kick Scooter workshop mods: an **item** plus **animation nodes** plus a little **client Lua**. The pogo stick, tricycle and unicycle are held in both hands; the roller skates and stilts are worn in the shoes slot.
- `media/scripts/ImpracticalTransport_items.txt`: the items. Their names and tooltips are in `media/lua/shared/Translate/EN/`.
- `media/scripts/ImpracticalTransport_models.txt`: the models and where the held ones attach to the hand (`Bip01_Prop1`). Placement formula: a model point `p` ends up at `offset + rotate(p)` in the hand's frame (X right, Y forward, Z up in the idle pose). Worn models are skinned to the skeleton instead (`media/clothing`, `media/fileGuidTable.xml`).
- `media/AnimSets/player/*/*.xml` (idle, movement, run, sprint, the turning folders, actions, climbfence, bumped for the falls, getup, sitonground and its neighbours for resting, emote for the game's signs on a held ride, maskingleft for aiming on stilts and skates and small actions on stilts): nodes that play only while the Lua's variables say so (`PogoActive`, `PogoTier`, ...). `tools/make_gait_nodes.py` writes all of them; its header explains the variables, and `check_repo.py` fails when they differ from what it writes. The one hand-made node is `bumped/fall_stilts.xml`. Their priorities (80 to 90) stay just below those of the Bicycle mod (100 and up).
- `media/lua/client/ImpracticalTransport.lua`: sets those variables every tick from the item in hand or on the feet. It also does the endurance drain, the ground table, rain, slips, falls, fences, door frames, stairs, the glide of the skates and their falls in a fight, the noise zombies hear, and blocks aiming and shoving while a transport is held (aiming not while sitting on the ground, or nobody could look around); with a zombie near, a rider who tries either, or is bitten, drops it instead (`blockFighting`). The only thing saved with the character is the best time without falling per ride, in the character's mod data (`ImpracticalTransportBest`): keep its shape, or players lose their records.
- `media/lua/client/ImpracticalTransportZombies.lua`: a player who died infected on stilts. Sets `StiltsZombie` on the zombie for the nodes in `AnimSets/zombie` (written by `tools/make_gait_nodes.py`), and makes it fall at doorways; nothing else does. With several players the game shows a risen player without clothes to everybody but the one who died: such a client asks the server what it wears of ours (`zombieWears`), and a fall is passed on to all (`zombieFalls`), both in `media/lua/server/ImpracticalTransportServerZombies.lua`.
- `media/lua/client/ImpracticalTransportActions.lua`: the game's timed actions that go differently for a rider: putting a transport away, taking something else in hand, putting clothes on, anything that moves the arms, reading, eating and drinking on the move, getting into a car.
- `media/lua/client/ImpracticalTransportPickUp.lua`: the interact key on a held ride (lay it down) or beside one (pick it up and go). The timed action that lays it down is in `lua/shared/TimedActions`, as the server runs it too.
- `media/lua/client/ImpracticalTransportSounds.lua`: what every ride sounds like, and the horn. `ImpracticalTransportOptions.lua`: the sliders on the Mods page of the game's options.
- `media/lua/server/ImpracticalTransportEndurance.lua`: takes the endurance a ride costs.
- `media/lua/server/ImpracticalTransportLoot.lua` and `ImpracticalTransportPlaced.lua`: where the items are found ([docs/design/acquisition.md](../design/acquisition.md)). The second one marks a finished place in the square's own mod data (`ImpracticalTransportPlaced`), saved in the same chunk file as the item; the world's mod data of the same name holds the marks of older saves and is still read. Keep both names, or places get their item again.
- `media/scripts/ImpracticalTransport_sounds.txt`: the sounds, cut from open recordings by `tools/make_sounds.py` (credits beside them in `media/sound/CREDITS.txt`). An event in the nodes sets `RideStep` at the right moment of each clip and the client Lua plays the sound. `ImpracticalTransport_floor_sounds.txt` and the `_smooth`, `_soft` and `_carpet` files are the same sounds on other floors, made by `tools/make_floor_sounds.py`: run it again after a change to a ride's sound or volume.

**Speed** comes from which clip plays: the travel is baked into the clip's `Translation_Data` track, unevenly, so that a hop carries the rider through the air and a push speeds the skates up (`surge` in `rig.py`). Each gait has slower clips (tiers), and the Lua picks the tier from tiredness, ground and whatever slows vanilla walking. The nodes play their clips at the variable `RideSpeed`, from the sandbox setting (`sandbox-options.txt`) and the load the rider carries ([docs/research/engine-notes.md](../research/engine-notes.md)). **Muscle strain** is counted by the client and put on the player by the server together with the endurance (`ImpracticalTransportEndurance.lua`). Fitness, Sprinting and Strength experience need nothing from us: the game gives them for running, on a ride as on foot.

**Multiplayer**: every client works out its own rider. Others see the ride because the anim variables are on the engine's sync list (`addVariableToSyncList`): they are sent when they change and repeated every 5 seconds for players who come near later. The one ride for two is the pushed tricycle: the friend's game judges who is behind whom and sets `TrikePushes` (the rider's name) and `TrikePushing` (heave, walk or Run), and the rider's game answers with `TrikePushed` and rolls; at the end `TrikePushed` is the place where it stopped. Variables arrive at once, positions up to a second late, so both games keep the pair at arm's length every tick: the friend goes along with the tricycle they see, also for the moment it still rolls after they let go, and the rider's game puts its copy of the friend behind the rider. Endurance belongs to the server, so its cost is sent there once a second. A replaced `new` of a timed action must keep vanilla's parameter names, or the server cannot rebuild the action.

**Getting on and off**: a held transport plays its mount clip when it is equipped and again after every fall, and its dismount clip while it is unequipped or something else is taken in hand. While any other action keeps the rider busy it is out of sight until the arms are back (`updateSight`), and mounted again afterwards. During a fall the rider is off it; the vehicle lies beside them until the get-up clip (`Bob_<Name>GetUp`) takes it up. Sitting on the ground works alike (`Bob_<Name>Rest{In,,Out}`), but the tricycle is sat on, so nobody gets on it afterwards (`staysOn`). On a chair or a bed, and on the side-step to one, a held ride is out of sight (`onSeat`), and the rider mounts again after standing up. What a seated rider does meanwhile they do with the left arm (`actions/busy_*`) and the ride stays in sight, unless the action shows something in the hands or ends with an event of its own clip (`doesSeated`). The stilts are worn and still have such clips (`mountSeconds` in the profile): up from the belly when they are put on and, as `getup/clamber_stilts`, after a fall; after sitting or lying down `climb_stilts` follows the game's own get-up, from standing on the floor; and back down when they are taken off, after which `getup_stilts` plays the game's own get-up. An action ordered on the way up waits until the rider stands (`isClimbingUp`).

**Adding a transport** (most of these give no error when forgotten). `tricycle.py` + `tricycle_ride.py` are the example for a held one, `skates_model.py` + `skates_glide.py` for a worn one.
- Model and clips: a model script and a clip script in `tools/blender/`, its fall in `falls.py`, its turn in `turns.py`, a row in `RIDES` of `colours.py`.
- Nodes: `TRANSPORTS` and `FALLS` in `make_gait_nodes.py`, for a held one also the two lists of names below them (getting up, resting).
- Scripts: item, model entries, name and tooltip in `Translate/EN`; a worn one also its clothing XML and `fileGuidTable.xml`. The icon in `scripts/asset_allowlist.txt`.
- Lua: a profile in `ImpracticalTransport.lua`, `HELD` in `ImpracticalTransportLooks.lua` for a held one, a loot row.
- Sound: `SOUNDS` in `make_sounds.py`, who recorded it and the licence in `media/sound/CREDITS.txt` and `NOTICE.md`, a line in `scripts/asset_allowlist.txt`, the sound script, then `make_floor_sounds.py` (`AXLE` there if the sound comes from the axle); `STEP_SOUND` in `ImpracticalTransportSounds.lua` (without it the ride is silent), and `QUICK` there if its steps come fast.
- Checks: one of its own in `smoke_test.py`, and the lists of rides in `smoke_test.py` (`ITEMS`, and by hand in `check_let_go`, `check_sounds` and `stage_play`), `game.py` (`WORN`), `check_repo.py` (looks), `ground_speed.py`, `compare_sounds.py` and `pose_preview.py`.

## Assets are generated by scripts (Blender 4.1, headless)
Run any of them with `"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe" -b -P tools/blender/<script>.py`. They write into `Contents/`.
- `meshkit.py`: the modelling kit: low-poly parts, paints, the bake (one weathered 256 px texture per model), the mesh data for the `.X` file and the icon.
- `pogo_stick.py`, `tricycle.py`, `unicycle.py`, `skates_model.py`, `stilts_model.py`: the models.
- `colours.py`: looks B, C and D of every model (textures and icons only; look A is the model script's). Run it after a change to a model: it stops if the exported mesh is not from the same shape. How an item gets its look: `lua/shared/ImpracticalTransportLooks.lua`.
- `rig.py`: the survivor posed with two-bone arms and legs, the held model kept in place or put at an exact spot (`place_model`), the pace tiers. The clip scripts are written on it.
- `pogo_hop.py`, `tricycle_ride.py`, `unicycle_ride.py`, `skates_glide.py`, `stilts_gait.py`, `falls.py`, `turns.py`: the clips.
- `clipio.py`: writes clips and skinned (worn) models. `zomboid_x.py`: reads the game's text `.X` files. The armature rest is the **skin bind pose** (T-pose), not the frames' first pose; keep that, it is what makes vanilla clips look right.
- `pose_preview.py`: renders the shipped models alone and on a mannequin posed by the shipped clips, with the real attachment values. Needs no game install; also runs with `bpy` from PyPI. Use it after any model, clip or attachment change.
- `poster.py`: the picture in the game's mod list (`42/poster.png`) and `preview.png`, a render of the five shipped models. Run it after a model changes.

A pose offset given to `Bip01` is in the frame of its parent `Dummy01`, which is turned 90 degrees about x: "back" there is "up" in the world. `Rig.standing` handles it.

## Testing
`scripts/smoke_test.py` (its header lists the stages) uses the launch, login and channel code of the `project-zomboid-rl-based-players` repo (set `PZ_RL_REPO` if it is not at `C:\bench\project-zomboid-rl-based-players`). With `play --keep` it leaves the game open for the helpers below. Stop everything afterwards with that repo's `scripts/cleanup.py`; its `--keep-server` stops the server too, so do not use it.

| Script | For |
|---|---|
| `game.py` | the module every live helper is written on: bot, teleport, give, ride, measure, real keys |
| `two_players.py` | starts a second client beside the open game test and checks pushing, icons, aiming on stilts and a zombie on stilts as both players see them; inside `with friend():` the helpers of `game.py` talk to the second player. By hand: not part of the gate |
| `live.py` | one bot, server or chat command, or a teleport to a test place |
| `shoot.py` | screenshots, bursts, contact sheets, gifs |
| `check_visuals.py` | films mounting, riding, slips, falls and dismounting, as contact sheets and as GIFs to send to the owner; anywhere, also in snow |
| `film_vanilla.py` | films the base game's own moves (falls, climbs, sitting, looting), to compare ours with; its list says which goes beside which of ours |
| `compare_sounds.py` | measures our sounds beside the game's own (loudness, how often, pitch, a picture) and writes both as .wav; needs the game's files and numpy, not a running game |
| `ground_speed.py` | every transport on every ground class, measured against expected |
| `real_keys_speed.py` | walk, run and sprint with real keys, with extra weight if wanted |
| `attach_tune.py` | tries attachment values live (below) |
| `find_ground.py`, `find_rooms.py` | real map squares of a ground class, rooms by name; read the game's map files, no game running |
| `terrain_classes.py` | which floor tiles the Lua's ground table matches; run it after editing the table |
| `loot_vanilla_report.py` | vanilla loot weights next to ours |
| `pc.py` | memory, disk, leftover test programs and worktrees; `clean` deletes finished worktrees and old test pictures; every game test also starts its watch, which closes the test games before memory runs out |
| `gate.py` | records on GitHub what a commit has passed; `main` requires it |
| `check_poses.py` | finds poses no body can take in the clips (feet, knees, elbows, wrists, joints that snap), and turning clips older than their idle pose; part of the static checks. Faults that have an issue are listed in its `KNOWN`; the line goes when the clip is mended |
| `check_repo.py`, `check_assets.py` | static checks, game-asset leak check |
| `package.py`, `upload.py` | release folder, upload to the Workshop ([release.md](release.md)) |

The bot's own commands are in `scripts/smoke_bot.lua`, each with a comment.

**Testing on another kind of ground**: run `find_ground.py <class>`, put a good strip in `test_places.json`, then `live.py go <place>`, which also counts the ground the mod sees there. `smokeground` forces a ground class wherever the rider is: enough for speeds, but it cannot show a wrong entry in the ground table.

Traps
- The server checksums scripts, so any mod edit needs a full server boot.
- Items must be added server-side (`/additem`) and hands changed only by real equip and unequip actions, or client and server disagree and nothing can be equipped.
- The game test has a world of its own, `impractical`, on the RL harness's server, made without any zombies (`write_world`; the owner's idea). Zombies killed two testers, one of them in god mode, and `game.teleport` still clears them. Spawning some for a test does not work there. A dead tester gets a new life under the same name from the death screen (`smokelife`). A player who dies infected does rise there: that is how `check_zombie` gets its zombie.
- A bot argument with a double quote runs but is never acknowledged.
- A tester's name can be in the game once: restart a client only after the old one is closed ("User is already connected"). Two clients with different names do run at once if about 26 GB of memory (RAM and page file, see `pc.py`) is free: give the second its own data folder with `PZ_RL_CLIENT_CACHE` and copy `.pzclient/mods` into it.
- A timed action started from Lua ends at once for an admin; `smokeuse` switches that off. Items only the client knows are refused by the server, and the action with them.

**The lost-animation bug** (the game now and then fails to load a clip, and a rider whose clip is gone is stuck): `smoke_test.py play --lose` makes it happen by removing a clip from the client's copy. `updateLostClips` in the Lua notices it, goes on with another tier's clips or lets the player walk, hands a fall over to the game's own fall, and logs `lost the animation of <node>`.

**Other mods**: `PZ_EXTRA_MODS` (see `smoke_test.py`) loads them next to ours.

What a person should judge is in `docs/human-testing-queue.md`.

## Live attachment tuner (2026-11-01)
The tuner changes all four looks at once; the winner's numbers go into all four model blocks (`X_3d`, `_B`, `_C`, `_D`), and `check_repo.py` compares them. The game lets Lua edit a model script's attachment in memory: `getScriptManager():getModelScript("Base.<Model>"):getAttachmentById("Bip01_Prop1")` returns an object whose `getOffset()` and `getRotate()` are mutable `Vector3f`s (the vanilla debug attachment editor, `media/lua/client/DebugUIs/AttachmentEditorUI.lua`, edits the same ones). Verified: changing them moves the held model on screen immediately, no reboot. Tools: bot command `smokeattach|<Model>|ox,oy,oz,rx,ry,rz` (no values = log current) and `python scripts/attach_tune.py <Item> <Model> "<variant>" ...` which equips the item and makes a contact sheet (one row per variant, the four screen facings) in `previews/tune.png`. Values live in memory only; copy the winner into `ImpracticalTransport_models.txt`. Calibration rounds drop from a 10 minute boot each to about 15 seconds per variant.
