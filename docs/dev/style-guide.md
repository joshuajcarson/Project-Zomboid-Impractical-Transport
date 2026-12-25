# Style guide: how it should look and feel

For whoever makes or reviews a model, a clip, a sound or a text. The tone in one line: **the character takes it seriously, the situation is ridiculous.** Changes to this page are the owner's to approve.

## Tone
- Deadpan. The survivor honestly tries to ride a tricycle through the apocalypse; nobody winks at the camera. The joke is effort against result.
- Failure is the punchline: clear, quick to read, different per ride, and the player is back in control soon. Funny the first time and bearable the thirtieth, with zombies near.
- Worse than walking, on purpose. A change that makes a ride a good way to travel is a design change, not a fix.
- Texts are short and dry ("47 seconds without falling!").

## Movement
- Weight first: something pushes off, something catches the fall. Hips lead, the arms and the head follow a little late.
- Nothing is locked: no straight arms held still, no board-like torso, no elbow that snaps. Nothing flaps either: arms catch the balance.
- Hands follow the forearm. Feet and hands stay on pads, pedals, grips and saddle; wheels, soles and stilts stay on the ground, not in it.
- Every clip starts and ends where the next one begins, the game's own get-up included. If the last pose does not lead into it, change the fall.
- Getting on and off is what a person would do with the real thing, in one motion.

## Models
- They sit beside vanilla items without standing out: low-poly, worn, muted paint, 256 px textures. Not clean, not bright, not detailed.
- Wheels are solid discs, since the game cannot turn a part of a held model.

## Sounds
- Sounds come from real recordings, mechanical and never electronic, and quiet enough to live with.

## What the owner said
| Seen | Verdict |
|---|---|
| Stilts, walking and clambering up | "hilarious" |
| Up again after a fall from the stilts | no: "a push up then magically levitates back up". Clambering up instead: "good enough for now", "still a bit physically impossible"; the extra wobble at the top is "a nice touch" |
| Falls of the pogo stick (somersault) and the unicycle (like a tree) | "look great" |
| Front-to-back splits on skates | no: "doesn't transition well to the push up"; side splits, then onto the belly |
| Windmilling arms on skates in snow | "a bit too silly" |
| Skater's elbows held out while gliding | "too staticly out of the body" |
| Skater's torso | "rigid" at first, now loose |
| Skater's hands pointing straight down | they should follow the arm |
| Unicycle's right elbow | "tick": it snapped once per pedal turn |
| Skates on sand | a funny struggle is wanted |
| Pushing a tricycle with the hands held high | no: "like they're a zombie chasing the person"; hands on the shoulders or back |
| Feet of the pushed rider | no: toes "at some impossible angle to the ankle" |

## Compared with the game
`python scripts/film_vanilla.py` films the base game's own moves (a bat swing, a low fence, running into a fence and falling over it, a plain fall) into `previews/visual/vanilla_*`. They are game footage: never commit or publish them. Judge a new clip beside them: how long the wind-up, the hit and the recovery take, how far the body travels, how much the arms do, and how still the character stands between moves. Measured in those films (build 42.23): a bat swing hits a quarter of a second after it starts and is back on guard within the second; a vault at a run takes about 0.7 s; falling over the fence is about a second in the air and on the knees, and under a second to get up. Between moves the character stands almost still.
Ours may exaggerate the idea, not the frame rate or the amount of motion everywhere.
