-- Loot: adds our items to vanilla procedural container lists. Numbers are the vanilla item weights (higher = more often; vanilla common junk is ~2-20, rare ~0.01-0.5).
-- One line per list; scripts/check_repo.py checks each list name against scripts/loot_list_names.txt and each item against ImpracticalTransport_items.txt.
require "Items/ProceduralDistributions"

local PLACES = {
    -- kids' rooms
    BedroomDresserChild = { RollerSkates = 2.5, PogoStick = 2.5, Tricycle = 2.5 },
    WardrobeChild = { RollerSkates = 2, PogoStick = 2, Tricycle = 1.5 },
    -- toy stores: as common as the vanilla toys there (dolls, bears and bricks are 10-20)
    CrateToys = { PogoStick = 8, Tricycle = 7, RollerSkates = 7 },
    GiftStoreToys = { PogoStick = 7, Tricycle = 6, RollerSkates = 5, Unicycle = 2.5, Stilts = 2.5 },
    GigamartToys = { PogoStick = 7, Tricycle = 6, RollerSkates = 5, Unicycle = 2.5, Stilts = 2.5 },
    -- sports: skates sit with the other shoes (vanilla trainers are 10 each)
    SportStoreSneakers = { RollerSkates = 10 },
    SportStoreAccessories = { RollerSkates = 6, PogoStick = 4, Unicycle = 2, Stilts = 2 },
    ClosetSportsEquipment = { RollerSkates = 4.5, PogoStick = 3.5, Unicycle = 1.5, Stilts = 1.5 },
    SchoolGymSportsGear = { RollerSkates = 4.5, PogoStick = 3.5, Unicycle = 1.5, Stilts = 1.5 },
    CrateSports = { RollerSkates = 6, PogoStick = 4, Unicycle = 2, Stilts = 2 },
    -- house storage, garages, junk
    ClosetShelfGeneric = { RollerSkates = 1, PogoStick = 1, Tricycle = 0.5 },
    CrateRandomJunk = { RollerSkates = 0.4, PogoStick = 0.4, Tricycle = 0.4, Unicycle = 0.25, Stilts = 0.25 },
}

local function addLoot()
    for list, items in pairs(PLACES) do
        local dist = ProceduralDistributions.list[list]
        if dist then
            for item, weight in pairs(items) do
                table.insert(dist.items, "ImpracticalTransport." .. item)
                table.insert(dist.items, weight)
            end
        else
            print("[ImpracticalTransport] loot list not found: " .. list)
        end
    end
end

Events.OnPreDistributionMerge.Add(addLoot)
