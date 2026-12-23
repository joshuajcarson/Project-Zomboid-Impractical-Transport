# Workshop page: draft for the public release (#27)

Written 2026-12-23. **Nothing here is on Steam yet, and `workshop.txt` and `preview.png` are unchanged.** The owner wrote the opening line and wants the deadpan delivery kept up, and reviews the copy before anything is published. Two earlier openings (a short one, a survivor's log) are in the git history of this file.

## Title
**`[B42/MP] Impractical Transport`**: the name stays, and players look for the build and "MP" in the title. At most 128 bytes. Not decided yet.

## Description
Opening and ending together stay well under Steam's 8000 bytes. `(GIF n)` marks where a picture goes: replace it with `[img]address[/img]`, or delete the line.

Tone: a serious product brochure for terrible products. It never winks, never says "funny" or "silly", uses no exclamation marks of its own (the record is what the game says), and every joke is also a true statement about the mod. The opening line stays word for word, comma included: the pause is the joke.

### Opening
```
[b]Survival isn't enough. It's time to live. It's time, to pogo.[/b]

(GIF 1)

Impractical Transport adds five rides to Build 42. They are slow, they tire you out, and each throws you off in its own way. On good pavement the roller skates can keep up with a pedestrian. That is the high point of the range.

[h2]The range[/h2]
[table]
[tr][th]Ride[/th][th]Pace, against walking[/th][th]How it ends[/th][/tr]
[tr][td]Pogo stick[/td][td]less than half[/td][td]A somersault, onto your back. Zombies hear every bounce.[/td][/tr]
[tr][td]Tricycle[/td][td]about a quarter[/td][td]Over backwards. Rated for ages 3 to 5.[/td][/tr]
[tr][td]Unicycle[/td][td]about a fifth[/td][td]You teeter, then you fall like a tree.[/td][/tr]
[tr][td]Roller skates[/td][td]about the same on pavement, a third on dirt[/td][td]Side splits. Stopping is not included.[/td][/tr]
[tr][td]Stilts[/td][td]about a fifth[/td][td]The same as the others, from higher up.[/td][/tr]
[/table]

[h2]Features[/h2]
[list]
[*][b]Read, eat and drink while riding.[/b] You are three times as likely to fall. A fall ends the chapter.
[*][b]The tricycle has a horn.[/b] It is on the car horn's key. Zombies hear it from as far away as a car's. They do not mind that it is a tricycle.
[*][b]A friend can push the tricycle.[/b] It is much faster than pedalling. You fall off far more often. The friend is not harmed.
[*][b]Stilts step over low fences.[/b] They do not fit into cars. You will meet every door frame personally.
[*][b]You can fight on skates.[/b] Now and then it ends on the floor. Stairs and fences do so more often.
[*][b]Your record is kept.[/b] After a fall you are told how long you lasted. "47 seconds without falling!"
[/list]
(GIF 2) (GIF 3) (GIF 4)
```

### Ending
```
[h2]Where to find them[/h2]
Toy stores, sports stores and kids' bedrooms, and now and then a garage or a storage crate. The previous owners have no further use for them. The unicycle and the stilts are rare. A few toy stores and daycares have a ride lying on the floor, where its last rider left it.
Hold the pogo stick, tricycle or unicycle in both hands and walk. Wear the skates or stilts as shoes.

[h2]Good to know[/h2]
[list]
[*]You can run. You are faster, and you fall sooner.
[*]Rain, sand, snow, bushes and tiredness all make it worse.
[*]You cannot aim or swing from a pogo stick, tricycle or unicycle. Both hands are busy. On skates and stilts you can.
[/list]

[h2]Options[/h2]
In Options, Mods: how loud the rides are, how often you hear them, and how often you fall, from never to three times as often. In multiplayer everyone sets their own.

[h2]Multiplayer[/h2]
Yes. The server and every player need the mod. Others see you ride, read and fall.

[h2]Beside other ride mods[/h2]
Tested together with [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3461415167]Bicycle![/url], [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3456675747]Skateboard![/url] and [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3453879909]Kick Scooter![/url] by RedChili. You ride one thing at a time: our skates and stilts do nothing while you are on one of theirs. If you need to get somewhere, take theirs.

[hr][/hr]
Free, non-commercial fan mod. Source and issues: https://github.com/joshuajcarson/Project-Zomboid-Impractical-Transport

Thanks to The Indie Stone for creating Project Zomboid (https://projectzomboid.com/), which made this possible. This is an unofficial fan production for non-commercial purposes made under the Indie Stone Terms (https://projectzomboid.com/blog/support/terms-conditions/)

Workshop ID: 3861038810
Mod ID: ImpracticalTransport
```
In `workshop.txt` every line needs `description=` in front of it.

## Pictures

### Steam's limits (read 2026-12-23)
| What | Limit | Source |
|---|---|---|
| Preview image | under 1 MB; JPG, PNG or GIF | [ISteamUGC](https://partner.steamgames.com/doc/api/ISteamUGC): `SetItemPreview`, and `k_EResultLimitExceeded` of the update result |
| Extra pictures in the gallery | under 1 MB each through the API; JPG, PNG or GIF | same page, `AddItemPreviewFile` |
| Description, title | 8000 bytes, 128 bytes | [ISteamRemoteStorage](https://partner.steamgames.com/doc/api/ISteamRemoteStorage), constants |
| Pixel size | none documented | the page shows the preview at 268 x 268; the game's own uploader takes our 256 x 256 PNG |

- Not settled: players' guides give 5 MB for pictures uploaded on Steam's web page. We found no page of Valve's that says so, so plan for 1 MB everywhere.
- [Steam's formatting help](https://steamcommunity.com/comment/Guide/formattinghelp) does not list `[img]`, but other Workshop pages use it, also with GIFs and with pictures that Steam hosts. Try one while the item is still friends-only.
- **Our GIFs are too big.** `check_visuals.py` writes rides of about 2 MB and falls of 5 to 9 MB. Tried on films we already have, four seconds each:

| 4 seconds of | 268 px, 12 a second, 64 colours | 256 px, 8 a second, 32 colours |
|---|---|---|
| Falls in the parking lot (pogo, tricycle, unicycle) | 840 to 920 KB | about 500 KB |
| Falls in the dirt field (pogo, unicycle) | 890 to 1380 KB | 500 to 715 KB |
| Stilts over the fence, filmed at 6 a second | 880 KB | 700 KB |

So: at most four seconds, plain ground where the scene allows it, one shared palette without dithering.

### Shot list
For all: noon, dry, no panels on screen, a clean and colourful outfit (the tester's clothes are bloody), and no name over the head (it shows in today's films). The camera of the game never turns, so "angle" is which way the rider faces. Commands need the game left open by `smoke_test.py play --keep`.

| # | Scene and joke | Place, angle, length | Command |
|---|---|---|---|
| 1 | **Pogo stick: living.** A grown survivor bounces along with great dignity, turns a somersault, gets back on. It pays off the opening line. Also the preview image. The owner already said the fall looks great. | Parking lot, facing the camera, 4 s, cut so that it loops from riding to riding | `python scripts/check_visuals.py PogoStick fall at=parking_lot`, then cut. It starts standing still; two seconds of bouncing before the fall are missing |
| 2 | **The horn.** One honk on an empty street. A pause. Every zombie turns round. | A street with 5 to 10 zombies, zoomed out, rider facing the camera, 4 s | Missing: a scene with zombies. `live.py bot smokehonk` honks. The GIF has no sound, so the caption has to say "horn" |
| 3 | **Unicycle with a book.** Rides along reading, falls like a tree, the book is gone. | Parking lot, riding towards the camera, 4 s | `python scripts/check_visuals.py Unicycle read at=parking_lot` films one second of it. Missing: a longer take that ends in the fall (`smokestumble`) |
| 4 | **Stilts over a fence.** The one moment of triumph in the mod. | Rosewood daycare fence, seen from the side, 4 s | `python scripts/check_visuals.py Stilts fence` films it from behind, since the only fence in `test_places.json` lies to the west. Missing: a fence to cross sideways |
| 5 | **A push from a friend.** Heave, heave, it rolls, far too fast, and the rider goes over. | Parking lot, both seen from the side, 4 s | Missing: a scene for two players (issue 62) |
| 6 | **Skates: side splits.** Glides like a professional, stops, does not stop. | Parking lot, facing the camera, 4 s | `python scripts/check_visuals.py RollerSkates fall at=parking_lot`; the gliding before it is missing, as in 1 |
| Spare | **Tricycle: over backwards.** A grown survivor pedals with great dignity, tips over with the feet up, gets back on. | Parking lot, facing the camera, 4 s, cut so that it loops from riding to riding | `python scripts/check_visuals.py Tricycle fall at=parking_lot`, then cut. It starts standing still; two seconds of pedalling before the fall are missing |

1 to 4 go into the description, 5 and 6 into the gallery.

**Preview image:** GIF 1, close enough that the rider fills the square. In the Workshop list it is small, so no text except perhaps the name. `preview.png` stays a still of the same scene (256 x 256), because the game's uploader and `package.py` want a PNG. It should replace today's drawing, which shows a two-wheeled bicycle, a ride we do not have. That drawing comes from `tools/make_preview.py`, which `release.md` says to run when the art changes: the script has to make the new still, or it will overwrite it.

### Still to build
1. An export for Steam in `scripts/shoot.py`: cut, 268 px, shared palette, and an error at 1 MB.
2. The missing scenes above: riding into a fall, the horn with zombies, reading into a fall, the push with two players.
3. Sending the preview: SteamCMD takes a GIF as `previewfile` ([Valve's guide](https://partner.steamgames.com/doc/features/workshop/implementation)), but `upload.py` sends only the mod files. Gallery pictures are added by hand on the item's page. Send the GIF last: the game's uploader sends `preview.png` and would probably replace it (not tried).

## What works for similar mods
Looked at on 2026-12-23: Bicycle! (about 379,000 subscribers), Skateboard! (161,000) and Kick Scooter! (51,000), all by RedChili; the first two show five stars.
- Build and multiplayer stand in the title of the two biggest, and again in the first line.
- One dry joke of a single line, then straight to a feature list of one-line points. Keys and options are named.
- The preview is one object, large, on a dark plain background, with its name. Readable at any size.
- Only two to four pictures in the gallery, and hardly any in the text. That is our opening: our mod is funny in motion, theirs only have to look useful.
- Conflicts and load order get their own heading, and similar mods are linked.

## Are the claims true?
Checked against `ImpracticalTransport*.lua`, `README.md` and `docs/dev/journal.md`.

| Claim | Where |
|---|---|
| Paces | Rides: `speed` in `PROFILES` (0.86, 0.58, 0.46, 0.55; skates on dirt 0.7 tiles a second). Walking with real keys: 1.99 and 2.43, skates on pavement 2.08 (journal, 2026-11-04). |
| Falls: somersault, backwards, like a tree, side splits | journal, "Falls, a personal best"; `tools/blender/falls.py` |
| Three times as likely to fall while reading; the fall ends it | `DISTRACTED_RISK`; `stumble` clears the action |
| Zombies hear the pogo from 30 tiles, the horn from as far as a car's | `noise.radius`; `HORN_NOISE` = 150 |
| Door frames every time, never into a car, low fences are a step | Stilts profile: `tall`, `carFall = 1`, `strides` |
| Skates and stairs, fences, fights | `stairFall` 0.6, `climbFall` 0.4 to 0.6, `fightFall` 0.15 |
| Time without falling | `updateStreak`; told from ten seconds on |
| Fall rate from never to three times; everyone their own | `ImpracticalTransportOptions.lua`: 0 to 300% |
| No aiming or swinging on held rides | `blockAiming` |
| The friend who pushes is not harmed | `updatePushing` has no fall and no endurance cost for them |
| Places to find them | `ImpracticalTransportLoot.lua`, `ImpracticalTransportPlaced.lua` |
| Beside the three RedChili mods | journal, "First release work" and "Snow, a looser skater"; `OTHER_RIDES` |

To settle before the page goes public:
- **Paces** come from single readings of walking. Measure every ride with `scripts/real_keys_speed.py` and correct the table.
- **Single player** has never been checked, by the journal. The page does not promise it, but most readers will assume it.
- **Beside other mods** was last run before later changes to the skater's arms, the falls and the push. Run it again with `PZ_EXTRA_MODS`.
- **Sounds** have not been heard by anybody (queue R1, R2), so the text says who hears them, never what they sound like.
- **Two PCs** have not been tried, only two players on one.
