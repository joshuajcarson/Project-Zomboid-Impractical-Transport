# Impractical Transport

A Project Zomboid **Build 42** mod of ridiculous ways to get around, all of them worse than walking (skates on good pavement come close). They look silly, move slowly, tire you out, trip you, and punish you on rough ground.

> Work in progress. Get it on the [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3861038810).

## Transports

| Transport | How you use it | The catch |
|-----------|----------------|-----------|
| Pogo stick | hold it (two hands) | a bit over 40% of walking speed, trips every minute or so, terrible on sand |
| Tricycle | hold it, ride it seated | under 30% of walking speed, the pedals slip, sometimes tips you over backwards |
| Unicycle | hold it, ride it | under 30% of walking speed, constant wobbling, falls |
| Roller skates | wear them in the shoes slot | glides on after you stop, falls when stopping, on stairs and in fights, about walking speed on pavement, under half of it on dirt, and a desperate struggle on sand |
| Stilts | wear them in the shoes slot | under 20% of walking speed, sinks into soft ground, falls |
| Inflatable ball with handles | planned for a later update | |

The sandbox setting "Speed of the rides" makes them slower still, as fast as walking, or faster. Riding makes the muscles sore, and a heavy load slows a ride as it slows a walker.

Running and sprinting work for all of them (faster, but you trip more), tiredness slows you further, and whatever slows normal walking (brush, injuries) applies on top.

Find them in toy stores, sports stores, kids' bedrooms and wardrobes, and now and then in garages and storage. A few toy stores and daycares always have one lying on the floor.

## Good to know
- **Read, eat and drink while riding.** Go on: you can do it on the move. You are also three times as likely to fall, and a fall ends the chapter.
- **The tricycle has a horn**, on the car horn's key (Q). Zombies hear it as far as a car's.
- **A friend can push the tricycle** (multiplayer): walk or run at its back. Faster than pedalling, and easier to fall off.
- **Pick up and go**: the interact key (E) beside a pogo stick, tricycle or unicycle on the ground picks it up and gets you on; on the ride it lays it down.
- **Low fences**: you step off a held ride to climb and get back on after it. On skates climbing often ends on the floor. On stilts you just step over.
- **Cars**: a held ride comes along. On skates you may slip on the door sill. On stilts you do not fit, and you do not fit through doors with dignity either.
- **On skates**, stairs, swinging at things and shoving tend to end on the floor, and zombies hear the wheels on pavement.
- **Rain** makes every ride fall more often, on wet pavement most of all, and on skates there most of all.
- **Options** (main menu, Options, Mods): how loud the rides are, how often they make a sound, and how often you fall, down to never.
- **Multiplayer** is supported; the server and every player need the mod. It is meant to run next to the Bicycle, Skateboard and Kick Scooter mods: skates and stilts do nothing while you ride one of theirs.

## Install (development builds)
Copy or symlink `Contents/mods/ImpracticalTransport` into your Project Zomboid `mods` folder and enable **Impractical Transport** in the mods list. Items for testing: as admin, `/additem "<your name>" ImpracticalTransport.PogoStick` (also `Tricycle`, `Unicycle`, `RollerSkates`, `Stilts`). Held transports are equipped like a weapon; skates and stilts are worn like shoes.

## For developers
- How it works, the asset pipeline and the test harness: [docs/dev/architecture.md](docs/dev/architecture.md)
- How to contribute (branches, checks, the pull request flow): [CONTRIBUTING.md](CONTRIBUTING.md)
- Open work and ideas: [GitHub issues](https://github.com/joshuajcarson/Project-Zomboid-Impractical-Transport/issues)
- Development journal (decisions, test results): [docs/dev/journal.md](docs/dev/journal.md)
- Human test queue: [docs/human-testing-queue.md](docs/human-testing-queue.md)

## Licence and credit
Code and original models are MIT licensed ([LICENSE](LICENSE)). Animation clips and the skates and stilts models embed the survivor skeleton (bone names and bind offsets) and three still poses (standing, lying on the back and on the front) taken from Project Zomboid, which remain The Indie Stone's; they are used under their [Terms](https://projectzomboid.com/blog/support/terms-conditions/) and [Modding Policy](https://projectzomboid.com/blog/modding-policy/). Details in [NOTICE.md](NOTICE.md). No complete game animations, art, audio, textures or code are included. The sounds are cut from open recordings by CGEffex (CC BY 4.0), wjoojoo, AntumDeluge, ItsFunnyInc, MaddieCooper and unkleceeg: [credits](Contents/mods/ImpracticalTransport/42/media/sound/CREDITS.txt).

> Thanks to The Indie Stone for creating Project Zomboid (https://projectzomboid.com/), which made this possible. This is an unofficial fan production for non-commercial purposes made under the Indie Stone Terms (https://projectzomboid.com/blog/support/terms-conditions/)
