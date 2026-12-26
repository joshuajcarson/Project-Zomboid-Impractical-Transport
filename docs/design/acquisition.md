# Getting the items (loot)

No recipes: all five are plain loot, and nine lie in fixed places (below). `media/lua/server/ImpracticalTransportLoot.lua` appends them to vanilla `ProceduralDistributions.list[...]` entries in `Events.OnPreDistributionMerge`. It is server-side code, so it works in singleplayer and on a dedicated server (containers are filled by the server when a chunk first loads; clients need nothing). Only containers generated after the mod is enabled get the items; already-looted chunks of an old save will not.

The weights live at the top of that file; the table below shows what they come to.

Intent: skates and pogo are the common ones (kids' rooms, toy and sport places), the tricycle shows up in toy places and kids' rooms but less, the unicycle and the stilts only in sport/toy stock and rarely. Tune by editing the numbers.

The list names were checked against the Build 42 install; `scripts/loot_list_names.txt` is our own copy of the names we use, and `scripts/check_repo.py` fails if the Lua uses a list not in it or an item not in `ImpracticalTransport_items.txt`. A name that does not exist in the game only prints `[ImpracticalTransport] loot list not found` in the log.

## Chances per container (measured with the game's own formula, 2026-11-03)
Vanilla procedural weights are percent per roll, not shares of a total: the admin LootZed spawn-rate tool computes `1 - (1 - weight * lootModifier / 100) ^ rolls` per container, and `lootModifier` is 0.6 for our items (confirmed by `smokeloot` in game). So vanilla dolls and bears (weight 20) turn up in about 40 percent of toy crates; our weights are set against that. Check any list in a running game with `python scripts/live.py bot smokeloot <List>` (it logs `LOOT list rolls=.. Item=pct%`); `scripts/loot_vanilla_report.py` prints the vanilla weights next to ours.

| list | rolls | item | weight | chance per container |
|---|---|---|---|---|
| BedroomDresserChild | 4 | RollerSkates | 2.5 | 5.9% |
| BedroomDresserChild | 4 | PogoStick | 2.5 | 5.9% |
| BedroomDresserChild | 4 | Tricycle | 2.5 | 5.9% |
| WardrobeChild | 4 | RollerSkates | 2 | 4.7% |
| WardrobeChild | 4 | PogoStick | 2 | 4.7% |
| WardrobeChild | 4 | Tricycle | 1.5 | 3.6% |
| CrateToys | 4 | PogoStick | 8 | 17.9% |
| CrateToys | 4 | Tricycle | 7 | 15.8% |
| CrateToys | 4 | RollerSkates | 7 | 15.8% |
| GiftStoreToys | 4 | PogoStick | 7 | 15.8% |
| GiftStoreToys | 4 | Tricycle | 6 | 13.6% |
| GiftStoreToys | 4 | RollerSkates | 5 | 11.5% |
| GiftStoreToys | 4 | Unicycle | 2.5 | 5.9% |
| GiftStoreToys | 4 | Stilts | 2.5 | 5.9% |
| GigamartToys | 4 | PogoStick | 7 | 15.8% |
| GigamartToys | 4 | Tricycle | 6 | 13.6% |
| GigamartToys | 4 | RollerSkates | 5 | 11.5% |
| GigamartToys | 4 | Unicycle | 2.5 | 5.9% |
| GigamartToys | 4 | Stilts | 2.5 | 5.9% |
| SportStoreSneakers | 4 | RollerSkates | 10 | 21.9% |
| SportStoreAccessories | 4 | RollerSkates | 6 | 13.6% |
| SportStoreAccessories | 4 | PogoStick | 4 | 9.3% |
| SportStoreAccessories | 4 | Unicycle | 2 | 4.7% |
| SportStoreAccessories | 4 | Stilts | 2 | 4.7% |
| ClosetSportsEquipment | 2 | RollerSkates | 4.5 | 5.3% |
| ClosetSportsEquipment | 2 | PogoStick | 3.5 | 4.2% |
| ClosetSportsEquipment | 2 | Unicycle | 1.5 | 1.8% |
| ClosetSportsEquipment | 2 | Stilts | 1.5 | 1.8% |
| SchoolGymSportsGear | 4 | RollerSkates | 4.5 | 10.4% |
| SchoolGymSportsGear | 4 | PogoStick | 3.5 | 8.1% |
| SchoolGymSportsGear | 4 | Unicycle | 1.5 | 3.6% |
| SchoolGymSportsGear | 4 | Stilts | 1.5 | 3.6% |
| CrateSports | 4 | RollerSkates | 6 | 13.6% |
| CrateSports | 4 | PogoStick | 4 | 9.3% |
| CrateSports | 4 | Unicycle | 2 | 4.7% |
| CrateSports | 4 | Stilts | 2 | 4.7% |
| ClosetShelfGeneric | 2 | RollerSkates | 1 | 1.2% |
| ClosetShelfGeneric | 2 | PogoStick | 1 | 1.2% |
| ClosetShelfGeneric | 2 | Tricycle | 0.5 | 0.6% |
| CrateRandomJunk | 1 | RollerSkates | 0.4 | 0.2% |
| CrateRandomJunk | 1 | PogoStick | 0.4 | 0.2% |
| CrateRandomJunk | 1 | Tricycle | 0.4 | 0.2% |
| CrateRandomJunk | 1 | Unicycle | 0.25 | 0.1% |
| CrateRandomJunk | 1 | Stilts | 0.25 | 0.1% |

## Fixed places
`media/lua/server/ImpracticalTransportPlaced.lua` puts one item each in nine toy stores and daycares (Riverside, Rosewood, West Point, March Ridge, near Irvington, two in Louisville, two in the malls south of it), once per save, the first time the square loads. The mark that says so is in the square's own mod data, saved in the same chunk file as the item; saves from before 2026-12-23 have it in the global mod data, which is still read. Seen in game at all nine (2026-12-21). In an old save, squares that were visited before get theirs on the next load too.
