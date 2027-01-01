-- Makes a held or worn transport ride. Everything follows from the item in hand (or on the feet) each tick.
-- Only the best times without a fall are saved (ImpracticalTransportBest in the character's mod data, by profile name): keep both names, or players lose their records.
-- The anim nodes (AnimSets/player, written by tools/make_gait_nodes.py) do the moving: they play while <Name>Active is true and pick their clip by <Name>Tier.
-- How fast a clip carries the rider is baked into it (tools/blender/pogo_hop.py and the other clip scripts); the sandbox setting and a heavy load play it faster or slower
-- (RideSpeed, which a node reads only when it starts: docs/research/engine-notes.md).
require "ImpracticalTransportOptions"
ImpracticalTransport = ImpracticalTransport or {}
-- Switches for the test bot (scripts/smoke_bot.lua), all off in normal play:
--   debug: print what the rider does; calm: no random slips and falls, so speeds can be measured; forceGround: ride as if on this ground (needs calm)

-- One profile per item. Keys ending in Run or Sprint multiply the plain rate at that gait.
-- speed: tiles per second at full pace, measured; only for the expectation in the debug log
-- tier1, tier2: pace (tiredness x ground x engine slowdown) under which the slower clips play; dirt and grass stay at full pace
-- drain: endurance lost per second of moving; vanilla running costs about 0.0015
-- stumble: chance per second of falling while fresh; up to 5x as likely when winded
-- slip: chance per second of losing the pedals for slipSeconds; slipFall: share of slips that end in a fall
-- mountSeconds: length of the mount clip; dismountSeconds: of the dismount clip, if it differs. Unequipping takes that long
-- worn: on the feet, not in the hands: aiming stays possible, and nothing has to be mounted again after a fall: the get-up ends on the stilts
-- climbSeconds: of the clip that takes a rider who stands on the floor up again, after sitting
-- stoopSeconds: of the clips that take the ride up from the ground, before getting on, and lay it down after getting off (none for a tricycle, which stands)
-- lies: where those clips have the ride on the ground (ImpracticalTransportPickUp.lua)
-- getupSeconds: length of the clip that follows the dismount once the item is off
-- climbFall: chance of falling after each of the engine's climbing states; carFall: chance of falling instead of getting into a car
-- bogged: ground slower than this (sand, snow, water) plays the struggling clips
-- noise: how far zombies hear the ride (`radius` tiles), once per `period` seconds from `at` of the first one on; pavedOnly: only on pavement
-- stairFall: chance of falling on each flight of stairs; fightFall: chance of falling after each swing, shove or stomp; wetPaved: extra risk on pavement in the rain
-- strides: walks over a low fence as if it were not there; tall: hits the head on every door frame
local PROFILES = {
    ["ImpracticalTransport.PogoStick"] = {
        name = "Pogo", mountSeconds = 1.2, stoopSeconds = 0.8, lies = { ahead = 0.95, right = 0, turn = 90 },
        speed = { [""] = 0.86, Run = 1.6, Sprint = 2.0 },
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.0009, drainRun = 1.6, drainSprint = 2.5,
        stumble = 0.0125, stumbleRun = 3.0, stumbleSprint = 6.0,
        noise = { period = 0.8, at = 0.83, radius = 30 },      -- the landing of each hop clip
    },
    -- a child's tricycle under a grown rider: slow and tiring, but it rarely throws the rider
    ["ImpracticalTransport.Tricycle"] = {
        name = "Trike", mountSeconds = 1.1, lies = { ahead = 0.35, right = 0, turn = 90 },
        speed = { [""] = 0.58, Run = 0.78 },
        slip = 0.03, slipRun = 2.0, slipSeconds = { 1.0, 2.0 }, slipFall = 0.25,
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.0011, drainRun = 1.5, drainSprint = 1.5,      -- the game gives a tricycle rider more back than the others: at 0.00075 riding was a rest
        stumble = 0.0015, stumbleRun = 3.0, stumbleSprint = 3.0,      -- falling back off the seat is rare; slipping is the common failure
    },
    ["ImpracticalTransport.RollerSkates"] = {
        name = "Skates", worn = true,
        bogged = 0.6, paved = 2.6, tierFast = 1.4,      -- pavement multiplies the pace, and above tierFast the fast clips play: a little faster than walking
        speed = { [""] = 0.7, Run = 1.0 },
        stopFall = { walk = 0.05, run = 0.25 },      -- chance that stopping ends in a fall (winded riders and bad ground make it likelier)
        coast = { walk = 0.6, run = 1.2 },      -- seconds of gliding on after the keys are released: the length of the Bob_SkateCoast clips
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.00075, drainRun = 1.5, drainSprint = 1.5,
        stumble = 0.01, stumbleRun = 4.0, stumbleSprint = 4.0,
        climbFall = { climbfence = 0.4, climbwindow = 0.5, climbwall = 0.6 }, carFall = 0.35, stairFall = 0.6, fightFall = 0.15,
        wetPaved = 2, noise = { period = 1, at = 0.5, radius = 20, pavedOnly = true },
    },
    -- much slower than walking, falls often, and soft ground counts double (groundPow squares the SURFACES numbers)
    ["ImpracticalTransport.Stilts"] = {
        name = "Stilts", worn = true, mountSeconds = 3.4, climbSeconds = 2.9, dismountSeconds = 2.2, getupSeconds = 2.3,
        groundPow = 2,
        speed = { [""] = 0.55, Run = 0.8 },
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.00125, drainRun = 1.6, drainSprint = 1.6,
        stumble = 0.025, stumbleRun = 3.0, stumbleSprint = 4.0,
        climbFall = { climbwindow = 1 }, carFall = 1, strides = true, tall = true,
        fallEndurance = 0.4,      -- a fall is a drop from a second-storey floor (the clip and sound are in AnimSets bumped/fall_stilts.xml)
    },
    -- a unicycle: balance is the whole job, so it wobbles often and falls more than the tricycle
    ["ImpracticalTransport.Unicycle"] = {
        name = "Uni", mountSeconds = 1.1, stoopSeconds = 0.8, lies = { ahead = 0.95, right = 0.2, turn = 180 },
        speed = { [""] = 0.64, Run = 0.89 },
        slip = 0.10, slipRun = 2.5, slipSeconds = { 0.8, 1.4 },      -- a wobble that usually recovers
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.001, drainRun = 1.6, drainSprint = 1.6,
        stumble = 0.02, stumbleRun = 4.0, stumbleSprint = 4.0,      -- and a real fall about every 50 s
    },
}

ImpracticalTransport.PROFILES = PROFILES

-- Ground under the rider, first match wins (lower-cased FloorMaterial property plus floor sprite name). Every number is a multiplier on top
-- of the profile and of whatever vanilla already slows walking by: speed scales the hop, stumble scales the trip chance (endurance drain
-- rises as speed falls); sound is the kind of floor for ImpracticalTransportSounds.lua, the street's without one. Unmatched ground counts as 1 and sounds like the floor of a house (NEUTRAL). In debug it is printed once so this list can be extended. scripts/find_ground.py finds each class on the map.
local SURFACES = {
    { "snow",   speed = 0.55, stumble = 2.5, sound = "Soft" },
    { "water",  speed = 0.30, stumble = 3.0, sound = "Soft" },
    { "sand",   speed = 0.50, stumble = 2.5, sound = "Soft" },
    { "dirt",   speed = 0.85, stumble = 1.5, sound = "Soft" },
    { "clay",   speed = 0.85, stumble = 1.5, sound = "Soft" },      -- blends_natural_01 Clay: the same as bare dirt
    { "grass",  speed = 0.90, stumble = 1.3, sound = "Soft" },
    { "floors_exterior_natural", speed = 0.90, stumble = 1.3, sound = "Soft" },      -- the old grass floor set (no FloorMaterial)
    -- neutral, except for a profile with `paved` (skates)
    { "road_",  speed = 1.0, stumble = 1.0, paved = true },
    { "floors_exterior_street", speed = 1.0, stumble = 1.0, paved = true },      -- sidewalks and pavers (no FloorMaterial)
    { "tilesandstone", speed = 1.0, stumble = 1.0, paved = true },
    -- under every tier1, or the slower clips never play and nobody feels the carpet
    { "floor_carpet", speed = 0.75, stumble = 1.0, sound = "Carpet" },
    { "floors_interior_carpet", speed = 0.75, stumble = 1.0, sound = "Carpet" },
}
local BUSH_STUMBLE = 4.0        -- tripping multiplier in or right before a bush or tree
local WET_RISK, WET_PAVED_RISK = 1.5, 2      -- tripping multipliers in the rain, on soft ground and on pavement
local NEUTRAL = { speed = 1, stumble = 1, sound = "Smooth" }      -- mostly the wood and tiles of a house
local TIER_SPEED = { ["0"] = 1.0, ["1"] = 0.6, ["2"] = 0.3, ["3"] = 2.6, ["4"] = 0.4 }      -- how far the clips of each tier travel, against tier 0
local WALKING = 2.05            -- tiles per second of a walker with nothing to slow them, measured
local SPEEDS = { nil, 0.6, WALKING, 1.3 * WALKING }      -- the sandbox setting Speed (default, slow, walking speed, fast): a factor, or from WALKING on the tiles per second of a ride's own walk
local LOAD_SLOWS, LOAD_SLOWS_RUN = 0.06, 0.09      -- per level of the heavy load moodle, what somebody on foot loses walking and running, measured; the engine itself stops the sprint
local RUN_STRAIN = 1.75         -- a second of running strains the muscles like this many of walking
local STUMBLE_COOLDOWN_SECONDS = 20
local DISTRACTED_RISK = 3       -- slips and falls while reading, eating or drinking, against the plain chance
local BONK_ENDURANCE = 0.1      -- what a door frame costs a rider on stilts; a real fall costs fallEndurance
local PUSHED_RISK = { walk = 12, Run = 45 }     -- falls only, there are no pedals to slip off: about one in 45 s of walking pushes and one in 12 s of running ones
local WINDED_RISK = 4           -- an exhausted rider slips and falls this many times more often on top of the plain chance

local function say(player, text) HaloTextHelper.addBadText(player, getText("IGUI_ImpracticalTransport_" .. text)) end

local function log(format, ...)
    if ImpracticalTransport.debug then print("ImpracticalTransport " .. string.format(format, ...)) end
end

-- How fast the ride's clips play, 1 = as they were made. The skates' fast clips (tier 3) go at a walker's speed already: for them the setting asks for less.
local function playbackSpeed(player, profile, tier)
    local wanted = SPEEDS[SandboxVars.ImpracticalTransport and SandboxVars.ImpracticalTransport.Speed or 1] or 1
    local factor = wanted >= WALKING and wanted / (profile.speed[""] * math.max(1, TIER_SPEED[tier] or 1)) or wanted
    return factor * (1 - (player:isRunning() and LOAD_SLOWS_RUN or LOAD_SLOWS) * player:getMoodles():getMoodleLevel(MoodleType.HEAVY_LOAD))
end

-- Runs fn; if it throws (a game patch renamed a call) it prints once and is skipped from then on, so the log is never flooded
-- (the game dumps a stack trace for every caught failure).
local broken = {}
local function guarded(name, fn, default)
    if broken[name] then return default end
    local ok, result = pcall(fn)
    if ok then return result end
    broken[name] = true
    print("ImpracticalTransport " .. name .. " disabled: " .. tostring(result))
    return default
end

local seenGround = {}
-- The SURFACES entry of a square; `forced` names a class instead of looking.
function ImpracticalTransport.groundAt(square, forced)
    if not square then return NEUTRAL end
    local label = forced or guarded("ground", function()
        local floor = square:getFloor()
        local material = floor and floor:getProperties() and floor:getProperties():get("FloorMaterial") or ""
        local sprite = floor and floor:getSprite() and floor:getSprite():getName() or ""
        local water = square:isWaterSquare() and "water " or ""   -- shallow water (deep water already stops the walk)
        local snow = getCell():gridSquareIsSnow(square:getX(), square:getY(), square:getZ()) and "snow " or ""      -- winter lies on top of the floor, which keeps its name
        return (snow .. water .. tostring(material) .. " " .. sprite):lower()
    end, "")
    for _, surface in ipairs(SURFACES) do
        if label:find("%f[%a]" .. surface[1]) then return surface end      -- at a word start, so "tilesandstone" is not sand
    end
    if not seenGround[label] then seenGround[label] = true; log("unclassified ground: %s", label) end
    return NEUTRAL
end

-- The same for the square a player is on.
function ImpracticalTransport.groundOf(player)
    return ImpracticalTransport.groundAt(player:getCurrentSquare(), ImpracticalTransport.calm and ImpracticalTransport.forceGround or nil)
end

local function isRainedOn(square)
    return guarded("rain", function() return square ~= nil and square:isOutside() and getClimateManager():isRaining() end, false)
end

local function groundUnder(player, profile)
    local square = player:getCurrentSquare()
    local ground, power = ImpracticalTransport.groundOf(player), profile.groundPow or 1
    local wet = not isRainedOn(square) and 1 or ground.paved and WET_PAVED_RISK * (profile.wetPaved or 1) or WET_RISK
    return { speed = ground.speed ^ power, stumble = ground.stumble ^ power * wet, paved = ground.paved }
end

local function bushNear(player)
    return guarded("bush", function()
        local square = player:getCurrentSquare()
        if not square then return false end
        if square:HasTree() or square:getBush() ~= nil or player:isInTrees() then return true end
        local ahead = square:getAdjacentSquare(player:getDir())
        return ahead ~= nil and (ahead:HasTree() or ahead:getBush() ~= nil)
    end, false)
end

-- Factor (0.2..1) the engine slows walking by: the in-trees walk speed variable and the character's slow factor. Missing calls count as 1.
local function vanillaSlowdown(player)
    return math.max(0.2, guarded("slowdown", function()
        local trees = player:isInTrees() and player:getVariableFloat("WalkSpeedTrees", 1) or 1      -- reads 0 outside the trees animation
        local slowed = 1 - math.min(0.8, math.max(0, player:getSlowFactor()))
        return math.min(1, trees) * slowed
    end, 1))
end

-- A profile's rate per second (drain, slip, stumble) at a gait. Walking has no multiplier: profile[kind .. ""] would be the rate itself.
local function rate(profile, kind, gait)
    return profile[kind] * (gait ~= "" and profile[kind .. gait] or 1)
end

-- Is the rider thrown off: falling, lying or getting up, whoever caused it? A stagger that stays on its feet does not count.
local DOWN = { onground = true, getup = true, falldown = true, knockeddown = true }
local function isDown(player)
    return guarded("down", function()
        local state = player:getActionStateName()
        return DOWN[state] or (state == "bumped" and player:isBumpFall())
    end, false)
end
ImpracticalTransport.isDown = isDown

-- While a timed action such as unequip, drop or place runs, step off the transport's nodes so the action's own animation can finish.
-- Walking actions (click-to-move) don't count: they are plain movement. Nor does waiting to be up from a seat, which the game puts before what a menu or a click orders. Nor what a rider can do on the move, but it distracts.
local WALKING = { ISWalkToTimedAction = true, ISWalkToTimedActionF = true, ISPathFindAction = true, ISWaitWhileGettingUp = true }
-- With a ride on the feet the hands are free for a gun, and it must stay ridden: a shotgun is racked after every shot.
local GUN = { ISRackFirearm = true, ISReloadWeaponAction = true, ISInsertMagazine = true, ISEjectMagazine = true, ISUnloadBulletsFromFirearm = true,
    ISLoadBulletsInMagazine = true, ISUnloadBulletsFromMagazine = true }
-- On stilts also what the game does standing upright: updateAim keeps the legs up. Not what bends down, nor a ride on its way on or off.
local UPRIGHT = { ISInventoryTransferAction = true, ISEquipWeaponAction = true, ISUnequipAction = true, ISWearClothing = true, ISAttachItemHotbar = true, ISDetachItemHotbar = true }
local BENDS = { Low = true, Feet = true, Legs = true }
local MEANWHILE = { ISReadABook = true, ISEatFoodAction = true, ISDrinkFluidAction = true }
local function currentAction(player)
    local ok, queue = pcall(function() return ISTimedActionQueue.getTimedActionQueue(player).queue end)
    return ok and queue[1] or {}
end
local function isUpright(player, profile)
    local action = currentAction(player)
    return profile ~= nil and profile.tall == true and UPRIGHT[action.Type] == true and not (action.item and PROFILES[action.item:getFullType()])
        and not BENDS[player:getVariableString("WearClothingLocation")]
        and not (player:getVariableString("PerformingAction") == "Loot" and BENDS[player:getVariableString("LootPosition")])      -- many of the game's actions leave that one behind
end
-- Sitting on the ground, on the tricycle or with the ride beside them, the rider does this with the left hand and keeps the ride.
function ImpracticalTransport.doesSeated(player, action)
    local profile = ImpracticalTransport.getRide(player)
    return profile ~= nil and not profile.worn and player:isSitOnGround()
end
local function isBusy(player)
    local action, profile = currentAction(player), ImpracticalTransport.getProfile(player)
    return action.Type ~= nil and not WALKING[action.Type] and not MEANWHILE[action.Type] and not action.ipRefused and not action.ipWaits
        and not (GUN[action.Type] and profile and profile.worn) and not isUpright(player, profile)
        and not (ImpracticalTransport.doesSeated(player, action) and not action.ipHandsSet)      -- with a tool in the hands the ride has to go
end
local function isDistracted(player) return MEANWHILE[currentAction(player).Type] == true end

-- The engine's climbing state the player is in (climbfence, climbwindow, climbwall, ...), or nil.
local function climbing(player)
    local state = guarded("climbing", function() return player:getActionStateName():lower() end, "")
    return state:find("climb", 1, true) == 1 and state or nil
end

-- Riding something of another mod? Then what we wear on the feet does nothing.
local OTHER_RIDES = { "BicycleActive", "SkateboardActive", "ScooterActive" }
local function onOtherRide(player)
    for _, variable in ipairs(OTHER_RIDES) do
        if player:getVariableBoolean(variable) then return true end
    end
    return false
end

-- The profile to ride by: nil in a car or on another mod's ride. Unlike isRiding it does not mind a short break, such as taking the book out of the bag.
function ImpracticalTransport.getRide(player)
    if player:getVehicle() or onOtherRide(player) then return nil end
    return ImpracticalTransport.getProfile(player)
end

-- True with this chance, scaled by the player's fall rate option: every accident goes through here.
local function accident(chance) return ZombRandFloat(0, 1) < chance * ImpracticalTransport.option("fallRate") end

function ImpracticalTransport.getProfile(player)
    local item = player:getPrimaryHandItem()
    local profile = item and PROFILES[item:getFullType()]
    if profile then return profile end
    return guarded("worn", function()
        local worn = player:getWornItems()
        for i = 0, worn:size() - 1 do
            local wornProfile = PROFILES[worn:get(i):getItem():getFullType()]
            if wornProfile and wornProfile.worn then return wornProfile end
        end
    end, nil)
end

-- What each local player's ride is doing. Times ending in Until or At are getTimestampMs() values, nil while the thing is not going on.
--   kind: the Name of the last transport, so its anim variables can be cleared after the item is gone
--   last: the profile of the tick before, false for none; putOn: a worn ride was put on and its mount clip is still to come
--   lost: names of profiles, or profile and tier, or profile and "Fall", whose clips failed to load; place, stuckIn: where, and in which node without a clip, they were at the last check
--   staysOn: they get up from resting on the tricycle, and never leave it
--   after: the transition that follows the one going on, and its length; pickedUp: the ride comes from the ground: up with it first
--   sat: on stilts they sit or lie down, or are getting up from that
--   seated: they sit or lie down, or are getting up from that
--   onSeat: the same on a chair or a bed only, from the side-step to it on: a held ride has no place there and is out of sight
--   still: they cannot move, because they are getting on
--   owed, strain: the endurance the ride has cost, and the seconds of walking pace the muscles have worked, since the server was last told
--   streak: seconds of riding since the last fall
--   pushing: the rider this player pushes, nil for none; grab: how far they still are from arm's length; rolled: the tricycle has rolled in this push
--   pushUntil, rollTo: they let go, and stay with the tricycle until then or that place
--   pushed: the gait a friend pushes this player at, nil for none; helper, helperUntil: that friend, and until when they are kept standing after letting go
--   stirredAt: they last moved, turned, got up or did something off the stilts; aimUntil: the legs stay on the stilts until then; handMask, handItem: the engine's own LeftHandMask meanwhile, and the item it is for
--   sent: every anim variable we set, with its value; climb: the climbing state the rider is in; square: the square they stood on last tick
local riders = {}
local function riderOf(player)
    local num = player:getPlayerNum()
    riders[num] = riders[num] or { riding = false, aimBlocked = false, stumbleAfter = 0, nextPaceLog = 0, sent = {}, resendAt = 0, owed = 0, strain = 0, payAt = 0, checkAt = 0, lost = {} }
    return riders[num]
end

Events.OnCreatePlayer.Add(function(num) riders[num] = nil end)      -- a new character has none of the variables set yet

-- Our anim variables reach the other players through the engine: it sends those on its sync list whenever they are set, to whoever is near. So set them only
-- when they change ("" is what they start as), and repeat them now and then for players who came near later.
local RESEND_SECONDS = 5
-- The engine's own LeftHandMask, spelled our way: it sets that one every tick for a knife next to a zombie, and what is on the list is sent every time it is set.
-- The list minds the case, the variables do not: so ours are sent and the engine's are not.
local HAND_MASK = "leftHandMask"
for _, variable in ipairs({ "RideSpeed", "RideFall", "RideGetUp", "TrikePushed", "TrikePushing", "TrikePushes", HAND_MASK }) do addVariableToSyncList(variable) end
for _, profile in pairs(PROFILES) do
    for _, variable in ipairs({ "Active", "Tier", "Transition", "Stall", "Coast", "CoastGait" }) do addVariableToSyncList(profile.name .. variable) end
end
local function set(player, variable, value)
    local sent = riderOf(player).sent
    if sent[variable] == value or value == "" and sent[variable] == nil then return end
    sent[variable] = value
    player:setVariable(variable, value)
end
local function resend(player, rider)
    if not isClient() or getTimestampMs() < rider.resendAt then return end
    rider.resendAt = getTimestampMs() + RESEND_SECONDS * 1000
    if rider.sent.RideSpeed then player:setVariable("RideSpeed", rider.sent.RideSpeed) end      -- before the variables that start a node
    for variable, value in pairs(rider.sent) do player:setVariable(variable, value) end
end

-- Endurance belongs to the server, which overwrites what a client sets: add up what the ride costs and have it taken there
-- (lua/server/ImpracticalTransportEndurance.lua; in single player that is this same game).
local function tire(player, cost) riderOf(player).owed = riderOf(player).owed + cost end
local function payEndurance(player, rider)
    if rider.owed == 0 or getTimestampMs() < rider.payAt then return end
    sendClientCommand(player, "ImpracticalTransport", "tire", { cost = rider.owed, strain = rider.strain, ride = rider.kind })
    rider.owed, rider.strain, rider.payAt = 0, 0, getTimestampMs() + 1000
end

function ImpracticalTransport.isRiding(player) return player:isLocalPlayer() and riderOf(player).riding end

-- Ends whatever is timed: a mount, a slip, a glide.
local function clearTimed(player, rider)
    rider.after = nil
    if rider.mountUntil then rider.mountUntil = nil; set(player, rider.kind .. "Transition", "") end
    if rider.slipUntil then rider.slipUntil = nil; set(player, rider.kind .. "Stall", false) end
    if rider.coastUntil then rider.coastUntil = nil; set(player, rider.kind .. "Coast", false) end
    rider.wasMoving, rider.noiseAt, rider.fighting = false, nil, nil
end

local function setRiding(player, rider, riding)
    rider.riding = riding
    set(player, rider.kind .. "Active", riding)
    log("riding=%s", tostring(riding))
end

-- Trips the rider the way vanilla's debug "stagger and fall" does (the same bump variables).
function ImpracticalTransport.stumble(player, profile, endurance)
    if isDistracted(player) then ISTimedActionQueue.clear(player) end      -- there goes the book
    riderOf(player).stumbleAfter = getTimestampMs() + STUMBLE_COOLDOWN_SECONDS * 1000
    player:setBumpType("stagger")
    player:setVariable("BumpDone", false)
    player:setVariable("BumpFall", true)
    player:setVariable("BumpFallType", "pushedFront")
    tire(player, endurance or profile.fallEndurance or 0.1)
    log("stumble")
end

-- The feet lose the pedals for a moment (the slip nodes); sometimes that ends in a fall, likelier when running or winded.
function ImpracticalTransport.slip(player, profile)
    local seconds = ZombRandFloat(profile.slipSeconds[1], profile.slipSeconds[2])
    riderOf(player).slipUntil = getTimestampMs() + seconds * 1000
    set(player, profile.name .. "Stall", true)
    log("slip %.1fs", seconds)
    if profile.slipFall and not ImpracticalTransport.calm then
        local endurance = player:getStats():get(CharacterStat.ENDURANCE)
        if accident(profile.slipFall * (player:isRunning() and 1.5 or 1) * (2 - endurance)) then ImpracticalTransport.stumble(player, profile) end
    end
end

-- Before getting into a car; true: it went wrong, the rider lies next to it instead.
function ImpracticalTransport.failToEnterCar(player)
    local profile = ImpracticalTransport.getProfile(player)
    if not (profile and profile.carFall and accident(profile.carFall)) then return false end
    if profile.tall then say(player, "TooTallForCar") end
    ImpracticalTransport.stumble(player, profile)
    return true
end

-- Before a transport is taken in hand or put on; true: refused, since one for the hands and one for the feet do not go together.
function ImpracticalTransport.refuseSecond(player, action)
    local wanted, ridden = PROFILES[action.item:getFullType()], ImpracticalTransport.getProfile(player)
    if not wanted or not ridden or not wanted.worn == not ridden.worn then return false end
    say(player, "OneAtATime")
    action.ipRefused = true      -- it is still there for a moment: the ride goes on meanwhile
    return true
end

-- Before an action is queued; true: refused. The game's exercises and dragging a body would play at ordinary height, with the stilts in the floor; and the
-- game drops the order to put on broken shoes without a word.
local GROUNDED = { ISFitnessAction = true, ISGrabCorpseAction = true }
function ImpracticalTransport.refuseAction(action)
    local player = action.character
    if not instanceof(player, "IsoPlayer") or not player:isLocalPlayer() then return false end
    local profile = ImpracticalTransport.getRide(player)
    local why = GROUNDED[action.Type] and profile and profile.tall and "NotOnStilts"
        or action.Type == "ISWearClothing" and action.item and PROFILES[action.item:getFullType()] and action.item:isBroken() and "Broken"
    if why then say(player, why) end
    if why and action.Type == "ISGrabCorpseAction" then ISTimedActionQueue.clear(player) end      -- the game has already queued the walk there and emptying the hands
    if why and action.fitness then action.fitness:setCurrentExercise(nil) end      -- making the action has set it, and the window waits for its end to put back what it took off
    return why and true or false
end

-- The rider climbs over or through something: off a held transport and on again after it, which updateRiding does; on skates it can end in a fall.
local function updateClimb(player, rider, profile)
    local state, last = climbing(player), rider.climb
    rider.climb = state
    if state or not last then return end
    if profile.climbFall and not isDown(player) and accident(profile.climbFall[last] or 0) then ImpracticalTransport.stumble(player, profile) end
end

-- On stilts a low fence is one tall step, no key needed: walk at it.
local EDGE = 0.6      -- how near its edge of the square the rider has to be, in tiles; the engine stops a walker about 0.5 from a fence
local function strideOver(player)
    local square, dx, dy = player:getCurrentSquare(), player:getForwardDirectionX(), player:getForwardDirectionY()
    if not square then return end
    local x, y = player:getX() % 1, player:getY() % 1
    -- direction, how much the rider faces it, how far that edge is, and what a low fence there is called: it belongs to the square south or east of it
    for _, way in ipairs({ { IsoDirections.E, dx, 1 - x, IsoFlagType.HoppableW, true }, { IsoDirections.W, -dx, x, IsoFlagType.HoppableW },
        { IsoDirections.S, dy, 1 - y, IsoFlagType.HoppableN, true }, { IsoDirections.N, -dy, y, IsoFlagType.HoppableN } }) do
        local next = way[2] > 0.5 and way[3] < EDGE and square:getAdjacentSquare(way[1])
        if next and (way[5] and next or square):has(way[4]) and player:isSafeToClimbOver(way[1]) then
            log("stride over")
            player:climbOverFence(way[1])
            return
        end
    end
end

function ImpracticalTransport.throughDoor(from, to)
    return (to:getRoom() or from:getRoom()) and from:getDoorTo(to) ~= nil and from:DistTo(to) < 1.5
end

-- What a step onto another square can do: a door is a head too low for stilts (through it, but on the face), and stairs are no place for skates.
local function updateStep(player, rider, profile)
    local square, last = player:getCurrentSquare(), rider.square
    rider.square = square
    if not square or not last or square == last or last:DistTo(square) > 1.5 or isDown(player) then return end
    if profile.tall and ImpracticalTransport.throughDoor(last, square) and accident(1) then
        say(player, "Bonk")
        ImpracticalTransport.stumble(player, profile, BONK_ENDURANCE)
    elseif profile.stairFall and square:HasStairs() and not last:HasStairs() then
        log("stairs")
        if accident(profile.stairFall) then ImpracticalTransport.stumble(player, profile) end
    end
end

-- A swing, a shove or a stomp pushes the wheels away once it is over. Guns do not count.
local function updateFight(player, rider, profile)
    local weapon = player:getPrimaryHandItem()
    local swinging = player:isAttacking() and not (weapon and instanceof(weapon, "HandWeapon") and weapon:isRanged())
    local fighting = swinging or player:isPerformingShoveAnimation() or player:isPerformingStompAnimation()
    local over = rider.fighting and not fighting
    rider.fighting = fighting
    if not over or isDown(player) then return end
    log("fought")
    if accident(profile.fightFall) then ImpracticalTransport.stumble(player, profile) end
end

-- Aiming on stilts or skates: the game's own clips stand on the ground and walk, so ours keep the legs and the height (maskingleft/aim_*, strafe_*). That layer is the
-- game's own, for a bag or a torch in the left hand: it gets its value back afterwards, and a little late, or the rider dips on the way out of the aim.
local AIM_ENDS_SECONDS, STILL_SECONDS = 0.4, 0.45
local function updateAim(player, rider, legs)
    local now, mask, onStilts = getTimestampMs(), player:getVariableString(HAND_MASK), legs == "stilts"
    local ours = legs or rider.sent[HAND_MASK]
    if player:getSecondaryHandItem() ~= rider.handItem then      -- put away or swapped meanwhile: the engine does not tell, with ours in the variable
        rider.handItem, rider.handMask = player:getSecondaryHandItem(), ""
        if ours and mask == ours then      -- and what to do with a bucket it only works out while the variable is empty
            player:setVariable("LeftHandMask", "")      -- not sent: for the others the legs stay up
            mask = player:getVariableString(HAND_MASK)
        end
    end
    if not legs then rider.aimUntil = nil end      -- an action that bends down says so a moment late: nothing of it may be left when it ends
    if player:isAiming() or onStilts and player:getActionStateName():lower() == "strafe"      -- the last step to a near seat
        or onStilts and not rider.mountUntil and isUpright(player, ImpracticalTransport.getProfile(player)) then rider.aimUntil = now + AIM_ENDS_SECONDS * 1000 end
    -- Standing still they are on it already: the engine lowers the rider before we hear of the aim. Not before the idle clip has blended in, or the legs jump;
    -- not while turning on the spot, whose clip the engine does not play with this layer on; not with a bag in the hand.
    if not onStilts or player:isPlayerMoving() or player:isTurning() or rider.mountUntil or player:getActionStateName():lower() ~= "idle" then rider.stirredAt = now end
    local stands = onStilts and now > (rider.stirredAt or 0) + STILL_SECONDS * 1000 and (mask == "" or mask == ours and rider.handMask == "")
    if legs and (stands or now < (rider.aimUntil or 0)) then
        if mask ~= ours then
            rider.handMask = mask ~= "RaiseHand" and mask or ""      -- that one the engine sets again itself, for as long as it holds
            player:setVariable(rider.sent[HAND_MASK] and "LeftHandMask" or HAND_MASK, ours)      -- sent once, not every time the engine's is replaced
        end
        rider.sent[HAND_MASK] = ours      -- so that it is repeated for players who come near later
    elseif rider.sent[HAND_MASK] then
        rider.sent[HAND_MASK] = nil
        player:setVariable(HAND_MASK, mask == ours and rider.handMask or mask)      -- also when the engine was first: the others still have ours
    end
end

-- None of these is a weapon: no aiming, no swinging, no shoving while one is in hand (those poses would hold it at odd angles). But with a zombie near,
-- a rider who tries to fight lets go of it, and one who is attacked is knocked off: they stand beside it with free hands.
local THREAT_TILES, LOOK_AROUND_MS = 6, 250
local function isThreatened(player, rider)
    if getTimestampMs() < (rider.lookAt or 0) then return rider.threatened end
    rider.lookAt, rider.threatened = getTimestampMs() + LOOK_AROUND_MS, false
    local zombies = getCell():getZombieList()
    for i = 0, zombies:size() - 1 do
        local zombie = zombies:get(i)
        if math.abs(zombie:getZ() - player:getZ()) < 1 and zombie:DistTo(player) < THREAT_TILES and not zombie:isDead() and not zombie:isFakeDead() then rider.threatened = true; break end      -- z is a fraction on stairs
    end
    return rider.threatened
end
local function blockFighting(player, rider, isHeld)
    local blocked = isHeld and (player:getVehicle() ~= nil or not isThreatened(player, rider))
    local noAim = blocked and not player:isSitOnGround()      -- sitting beside it they turn by aiming, to look around
    if noAim ~= rider.noAim then
        rider.noAim = noAim
        player:setIgnoreAimingInput(noAim)
    end
    if blocked ~= rider.aimBlocked then
        rider.aimBlocked = blocked
        player:setAuthorizeMeleeAction(not blocked)
        player:setAuthorizeShoveStomp(not blocked)
    end
    if not isHeld or isDown(player) or player:getVehicle() then return end
    local isHit = player:getActionStateName():lower():find("hitreaction", 1, true) == 1
    if not isHit and (blocked or not (player:isAiming() or player:isAttacking() or player:isDoShove())) then return end
    log("let go: %s", isHit and "hit" or "fights")
    ISTimedActionQueue.clear(player)
    player:dropHandItems()      -- the engine's own: at once, and the server hears of it
end

-- Free to take up or lay down a ride: on their feet, and with nothing else going on.
function ImpracticalTransport.canPickUp(player)
    local rider = riderOf(player)
    return player:isLocalPlayer() and not player:isDead() and not player:getVehicle() and not player:hasTimedActions() and not player:isAiming() and not rider.mountUntil
        and not rider.pushing and not rider.pushed and not isDown(player) and not climbing(player) and not onOtherRide(player)
        and player:getActionStateName():lower():find("^siton") == nil and player:getActionStateName() ~= "onbed"
end

-- Now and then the game fails to load a clip (docs/research/engine-notes.md, area 6). Its node then plays nothing: the rider is stuck in it until the game is
-- restarted. Seen for two checks in a row, the ride goes on with the clips of another tier, or, when those cannot help, the rider walks.
local CHECK_SECONDS = 1
local function updateLostClips(player, rider, name, tier)
    if getTimestampMs() < rider.checkAt then return end
    rider.checkAt = getTimestampMs() + CHECK_SECONDS * 1000
    local place, stuckIn = player:getX() .. " " .. player:getY(), nil
    if place == rider.place and player:getActionStateName() ~= "idle" and not (rider.slipUntil or rider.mountUntil or rider.coastUntil) then
        local node, playing = tostring(player:getAnimationDebug()):match("Node: (%S+)%s+AnimTrack:%s*(%a+)")
        stuckIn = playing ~= "Anim" and node or nil
    end
    rider.place = place
    if not stuckIn or stuckIn ~= rider.stuckIn then rider.stuckIn = stuckIn; return end
    rider.stuckIn = nil
    if isDown(player) then      -- without its clip a fall never ends: from now on the game's own takes over
        if rider.lost[name .. "Fall"] then return end
        rider.lost[name .. "Fall"] = true
    elseif player:isPlayerMoving() and not rider.climb then
        rider.lost[name .. tier] = true
    else
        rider.lost[name] = true
    end
    print("ImpracticalTransport lost the animation of " .. stuckIn .. "; restarting the game brings it back")
    say(player, "LostAnimation")
end

-- RideFall: whose fall the next one would be, set before it begins, whoever causes it; one that has begun goes on even if the ride is gone.
-- RideGetUp: whose get-up follows such a fall, or with Rest behind it a rest on the ground, or on stilts a drop that ends face down. The engine also gets up from chairs, beds and fences: those are not ours.
local function updateFall(player, rider, ridden)
    local down, fall, getUp = isDown(player), rider.sent.RideFall or "", rider.sent.RideGetUp or ""
    if down and fall ~= "" then updateLostClips(player, rider, fall) end
    if down and player:getActionStateName() ~= "getup" and getUp:find("Rest", 1, true) then getUp = "" end      -- knocked over while they rested
    rider.staysOn = down and getUp == "TrikeRest"
    if not down then fall, getUp = ridden and ridden.name or "", "" end
    if rider.lost[fall .. "Fall"] then fall, getUp = "", "" end
    local state = player:getActionStateName()
    -- after a drop the game's own get-up would leave a rider on stilts floating; clambering up starts on the belly
    if down and (state == "bumped" or state == "knockeddown" and ridden and ridden.tall and player:getVariableBoolean("fallOnFront")) then getUp = fall end
    if ridden and not ridden.tall and state:find("sitonground", 1, true) == 1 then getUp = ridden.name .. "Rest" end      -- before they stand up, or the game's own clip begins
    set(player, "RideFall", fall)
    set(player, "RideGetUp", getUp)
end

-- On a chair or a bed; isSeated: or on the ground.
function ImpracticalTransport.isOnSeat(player)
    local state = player:getActionStateName():lower()
    return state == "sitonfurniture" or state == "onbed"
end
local function isSeated(player)
    return ImpracticalTransport.isOnSeat(player) or player:getActionStateName():find("siton", 1, true) == 1
end

-- Tells a fallen rider how long they had kept going, and whether that is their best on this ride (kept with the character).
local STREAK_SECONDS = 10      -- shorter ones are not worth mentioning
local function updateStreak(player, rider)
    if player:getActionStateName() ~= "getup" then rider.seated = isSeated(player) end      -- a get-up from a seat ends no streak; some falls, over a fence or into a wall, show up only as one
    if not rider.streak or not isDown(player) or rider.seated then return end
    local seconds = math.floor(rider.streak)
    rider.streak = nil
    if seconds < STREAK_SECONDS then return end
    local text = seconds < 120 and getText("IGUI_ImpracticalTransport_StreakSeconds", tostring(seconds)) or getText("IGUI_ImpracticalTransport_StreakMinutes", tostring(math.floor(seconds / 60)), tostring(seconds % 60))
    local saved = player:getModData()
    saved.ImpracticalTransportBest = saved.ImpracticalTransportBest or {}
    local best = saved.ImpracticalTransportBest[rider.kind]
    if not best or seconds > best then
        saved.ImpracticalTransportBest[rider.kind] = seconds
        player:transmitModData()
        if best then text = text .. " " .. getText("IGUI_ImpracticalTransport_PersonalBest") end
    end
    HaloTextHelper.addGoodText(player, text)
    log("streak %d best %s: %s", seconds, tostring(best), text)
end

-- Notices a worn ride being put on, and the item of a dismount being gone: that ends the clip, and from the stilts the rider still has to get up from the ground.
local DISMOUNT_LIMIT_SECONDS = 20      -- the dismount clip stays until then; this is only for when that never comes
local function updateItem(player, rider, profile)
    local last = rider.last
    rider.last = profile or false
    if profile and profile.worn and profile.mountSeconds then
        if last == false or last and last ~= profile then rider.putOn = true end      -- not on joining the game with them on (nil)
    else
        rider.putOn = nil
    end
    if not profile and last and rider.mountUntil and not rider.riding then
        rider.mountUntil = getTimestampMs() + (last.getupSeconds or 0) * 1000
        rider.after = nil
        if last.getupSeconds then set(player, last.name .. "Transition", "getup") end
    end
end

-- On the ride, or on the way on or off it; not while an action keeps the rider busy beside it.
function ImpracticalTransport.isMounted(player)
    local rider = riderOf(player)
    return rider.riding == true or rider.mountUntil ~= nil
end

-- On the way up on the stilts, when they were put on, after a fall or after sitting: every other clip would end that.
function ImpracticalTransport.isClimbingUp(player)
    local rider, profile = riderOf(player), ImpracticalTransport.getProfile(player)
    return profile ~= nil and profile.tall == true and (rider.riding == true and rider.mountUntil ~= nil or isDown(player) and rider.sent.RideGetUp == profile.name)
end

-- The actions hide a held ride while their arms move (ImpracticalTransportActions.lua). This is for the moments around it: the arms are still on their way
-- back when the mount clip starts, a fall in the middle of an action leaves the ride beside the rider, and after the get-up the action goes on.
-- What an action says the hands show beats the engine's switch (setHideWeaponModel), so in a fall the action itself has to show the ride and hide it again.
local ARMS_BACK_SECONDS = 0.15      -- the engine takes another tenth of a second to draw or hide something in the hand
local OWN_SWITCH = { "window", "wall", "rope", "ladder" }      -- the game's states with such names turn the switch on once, and off when they end; climbfence does not
local function ownsSwitch(player)
    local state = guarded("sight", function() return player:getActionStateName():lower() end, "")
    for _, part in ipairs(OWN_SWITCH) do
        if state:find(part, 1, true) then return true end
    end
    return false
end
local function updateSight(player, rider, isHeld)
    local action, down = currentAction(player), isDown(player)
    if isHeld and down and action.ipHidden then
        action:setOverrideHandModels(player:getPrimaryHandItem(), nil)
        action.ipLies = true
    elseif action.ipLies and not down then
        action:setOverrideHandModels(nil, nil)
        action.ipHidden, action.ipLies = true, nil
    end
    local taken = action.Type == "ISEquipWeaponAction" and action.item and PROFILES[action.item:getFullType()] ~= nil      -- a ride on its way into the hand
    rider.besideIt = isBusy(player) and not down and not rider.riding and not rider.mountUntil
    local hidden = rider.besideIt and (action.ipHidden or taken or isHeld and not action.ipHandsSet) or not down and (isHeld and rider.sightAt ~= nil and getTimestampMs() < rider.sightAt)
        or isHeld and rider.onSeat and (action.ipHidden or not action.ipHandsSet)
    if hidden ~= (rider.hidden or false) and not ownsSwitch(player) then
        rider.hidden = hidden
        player:setHideWeaponModel(hidden)
    end
end
-- The engine shows the hands again at the end of every action, after the player's update: without this the ride is there for one picture.
Events.OnTick.Add(function()
    for i = 0, getNumActivePlayers() - 1 do
        local player = getSpecificPlayer(i)
        local rider, action = player and riderOf(player), player and currentAction(player)
        -- an action with an item of its own is over, and nothing or one without comes next: the ride in the hand stays hidden until the next update
        if rider and rider.besideIt and (action.ipHidden or not action.ipHandsSet) then
            local profile = ImpracticalTransport.getProfile(player)
            if profile and not profile.worn then rider.hidden = true end
        end
        if rider and rider.hidden and not player:isHideWeaponModel() and not ownsSwitch(player) then player:setHideWeaponModel(true) end
    end
end)

-- The game's way up from a seat ends with the feet on the floor: on stilts the rider clambers up from there, right after it.
local function climbAfterSitting(player, rider, profile)
    if isSeated(player) then
        rider.sat = profile.tall
    elseif rider.sat and player:getActionStateName() == "getup" then
        rider.mountUntil = getTimestampMs() + profile.climbSeconds * 1000      -- counts from the end of the get-up
        set(player, rider.kind .. "Transition", "climb")
    else
        rider.sat = nil
    end
end

-- The clip that gets the rider on does not carry them, but a movement key would put the engine in another state, where the clip starts over.
local function holdStill(player, rider)
    if isDown(player) then rider.still = nil; return end      -- the engine holds a fallen player itself, and lets go of them
    local still = rider.mountUntil ~= nil and (rider.riding and not isSeated(player) or currentAction(player).Type == "ImpracticalTransportLayDownAction")      -- a key gets them up from a seat
    local map = ISWorldMap_instance and ISWorldMap_instance:isVisible()      -- it has the same block of its own, and ends it when it closes
    if still or rider.still and not map then player:setBlockMovement(still) end      -- every tick, since closing the map in the middle ends ours too
    rider.still = still
end

-- Gets the rider on or off, playing the mount or dismount clip; true while riding.
local function updateRiding(player, rider, profile)
    updateItem(player, rider, profile)
    if profile and profile.name ~= rider.kind then      -- another item took the last one's place: nothing of the old ride may keep playing
        if rider.kind then clearTimed(player, rider); setRiding(player, rider, false) end
        rider.kind, rider.streak = profile.name, nil
    end
    local isHeld = profile ~= nil and not profile.worn
    local sat = rider.onSeat
    local state, goal = player:getActionStateName():lower(), currentAction(player).goal
    if state ~= "getup" then rider.onSeat = ImpracticalTransport.isOnSeat(player) or goal ~= nil and goal[1] == "SitOnFurniture" and (sat or state == "strafe") end      -- the last step to a near seat is a side-step, on foot
    local thrown = isHeld and (isDown(player) and not rider.staysOn or rider.onSeat or climbing(player) ~= nil or player:getVehicle() ~= nil)      -- the rider mounts anew once that is over
    -- Somebody on the ground gets up first: ending the ride in the middle of that would throw them back onto the belly.
    local riding = ImpracticalTransport.getRide(player) ~= nil and not thrown and (isDown(player) or not isBusy(player) and not (rider.putOn and (isUpright(player, profile) or GUN[currentAction(player).Type]))) and not rider.lost[profile.name]
    local action = currentAction(player)
    if action.ipPicksUp then rider.pickedUp = true elseif action.Type ~= nil or riding and rider.riding then rider.pickedUp = nil end
    if riding ~= rider.riding then
        clearTimed(player, rider)
        setRiding(player, rider, riding)
        rider.sightAt = riding and isHeld and (rider.besideIt or sat) and getTimestampMs() + ARMS_BACK_SECONDS * 1000 or nil      -- not after a swap cancelled on the way off: that never hid it
        local stepsOff = not riding and profile and action.ipDismount
        if riding and (isHeld or rider.putOn) or stepsOff then      -- any other action has arms of its own and hides a held ride: no clip for that
            rider.putOn = nil
            local first, seconds = riding and "mount" or "dismount", stepsOff and DISMOUNT_LIMIT_SECONDS or profile.mountSeconds
            if riding and rider.pickedUp and profile.stoopSeconds then
                first, seconds, rider.after = "pickup", profile.stoopSeconds, { "mount", profile.mountSeconds }
            elseif stepsOff and action.Type == "ImpracticalTransportLayDownAction" and profile.stoopSeconds then
                seconds, rider.after = profile.mountSeconds, { "laydown", DISMOUNT_LIMIT_SECONDS }
            end
            rider.mountUntil = getTimestampMs() + seconds * 1000
            set(player, rider.kind .. "Transition", first)
        end
    end
    if riding then climbAfterSitting(player, rider, profile) end
    if rider.mountUntil and getTimestampMs() > rider.mountUntil then
        local after = rider.after
        rider.after, rider.mountUntil = nil, after and getTimestampMs() + after[2] * 1000
        set(player, rider.kind .. "Transition", after and after[1] or "")
    end
    holdStill(player, rider)
    updateSight(player, rider, isHeld)
    return riding
end

-- Skates do not stop at once: when the rider stops moving the coast clip carries them on for a moment, or the stop ends in a fall.
local function updateCoast(player, rider, profile)
    local now, moving = getTimestampMs(), player:isPlayerMoving()
    if moving and (player:isRunning() or player:isSprinting()) then rider.ranAt = now end
    if player:isAiming() then moving = false; rider.wasMoving = false end      -- small steps, eyes on the target: no gliding on and no fall from stopping
    if rider.coastUntil and (moving or now > rider.coastUntil) then
        local from = rider.coastFrom
        log("coast distance %.2f tiles", math.sqrt((player:getX() - from.x) ^ 2 + (player:getY() - from.y) ^ 2))
        rider.coastUntil = nil
        set(player, profile.name .. "Coast", false)
    elseif rider.wasMoving and not moving and not isDown(player) then
        local gait = now - (rider.ranAt or 0) < 300 and "run" or "walk"      -- the game forgets that they ran as soon as the keys are up
        -- on purpose not `gait`: with real keys this is the chance after a walk, and players are used to it
        local fallChance = profile.stopFall[player:isRunning() and "run" or "walk"] * (2 - player:getStats():get(CharacterStat.ENDURANCE)) * groundUnder(player, profile).stumble
        if not ImpracticalTransport.calm and accident(fallChance) then
            ImpracticalTransport.stumble(player, profile)
        else
            rider.coastUntil, rider.coastFrom = now + profile.coast[gait] * 1000 / playbackSpeed(player, profile, player:getVariableString(profile.name .. "Tier")), { x = player:getX(), y = player:getY() }
            set(player, profile.name .. "CoastGait", gait == "run" and "Run" or "walk")
            set(player, profile.name .. "Coast", true)
            log("coast %s", gait)
        end
    end
    rider.wasMoving = moving
end

local function tierFor(profile, pace, ground, lost)
    local tier = profile.bogged and ground.speed < profile.bogged and "4" or profile.tierFast and pace >= profile.tierFast and "3" or pace >= profile.tier1 and "0" or pace >= profile.tier2 and "1" or "2"
    if not lost[profile.name .. tier] then return tier end
    for _, other in ipairs({ "0", "1", "2" }) do
        if not lost[profile.name .. other] then return other end
    end
    lost[profile.name] = true
    return tier
end

-- Once a second while moving: every input to the pace and the speed it should give, so a test can compare it with the measured one.
local function logPace(player, rider, profile, ride)
    if not ImpracticalTransport.debug or getTimestampMs() < rider.nextPaceLog then return end
    rider.nextPaceLog = getTimestampMs() + 1000
    -- the clip that plays decides the speed, and it can differ from the engine's gait flag (a bot's walk order sets isRunning but plays the walk clip)
    local clip = tostring(player:getAnimationDebug()):match("Anim: (%S+)") or ""
    local speed = profile.speed[clip:find("Sprint", 1, true) and "Sprint" or clip:find("Run", 1, true) and "Run" or ""]
    log("pace clip=%s gait=%s tired=%.2f vanilla=%.2f ground=%.2f risk=%.2f pace=%.2f tier=%s expected=%.2f",
        clip, ride.gait == "" and "walk" or ride.gait, ride.tired, ride.vanilla, ride.ground.speed, ride.ground.stumble, ride.pace, ride.tier, speed and speed * TIER_SPEED[ride.tier] * ride.playback or -1)
end

-- What zombies hear; what players hear is in ImpracticalTransportSounds.lua. The pogo's timer is as long as its hop clip, the same at every gait and tier.
local function updateNoise(player, rider, noise, paved, playback)
    if noise.pavedOnly and not paved then rider.noiseAt = nil; return end
    local now, period = getTimestampMs(), noise.period * 1000 / playback
    if not rider.noiseAt then
        rider.noiseAt = now + noise.at * period
    elseif now >= rider.noiseAt then
        rider.noiseAt = now - rider.noiseAt > period and now + period or rider.noiseAt + period      -- after a long stall start over, no burst of noises
        log("noise")
        guarded("noise", function() addSound(player, player:getX(), player:getY(), player:getZ(), noise.radius, noise.radius) end)
    end
end

-- Moving tires the rider: fitter ones slower, slow ground more. The muscles ache too, how much is up to ImpracticalTransportEndurance.lua.
local function drainEndurance(player, profile, ride)
    tire(player, rate(profile, "drain", ride.gait) * (1.5 - ride.fitness * 0.05) / math.max(0.2, ride.terrain) * ride.seconds)
    local rider = riderOf(player)
    rider.strain = rider.strain + (ride.gait == "" and 1 or RUN_STRAIN) * ride.seconds
end

-- Random slips and falls: rarer for fit riders, much likelier once winded; never while mounting, and no second fall within the cooldown.
local function rollAccidents(player, rider, profile, ride)
    if ImpracticalTransport.calm or rider.mountUntil or rider.threatened and not profile.worn then return end      -- with zombies near a fall would be the end
    if profile.fightFall and player:isAiming() then return end      -- fallen for no reason they could see; a swing has its own chance
    local risk = (rider.pushed and PUSHED_RISK[rider.pushed] or 1) * (1 + (1 - ride.endurance) * WINDED_RISK) * ride.ground.stumble * (isDistracted(player) and DISTRACTED_RISK or 1) * ride.seconds
    if profile.slip and not rider.pushed and not rider.slipUntil and accident(rate(profile, "slip", ride.gait) * risk) then
        ImpracticalTransport.slip(player, profile)
    end
    if getTimestampMs() < rider.stumbleAfter then return end
    local chance = rate(profile, "stumble", ride.gait) * risk * (1.5 - ride.fitness * 0.1) * (bushNear(player) and BUSH_STUMBLE or 1)
    if accident(chance) then ImpracticalTransport.stumble(player, profile) end
end

-- A friend can push a tricycle: walk or run at its back. Each player sees the other up to half a second late, so only the friend's game judges who is behind whom.
-- It names the rider in TrikePushes, and heaves on the spot (TrikePushing) until the rider's game has answered with TrikePushed and the tricycle rolls.
-- Late as they are, both games keep the pair at arm's length: the friend goes along with the tricycle they see, and the rider's game puts the friend it sees behind the rider.
local PUSH_REACH = { from = 0.1, to = 1.1, aside = 0.5 }      -- where the friend is, in tiles behind the rider
local PUSH_LOST = { from = -0.4, to = 2.0, aside = 0.8 }      -- and how far off they may get before it is over
local ARMS_LENGTH = 0.7
local SAME_WAY = 0.7            -- how alike the two must face to begin (the cosine, 45 degrees)
local STILL_SAME_WAY = 0.2      -- and to go on: two keys at a time only give eight directions; turning away ends it
local GRAB_SPEED = 8            -- how fast the friend gets to arm's length: the share of the way per second
local ROLL_OUT_LIMIT = 2        -- seconds: a friend who lets go stays with the tricycle until it has stopped on their screen too, but no longer than this
local LET_GO_SECONDS = 0.6      -- the rider's game keeps the friend standing this long after they have stopped, until their true place has arrived
local function isBehind(ahead, aside, reach) return ahead > reach.from and ahead < reach.to and aside < reach.aside end
local function findOther(player, matches)
    local others = isClient() and getOnlinePlayers()
    for i = 0, others and others:size() - 1 or -1 do
        local other = others:get(i)
        if other ~= player and matches(other) then return other end
    end
end
local function wallBetween(from, to) return guarded("wall", function() return from ~= nil and to ~= nil and from ~= to and from:isBlockedTo(to) end, false) end
-- Puts the friend behind the rider, `aside` ({ x, y } in tiles) from the exact spot; not through a wall, into furniture or off a roof.
local function placeBehind(friend, rider, aside)
    guarded("push", function()
        local x, y = rider:getX() - rider:getForwardDirectionX() * ARMS_LENGTH + aside.x, rider:getY() - rider:getForwardDirectionY() * ARMS_LENGTH + aside.y
        local from, to = friend:getCurrentSquare(), getCell():getGridSquare(x, y, friend:getZ())
        if not to or to:isSolid() or to:isSolidTrans() or wallBetween(from, to) then return end
        friend:setForceX(x); friend:setForceY(y)      -- setX alone is undone by the game's next update
    end)
end
local EXACT = { x = 0, y = 0 }

-- TrikePushed is a gait while the tricycle rolls, and then the place where it stopped: other games hear of the end before they have seen it get there.
local function isGait(pushed) return pushed == "walk" or pushed == "Run" end
local function placeIn(pushed)
    local x, y = pushed:match("^(%S+) (%S+)$")
    return x and { x = tonumber(x), y = tonumber(y) }
end

local function updatePushing(player, rider, isRiding)
    local now, moving, pushes = getTimestampMs(), player:isPlayerMoving(), rider.pushing
    local function canPush(other)
        if pushes and other ~= pushes then return false end
        if not other:getVariableBoolean("TrikeActive") or other:getZ() ~= player:getZ() then return false end
        if not moving then return true end
        local dx, dy, x, y = other:getForwardDirectionX(), other:getForwardDirectionY(), other:getX() - player:getX(), other:getY() - player:getY()
        return isBehind(x * dx + y * dy, math.abs(x * dy - y * dx), pushes and PUSH_LOST or PUSH_REACH)
            and dx * player:getForwardDirectionX() + dy * player:getForwardDirectionY() > (pushes and STILL_SAME_WAY or SAME_WAY)
            and (pushes or not wallBetween(player:getCurrentSquare(), other:getCurrentSquare()))
    end
    if pushes and not canPush(pushes) then
        local dx, dy, x, y = pushes:getForwardDirectionX(), pushes:getForwardDirectionY(), pushes:getX() - player:getX(), pushes:getY() - player:getY()
        log("push lost: %.2f ahead, %.2f aside, facing %.2f, rides=%s", x * dx + y * dy, math.abs(x * dy - y * dx), dx * player:getForwardDirectionX() + dy * player:getForwardDirectionY(), tostring(pushes:getVariableBoolean("TrikeActive")))
    end
    local pushed = (moving or pushes) and not isRiding and not isDown(player) and not onOtherRide(player) and not player:getVehicle() and findOther(player, canPush)
    local rolls = pushed and isGait(pushed:getVariableString("TrikePushed"))
    if pushed and not moving then      -- let go
        rider.pushUntil = rider.pushUntil or now + ROLL_OUT_LIMIT * 1000
        if not rolls and rider.rolled and not rider.rollTo then rider.rollTo = placeIn(pushed:getVariableString("TrikePushed")) end
        local to = rider.rollTo
        rolls = now < rider.pushUntil and (to == nil and rolls or to ~= nil and (to.x - pushed:getX()) * pushed:getForwardDirectionX() + (to.y - pushed:getY()) * pushed:getForwardDirectionY() > 0.1)
        if to and rolls then pushed:setVariable("TrikePushed", rider.sent.TrikePushing) end      -- only on this screen, where it is not there yet
        if not rolls then pushed = nil end
    end
    if rider.rollTo and not (pushed and not moving) then pushes:setVariable("TrikePushed", "") end      -- the roll-out is over
    if moving or not pushed then rider.pushUntil, rider.rollTo, rider.rolled = nil, nil, moving and rolls end
    set(player, "TrikePushes", pushed and moving and pushed:getUsername() or "")
    if not pushed then
        rider.pushing, rider.grab = nil, nil
        set(player, "TrikePushing", "")
        return
    end
    if moving then set(player, "TrikePushing", not rolls and "heave" or (player:isRunning() or player:isSprinting()) and "Run" or "walk") end
    if not pushes then
        rider.pushing = pushed
        rider.grab = { x = player:getX() - pushed:getX() + pushed:getForwardDirectionX() * ARMS_LENGTH, y = player:getY() - pushed:getY() + pushed:getForwardDirectionY() * ARMS_LENGTH }
    end
    local left = math.max(0, 1 - GRAB_SPEED * GameTime.getInstance():getTimeDelta())
    rider.grab.x, rider.grab.y = rider.grab.x * left, rider.grab.y * left
    placeBehind(player, pushed, rider.grab)
    guarded("face", function() player:setTargetAndCurrentDirection(pushed:getForwardDirectionX(), pushed:getForwardDirectionY()) end)      -- hands on the back, whatever the keys say: the game has faced them as the keys do again before canPush looks
end

local function updatePushed(player, rider, canBe)
    local friend = canBe and findOther(player, function(other) return other:getVariableString("TrikePushes") == player:getUsername() end)
    local pushing = friend and friend:getVariableString("TrikePushing")
    local gait = friend and (pushing == "heave" and rider.pushed or pushing == "Run" and "Run" or "walk") or nil
    if friend then
        if rider.helper and rider.helper ~= friend then rider.helper:setVariable("TrikeLetGo", false) end      -- another friend took over
        rider.helper, rider.helperUntil = friend, nil
    elseif rider.helper then
        rider.helperUntil = math.min(rider.helperUntil or getTimestampMs() + ROLL_OUT_LIMIT * 1000, getTimestampMs() + (rider.helper:getVariableString("TrikePushing") == "" and LET_GO_SECONDS or ROLL_OUT_LIMIT) * 1000)
    end
    local helper = rider.helper
    if helper and not helper:isLocalPlayer() then
        local letGo = rider.helperUntil ~= nil and getTimestampMs() < rider.helperUntil
        helper:setVariable("TrikeLetGo", letGo)      -- only on this screen: they stand, whatever the game makes of the way back to the place the network knows
        if letGo or friend and rider.pushed then
            placeBehind(helper, player, EXACT)
            guarded("face", function() helper:setTargetAndCurrentDirection(player:getForwardDirectionX(), player:getForwardDirectionY()) end)      -- or they turn round to that place
        end
    end
    if rider.helperUntil and getTimestampMs() >= rider.helperUntil then rider.helper, rider.helperUntil = nil, nil end
    if gait ~= rider.pushed then log("pushed %s", tostring(gait)) end
    rider.pushed = gait
    if gait then set(player, "TrikePushed", gait)
    elseif isGait(rider.sent.TrikePushed) then set(player, "TrikePushed", string.format("%.2f %.2f", player:getX(), player:getY())) end
end

-- Everything this tick's pace, drain and risks depend on.
local function readRide(player, rider, profile)
    local ride = { ground = groundUnder(player, profile), vanilla = vanillaSlowdown(player), endurance = player:getStats():get(CharacterStat.ENDURANCE),
        gait = player:isSprinting() and "Sprint" or player:isRunning() and "Run" or "", fitness = player:getPerkLevel(Perks.Fitness), seconds = GameTime.getInstance():getTimeDelta() }
    ride.tired = ride.endurance >= 0.5 and 1 or 0.5 + ride.endurance * 0.9      -- slower when winded
    ride.terrain = ride.vanilla * ride.ground.speed                             -- whatever slows walking slows the ride too
    ride.pace = ride.tired * ride.terrain * (ride.ground.paved and profile.paved or 1)
    ride.tier = tierFor(profile, ride.pace, ride.ground, rider.lost)
    ride.playback = playbackSpeed(player, profile, ride.tier)
    return ride
end

Events.OnPlayerUpdate.Add(function(player)
    if not player:isLocalPlayer() then return end
    if player:isPerformingStompAnimation() and player:getActionStateName():lower() ~= "stomp" then player:setPerformingStompAnimation(false) end      -- a bite in mid-stomp leaves it on, and our legs in the kick (the stomp_ nodes)
    local rider, profile = riderOf(player), ImpracticalTransport.getProfile(player)
    blockFighting(player, rider, profile ~= nil and not profile.worn)
    profile = ImpracticalTransport.getProfile(player)      -- they may just have let go
    payEndurance(player, rider)
    if profile then updateClimb(player, rider, profile) end
    local ridden = ImpracticalTransport.getRide(player)
    if not ridden then rider.streak = nil end      -- a fall on foot ends no ride
    updateStreak(player, rider)
    updateFall(player, rider, ridden)
    local isRiding = updateRiding(player, rider, profile)
    updateAim(player, rider, isRiding and profile.worn and not rider.climb and profile.name:lower())
    resend(player, rider)      -- after that: it must not send ours over what the engine has just set
    updatePushing(player, rider, isRiding)
    updatePushed(player, rider, isRiding and profile.name == "Trike" and not rider.mountUntil and not isSeated(player) and not isDown(player))      -- a resting rider stays put
    if not isRiding then rider.square = nil; return end
    if rider.slipUntil and (rider.pushed or getTimestampMs() > rider.slipUntil) then
        rider.slipUntil = nil
        set(player, profile.name .. "Stall", false)
    end
    updateStep(player, rider, profile)
    if profile.fightFall then updateFight(player, rider, profile) end
    updateLostClips(player, rider, profile.name, player:getVariableString(profile.name .. "Tier"))
    if rider.climb then return end
    if profile.coast then updateCoast(player, rider, profile) end

    local ride = readRide(player, rider, profile)
    -- a glide keeps the clip it began with, except where the ground stops it: another one would start over at its full speed
    set(player, "RideSpeed", string.format("%.2f", ride.playback))      -- before the tier: a node reads it only when it starts, on the other players' screens too
    if not rider.coastUntil or ride.tier == "4" then set(player, profile.name .. "Tier", ride.tier) end
    if not player:isPlayerMoving() and not rider.pushed then rider.noiseAt = nil; return end
    rider.streak = (rider.streak or 0) + ride.seconds
    if profile.strides and not rider.mountUntil then strideOver(player) end
    logPace(player, rider, profile, ride)
    if profile.noise then updateNoise(player, rider, profile.noise, ride.ground.paved, ride.playback) end
    if not rider.pushed then drainEndurance(player, profile, ride) end
    rollAccidents(player, rider, profile, ride)
end)
