-- Four looks for every ride (tools/blender/colours.py paints them). Skates and stilts are clothes: the game picks, saves and shows one of their textureChoices itself.
-- For the held rides create() picks a model once, when the item is made, and only what the game saves anyway tells the look: the weapon sprite and the ground
-- model in the item's modData. The game's own WeaponSpritesByIndex would give every ride of an older save a new colour the first time it is loaded.
ImpracticalTransportLooks = {}

local LOOKS = { "", "_B", "_C", "_D" }      -- "" = the first look: such an item has nothing extra to save, exactly like the rides from before there were colours
local HELD = { "ImpracticalTransport.PogoStick", "ImpracticalTransport.Tricycle", "ImpracticalTransport.Unicycle" }      -- with the module: another mod may have a Tricycle too

-- OnCreate of the held rides (ImpracticalTransport_items.txt). It runs for items that are being loaded too: loading then puts back what was saved.
function ImpracticalTransportLooks.create(item)
    local look = LOOKS[ZombRand(#LOOKS) + 1]
    if look == "" then return end
    local model = item:getType() .. "_3d" .. look
    item:setWeaponSprite(model)
    item:getModData().worldStaticModel = model
end

if isServer() then return end

-- The icon follows the sprite, set whenever an inventory window lists its items: a server has no pictures to pick from, and a loaded item keeps no word of its first look's icon.
local function showIcons(container)
    for _, name in ipairs(HELD) do
        local items = container:getItemsFromType(name)
        for i = 0, items:size() - 1 do
            local item = items:get(i)
            local icon = getTexture("media/textures/Item_" .. item:getWeaponSprite():gsub("_3d", "") .. ".png")
            if icon then item:setTexture(icon) end
        end
    end
end
Events.OnRefreshInventoryWindowContainers.Add(function(page, stage)
    if stage ~= "end" then return end
    for _, button in ipairs(page.backpacks) do showIcons(button.inventory) end
end)
-- What the server puts into a container that is already open comes without that event.
Events.OnGameStart.Add(function()
    local vanillaRefresh = ISInventoryPane.refreshContainer
    function ISInventoryPane:refreshContainer()
        showIcons(self.inventory)
        vanillaRefresh(self)
    end
end)
