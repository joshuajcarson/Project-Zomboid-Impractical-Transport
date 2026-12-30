-- The interact key (E) next to a held ride on the ground: pick it up and get on. On a held ride: get off and lay it down.
-- The game tells us of the key (OnContextKey) only when it found nothing to do with it itself: doors, windows, fences, cars and beds come first.
require "ImpracticalTransport"
require "TimedActions/ISGrabItemAction"
require "TimedActions/ISEquipWeaponAction"
require "TimedActions/ImpracticalTransportLayDownAction"

local REACH = 1.3               -- tiles
local GRAB_TIME = 40            -- in maxTime's unit; on a server its own item transaction decides

local function isRideToHold(item)
    local profile = item and ImpracticalTransport.PROFILES[item:getFullType()]
    return profile ~= nil and not profile.worn
end

-- The nearest held ride on the ground within reach, nil for none.
local function findRide(player)
    local here, best, nearest = player:getCurrentSquare(), nil, REACH
    if not here then return nil end
    for dx = -1, 1 do
        for dy = -1, 1 do
            local square = getCell():getGridSquare(here:getX() + dx, here:getY() + dy, here:getZ())
            local objects = square and (square == here or not square:isBlockedTo(here)) and square:getWorldObjects()
            for i = 0, objects and objects:size() - 1 or -1 do
                local object = objects:get(i)
                if isRideToHold(object:getItem()) then
                    local distance = math.sqrt((object:getWorldPosX() - player:getX()) ^ 2 + (object:getWorldPosY() - player:getY()) ^ 2)
                    if distance < nearest then best, nearest = object, distance end
                end
            end
        end
    end
    return best
end

local function pickUp(player, object)
    local item = object:getItem()
    if ImpracticalTransport.refuseSecond(player, { item = item }) then return end
    local x, y = object:getWorldPosX(), object:getWorldPosY()
    if IsoUtils.DistanceTo(player:getX(), player:getY(), x, y) > 0.2 then player:faceLocationF(x, y) end      -- not faceThisObject: that looks at the middle of the tile. On the rider's own spot there is no direction to turn to
    if isClient() then
        local floor = ISInventoryPage.GetFloorContainer(player:getPlayerNum())      -- the loot window fills it, but not while it is hidden
        if not floor:contains(item) then floor:clear(); floor:AddItem(item) end      -- cleared: what was taken from the ground stays listed, and blocks its own return
        ISTimedActionQueue.add(ISInventoryTransferUtil.newInventoryTransferAction(player, item, floor, player:getInventory()))
    else
        ISTimedActionQueue.add(ISGrabItemAction:new(player, object, GRAB_TIME))
    end
    local equip = ISEquipWeaponAction:new(player, item, 1, true, true)
    equip.ipPicksUp = true
    ISTimedActionQueue.add(equip)
end

-- Whether a ride can lie there: not across a wall, on furniture, over the edge of a roof, or on stairs, which would hide it.
local function isClear(square, from)
    return square ~= nil and square:getFloor() ~= nil and not square:isSolid() and not square:isSolidTrans() and not square:HasStairs() and (square == from or not square:isBlockedTo(from))
end

local FAR_END = 0.45            -- tiles from the middle of a ride to its end
-- Where the clips leave the ride: its middle, seen from the rider, in tiles, and how it is turned against them in degrees.
local function layDown(player, item, profile)
    local lies, dx, dy = profile.lies, player:getForwardDirectionX(), player:getForwardDirectionY()
    local x, y = player:getX() + dx * lies.ahead - dy * lies.right, player:getY() + dy * lies.ahead + dx * lies.right
    local here = player:getCurrentSquare()
    local square = getCell():getGridSquare(math.floor(x), math.floor(y), here:getZ())
    local beyond = getCell():getGridSquare(math.floor(x + dx * FAR_END), math.floor(y + dy * FAR_END), here:getZ())
    if not isClear(square, here) or not isClear(beyond, square) then
        square, x, y = here, player:getX(), player:getY()
    end
    local fromX, fromY = math.max(0.01, x - square:getX()), math.max(0.01, y - square:getY())      -- the game replaces an offset of 0 with a random one
    local turn = (math.deg(math.atan2(dy, dx)) + lies.turn) % 360
    ISTimedActionQueue.add(ImpracticalTransportLayDownAction:new(player, item, square, fromX, fromY, square == here and math.max(0, player:getZ() - here:getZ()) or 0, turn, profile.mountSeconds + (profile.stoopSeconds or 0)))
end

local lastCall = 0
Events.OnContextKey.Add(function(player, msPressed)
    local now, before = getTimestampMs(), lastCall
    lastCall = now
    -- A key that is held down keeps calling, but not while the rider gets on or off: a press that began before the last call is still the same one.
    if now - msPressed <= before or not ImpracticalTransport.canPickUp(player) then return end
    local item = player:getPrimaryHandItem()
    if isRideToHold(item) then
        if ImpracticalTransport.isRiding(player) then layDown(player, item, ImpracticalTransport.PROFILES[item:getFullType()]) end
        return
    end
    local object = findRide(player)
    if object then pickUp(player, object) end
end)
