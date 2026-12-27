# Human testing queue

Work down the list. Each item says what to do, what a pass looks like, and what to tell me if it fails. Tick the box and add a note in the Result column; I read this file when you say you are done.
Setup for all of them: boot with `python scripts/smoke_test.py play --keep` (the tester ends up in the open field with god mode, clean needs, noon, dry weather), or use your own save with `/additem "<you>" ImpracticalTransport.<Item>` as admin. To face the camera press S (the character faces world southeast); to face right press D (northeast), left A, away W. Pure south or east shows a 3/4 view.

Items: `PogoStick`, `Tricycle`, `Unicycle`, `RollerSkates`, `Stilts`.

What I already checked in game (2026-11-01, screenshots, so you can skip the obvious): the unicycle with the rider facing the screen has a vertical wheel and fork and an upright rider (A1 looks fixed), both arms out (A4), legs beside the tyre without pedals (A3), the mount goes stand, hand on the seat, then settles on the saddle (A5, the final arm looked bent up from behind: check it from the front), the dismount shows the unicycle swinging in the hand while it is put away (A6). The pedal direction (A2) is clockwise by the clip's maths but I could not read it from 10 fps frames, so it is yours to confirm. The smoke test passes for all three transports. The game is left running with the unicycle equipped.

## Loot run: toy stores to walk into (2026-12-24)
For a playthrough where you find the rides like any player. As admin, paste the command into the chat: it puts you outside a door. Expect zombies, most of all in the malls. A shelf is filled once, when somebody first comes near, so pick a place your save has never been to: one you visited before the mod was on has none on its shelves.

| Place | Command | Inside | Rides seen on the shelves of the test save |
|---|---|---|---|
| Toy store on the street, Louisville (easiest) | `/teleportto 12586,1311,0` | The door is right there; a unicycle always lies inside | 21 of 49 shelves and counters |
| Toy store, Riverside | `/teleportto 6478,5311,0` | The door is right there; a pogo stick always lies inside | Not counted: that save was there before the mod |
| Mall, Brandenburg | `/teleportto 2003,6373,0` | A hall; the toy store is at 2009,6367, a gift shop beside it; a pogo stick always lies inside | 6 of 22, gift shop 6 of 19 |
| Mall south of Louisville, west | `/teleportto 13347,3041,0` | A hall; toy store at 13328,3046, sports store beside it | 13 of 47, sports store 6 of 40 |
| Mall south of Louisville, big | `/teleportto 13932,5744,0` | The food court; toy store at 13923,5788, about 45 squares south; a unicycle always lies inside | 7 of 29 |

| # | What to check | Pass looks like | Result |
|---|---------------|-----------------|--------|
| L1 | Loot one toy store without looking anything up | You find a ride or two and it feels like luck, not like a warehouse. Tell me if it is too many: about 1 shelf in 3 had one | |
| L2 | Take what you find and leave on it | You notice by yourself how to get on, and want to | |

## On stilts (2026-12-25)
New: the legs stay up while the game's own clips move the arms. How it feels at full speed, and what a second player sees, nobody has judged.

| # | What to check | Pass looks like | Result |
|---|---------------|-----------------|--------|
| S1 | Fight: a bat, a knife next to a zombie, a shotgun fired and racked, a reload; tap the aim quickly; walk backwards and sideways while aiming | The rider stays up, no bobbing, the feet do not slide badly | |
| S2 | The same with a second player watching, also with a torch in the left hand and on stairs | They see the rider on the stilts too, not sunk into the ground | |
| S3 | Turn on the spot, slowly and quickly | Small steps, not a spin on fixed poles | |
| S4 | Change a jacket, take a bat in hand, move something into the bag, turn round in the middle of it | Stays up, the arms do not jerk; tell me if the sliding turn bothers you | |
| S5 | Take several things out of a counter and a high shelf, then lay something on the floor and at once take something from the counter | Stays up at the counter and the shelf; tell me if the short bob at the floor bothers you | |
| S6 | Put them on and order something else on the way up | The climb ends first; tell me if the wait annoys you, above all with a gun | |

## Round 4 (2026-12-21): first release
The harness has no sound. The owner has heard the sounds in files, not in the game. Everything below was seen working in game or in the logs; what is asked is how it feels.

| # | Item | What to check | Pass looks like | Result |
|---|------|---------------|-----------------|--------|
| R1 | All | Each ride's sound, near and from a second player's screen | Funny for ten minutes, not annoying after thirty; else tell me louder, quieter, rarer | |
| R2 | Tricycle | The horn (Q) | Sounds like a sad bulb horn; zombies come | |
| R4 | Pogo, tricycle, unicycle | Read a book and eat while riding | Book or food in the left hand; falls about three times as often | |
| R5 | Stilts | Walk at a low fence; walk through a house; get into a car | Steps over, bonks at every door, never fits | |
| R6 | Skates | Climb a fence or window, get into a car | Falls sometimes (about 4, 5 and 3.5 in 10) | |
| R7 | All | Options, Mods: volume, sound frequency, fall rate 0 and 300 | Labels readable, takes effect | |
| R8 | All | Two people on two PCs, one joining late | Each sees the other's ride, falls and reading, and hears it | |
| R9 | All | Turn on the spot with the mouse | The ride turns with the rider, no sliding | |
| R10 | Skates | Stairs up and down, and a fight with a zombie or two | A tumble on about 6 flights in 10 and after about 1 swing in 7: funny, not a death sentence | |
| R11 | All, skates most | Ride in the rain, on a road and on grass | Clearly more falls on a wet road | |
| R12 | Skates | Skate down a street past zombies | They hear the wheels from about 20 tiles, not on grass | |
| R13 | Pogo stick | Get on, stand still, hop, get off | Feet on the pads and hands at the grips the whole time; one smooth motion on and off | |
| R14 | Skates | Skate on a road, then on sand or snow | Leans into it like a skater; on sand a ridiculous struggle | |
| R15 | Skates | Skate and run on a road | Shoulders and arms swing loosely; nothing looks like a board | |
| R16 | Stilts | Put them on, walk, take them off | Clambers up from the belly, wobbles, and goes back down the same way; funny, not too slow (about 3 and 5 s) | |
| R17 | Skates, any ride | A winter save with snow on the ground | Slow on snow, also on a snowy road; skates struggle | |
| R18 | Pogo, tricycle, unicycle, skates | Fall off each | Somersault onto the back; over backwards with the feet up; teetering, then flat on the face; side splits, then onto the belly. The rider gets up without a jump. Funny, and not too long with zombies near? | |
| R19 | All | Ride for more than ten seconds, then fall | "N seconds without falling!", and "Personal best!" when it beats the last best on that ride. Still known after leaving and joining again? | |
| R20 | Pogo, tricycle, unicycle | Fall with zombies near | About five seconds until riding again: tense, not unfair | |
| R21 | Skates | The side splits | The moment they sit there is long enough to laugh, not longer | |
| R22 | Unicycle | Ride at full speed on a road | No tick in the right elbow any more | |
| R23 | All | The thud and the groan of a fall | Heard when the body hits the ground, not before or after | |
| R24 | Tricycle, two players | On two PCs, with sound: a friend walks, then runs at your back; steer a slow curve, stop, fall; a third player watches | All see the hands on your shoulders; it starts and stops when you expect it; the falls are funny, not annoying | |
| R25 | Stilts | Step over a low fence; get up and down; fall and get up | Each leg swings stiffly round the side and over the fence, still funny; tell me if a pole goes through the fence so that you notice; the palms are on the ground while pushing up | |
| R26 | Tricycle | Pedal, and let a friend push | Elbows bent, toes in line with the leg | |
| R27 | All | Fall and get up again | The somersault, the falling tree and the splits are as good as before | |
| R28 | Tricycle, two players, the friend's screen | Push at a walk and at a run for 20 tiles, let go five times; let go and at once walk the other way | Your hands stay on the rider; the tricycle neither jerks ahead nor slides sideways; letting go feels like letting go, though you roll along to the stop; you are not dragged along for too long | |
| R29 | Tricycle, two players | Ten minutes of running pushes | A fall about every 12 s is still funny, not a nuisance | |
| R30 | All five, with sound | Five minutes each, walking and running, with the real recordings | Mechanical, not electronic, easy to live with. Stilts and unicycle: some taps and creaks are three times as strong as others, natural or uneven? | |
| R31 | Tricycle, with sound | One squeak a turn; then running; then pushed by a friend | Still loud enough to be funny; no squeak sounds like a beep | |
| R32 | Skates, with sound | Run on a road for a minute, let go of the keys | No knock that you recognise each time; the rolling dies away with the glide, which is twice as long as it was | |
| R33 | Pogo stick, with sound | Ten minutes at full volume | The rattle goes with the push-off; funny, not tiring | |
| R34 | Tricycle, with sound | The horn beside zombies; the game's Sound slider at 0, half and full | A small sad horn, still loud enough; rides and horn follow the slider | |
| R35 | Stilts | Sit down on a chair, a bed and the ground, and stand up again | Standing up and then climbing back onto the stilts reads as one thing; not annoying when you rest often | |
| R36 | Pogo, tricycle, unicycle | Honk or bounce until zombies come, then aim, shove, or let one bite | The ride drops beside you at once and you can fight: a bad start, but a chance | |
| R37 | All | Ride at normal speed for five minutes, then run | Tiring, but slowly: half of what it was | |
| R38 | Tricycle | Pedal and run, seen from the front | The upper body works along with the legs; loose, not drunk | |
| R39 | All | Sneak (C) standing and moving | Slightly hunched, still funny, same speed and loudness | |
| R40 | Skates | Aim, step about, swing | Small rolling steps; a fall only after a swing | |
| R41 | Pogo, tricycle, unicycle | Sit down on the ground, wait, then walk off | Slumped over the handlebar; the other two lie beside you and are picked up again. Tell me if getting up is too slow with zombies near (about 1 s, then getting on) | |
| R42 | Pogo, tricycle, unicycle, with sound | Sit down on the ground | The sound of sitting down fits what you see; none on the tricycle | |
| R43 | All, with sound | Ride from the street into a house, over a carpet, out on grass | An echo indoors, nearly nothing on carpet, dull on grass; clearly slower on carpet. On grass still loud enough to be funny; the echo under the skates not tiring | |
| R44 | Pogo, tricycle, unicycle | Sit on the ground, then drop or move an item | The ride stays; the left hand goes to the lap and back without a jerk | |
| R45 | Tricycle, pogo, with sound | Ride back and forth between road and grass | No double squeak or bounce, no gap in the rhythm | |
| R46 | Stilts, a death | Die infected on stilts, meet the zombie with a new character; let it follow you through a door | It walks tall, bows down to bite, falls flat at the doorway, clambers up; the stilts can be looted once | |
| R47 | Stilts, a zombie on them | Knock it down with a bat, from the front and from behind; lead it through three doorways in a row; listen to it behind you | It topples from its full height every time, never sinks first; still funny the third time; plain footsteps do not sound wrong; the thud comes when the body lands | |
| R48 | All five, colours | Loot a toy store; use, drop and place what you find; save and load | Four looks each, the same in the hand, on the ground and as the icon; rides you already had keep their colour | |

## Round 3 (2026-12-21): new models and the fixes after them, seen in game by the harness only
| # | Item | What to check | Pass looks like | Result |
|---|------|---------------|-----------------|--------|
| M1 | All | Textures | Paint, rust and rubber sit on the right parts. If a model looks scrambled, the texture is upside down: tell me | |
| M2 | All | Style next to vanilla items and cars, held and on the ground | Fits in: not too clean, too bright or too detailed | |
| M3 | Tricycle | Rider's place, riding and during a slip | Sitting on the seat, hands on the swept-back grips, feet beside the front hub | |
| M4 | Skates | Boots on the feet, walking and coasting, with a few different trousers | Toes and toe stop point forward; no bare foot poking through; not too chunky | |
| M5 | Unicycle, tricycle | The wheels are solid discs now, since the game cannot turn spokes | Looks like a wheel, not like a plate | |
| M6 | All | Inventory icons, skates included | Recognisable | |
| M7 | Pogo, tricycle, unicycle | Fall, get up and get on again; also put it away and swap one for another | Climbs on each time, feet on the ground when getting off, nothing pops | |
| M8 | Unicycle, tricycle, pogo | How often you slip and fall while walking (the rates were far too low until now) | Annoying in a funny way, not constant: the unicycle wobbles about every 7 s on dirt | |
| M9 | Stilts | New weathered model, and the fall | Straps and foot plates sit on the legs | |

## Round 2 (2026-11-01 after your round 1 notes): what I changed, please re-test these
I checked uprightness myself at the four real screen facings (SE, NE, SW, NW) with the rider at rest: all three held models are now upright (`previews/calibration/tilt.png`; cause: the held-item bone is rolled 16.8 degrees about the rider's forward axis, measured in Blender and found by a six-variant sweep in game; the pogo's old 102 was also wrong, 90 is upright). The smoke test passes for all three transports.
- A1, A3, A7, A9, A10: tilt fixed as above. A9 also: tricycle seat much lower, hips down, torso leaning back, hands up on the bars (adult on a child's toy).
- A4 (unicycle arms): reach shortened to stop the right elbow popping, arms now drift gently, and the rest pose has a slow arm drift too.
- A1 (unicycle saddle): thinner and narrower. A12: unicycle icon redrawn side-on and tilted.
- A8: tricycle pedals now go clockwise like the unicycle (A2 passed).
- B2 (tricycle slip): now the rider and trike tip back about the rear axle (front wheel up) while the torso tilts back, then settle; about 1 in 4 slips tips into a backwards fall (more when running or winded). B3: falls now come from this.
- B4 (unicycle): the wobble no longer spins the feet faster; it is a lurch with flailing arms at half pace about every 10 s, and a real fall about every 50 s (more when running). B5: pogo rate left at one per 80 s as you asked; test for longer than a minute.
New since: A6 dismount and a new tricycle mount/dismount: the unequip action no longer plays the vanilla pick-up; the rider steps off, the unicycle or tricycle stays on the ground, and the item is taken away when the action ends (about 1.1 s); mounting the tricycle steps the rider onto the seat (please re-test A5/A6 for both, and say if the step-off feels too quick). Still not done: (old A6 note removed), roller skates (worn), sprint question B7, ground types and weight (C1-C3, I will test those in the harness).

## A. Looks (stand still, then walk in each direction; face the screen with S)

| # | Item | What to check | Pass looks like | Result |
|---|------|---------------|-----------------|--------|
| A1 | Unicycle | Upright when facing the screen (S) | Wheel and saddle straight up and down, rider not leaning to one side (fix: attachment `rotate 102 180 0`) | [FAIL - wheel to seat at impossible angle, left foot inside wheel, right foot floating, seat is overly blocky and wide and should be thiner] |
| A2 | Unicycle | Pedal direction going right (D) | Legs turn clockwise seen from the screen's side: the top of the circle moves forward | [PASS - feet rotate in correct direction] |
| A3 | Unicycle | Legs against the wheel | Feet ride close beside the tyre, no pedals or cranks | [FAIL - Reuse A1 image. Feet look to be where they should be, but whole unicycle at wrong angle. ] |
| A4 | Unicycle | Arms | Both arms out for balance while riding | [FAIL - A1 image for rest, no gif available for animation. At rest the arms are wide which is fine. In motion, the right arm elbow appears to have a tick where it pops back for no reason. Some sort of gentle non-jerky motion in the arms would be good instead of perfectly still] |
| A5 | Unicycle | Mount (equip it) | Stand, right hand on the seat, then the arm goes out, about 1 s | [PASS] |
| A6 | Unicycle | Dismount (put it away) | Arm back to the seat, then step off | [FAIL - Picks up the whole unicycle like a standard item during the animation. Would be better to step off, it stays on ground, then final step would be to put away. It picks it up and holds it up for too long while moving it around before the toss to back.] |
| A7 | Tricycle | Upright facing the screen | Not leaning sideways (it still uses `rotate 90 180 0`, likely needs the same 102 correction) | [FAIL - Right hand on handle, whole tricycle seems tilted in the same wrong way as unicycle, left back tire up in sky, no tire appears touching the ground] |
| A8 | Tricycle | Pedal direction going right | Clockwise as seen from the right; probably backwards now | [FAIL - Feet rotate wrong direction] |
| A9 | Tricycle | Rider on the seat | Seat under the rider, hands on the grips, knees up | [FAIL - Part of rider on seat, but most of seat is floating away. Seat itself should be even lower, forcing characters upper body to be always leaning a bit back. Should feel like adult riding children's toy. Keeping feet mostly where they are and lowering the hips while keeping torso struggling to stay vertical is the desired look] |
| A10 | Pogo | Stick fit in four facings and a wide circle | Hands on the grips, foot on the pads, stick upright, no floating | [FAIL - Right hand stays on handle, whole pogo goes into the characters body at rest. From bottom to top appears to have the same wrong tilt that unicycle and tricycle have. Feet appear where feet should be; pogo just isn't there] |
| A11 | Pogo | Mount and dismount | The hop on and off looks right, about 0.8 s | [PASS] |
| A12 | All | Inventory icons | A recognisable icon for each item in the inventory list | [FAIL - POGO good, unicycle verticle when should be tilter, wich more of a side profile to make the one wheel easier to see. Unicycle fine] |

## B. Feel (play for a few minutes)

| # | Item | What to check | Pass looks like | Result |
|---|------|---------------|-----------------|--------|
| B1 | All | Slower than walking | Each is clearly worse than walking, never better (pogo about 60 percent, tricycle about 35 percent, unicycle about 25 percent of walking) | [PASS] |
| B2 | Tricycle | Pedal slip | Now and then the feet spin and it stands still for 1 to 2 s; not annoying more than every minute or so | [PARTIAL FAIL - The slow down happened as expected and caused an animation, but it wasn't clear why. Need the upper body to also almost tilt back and recover itself. If possible, the whole tricycle should almost rotate backwards a tiny bit and have the front tire off the ground] |
| B3 | Tricycle | Falls | Rare; falls backwards off the seat, never sideways | [FAIL - Never fell off] |
| B4 | Unicycle | Wobble and falls | Wobbles often (feet and arms flail, stands still 1 s), falls more often than the tricycle | [FAIL - I can see the tricycle failure mode, but a unicycle would just fall over, not spin extra. Should be closer to how pogo sticks should fall as their failure mode] |
| B5 | Pogo | Falls | Trips about once every 80 s walking, more when running or winded | [FAIL - The speed up from run and sprint both worked and were noticable, but I never failed when using pogo] |
| B6 | All | Run (hold Left Shift) | Faster than walking pace of the same transport, trips more | [PASS] |
| B7 | All | Sprint (Left Alt) | Does it enter the sprint state? (known problem: the key registers but the engine stays in run) | [UNKNOWN - I tested left alt by itself with no items to confirm it is sprint and that worked. With items, I couldn't tell if it was another form of run or slightly faster sprint] |
| B8 | All | Winded | Hold a long run: pace drops in steps (tiers) and endurance falls faster than walking | [PASS] |
| B9 | All | Aim and swing | Blocked while riding with no zombie near (with one: R36) | [PASS] |

## C. World (needs a place with the right ground)

| # | Item | What to check | Pass looks like | Result |
|---|------|---------------|-----------------|--------|
| C1 | All | Mud, sand, shallow water | Much slower and more falls than on grass or dirt | [UNKNOWN - All testing in the dirt field] |
| C2 | All | Through bushes | Many more trips | [UNKNOWN - All testing in the dirt field] |
| C3 | All | With a heavy pack or injured legs | Slower on top of the transport's own speed | [UNKNOWN - All testing health at less than max weight] |
| C4 | All | Light rain or snow | Anything strange? (not implemented, just report) | [UNKNOWN - Always sunny] |

## D. Decisions I need from you

| # | Question | Options | Answer |
|---|----------|---------|--------|
| D1 | Roller skates: worn or held? | A: a real worn Shoes item with wheels (faithful, much more work). B: a held item with a glide gait (cheap, consistent; I recommend B first) | Try for worn. Glasses impact UI, running shoes vs work boots impact walking speed today, plus wearing roller skates while trying to drive should also make driving harder and therefore lead to hilarious experiences. Try multiple experiments to get worn to work before defaulting back to held|
| D2 | Which transport next after skates? | Stilts, inflatable ball with handles |Inflatable Ball then Stilts|
| D3 | Should the tricycle get the same 102 tilt and clockwise pedals as the unicycle without waiting for A7 and A8? | Yes, do it now / wait for your result |I am unsure. They all seemed tilted wrong in one direction. I listed which vehicle had the legs rotating in the correct way - anything pedal powered in the future should use that|

## What to send back
For any failure: which item, which facing or action, and one sentence of what you saw. A screenshot helps. For speed items: how it felt (too slow, too fast, about right). - Screenshots located in previews/human and file name has step first tested in. I also placed all items on ground to see how they looked -> they looked fine on the ground and I added that screenshot too
