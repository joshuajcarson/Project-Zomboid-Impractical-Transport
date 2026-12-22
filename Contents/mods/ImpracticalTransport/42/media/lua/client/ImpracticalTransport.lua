-- Makes a held or worn transport ride. Everything follows from the item in hand (or on the feet) each tick, so nothing is saved and nothing has to be migrated.
-- The anim nodes (AnimSets/player, written by tools/make_gait_nodes.py) do the moving: they play while <Name>Active is true and pick their clip by <Name>Tier.
-- How fast a clip carries the rider is baked into it (tools/blender/pogo_hop.py and the other clip scripts); playback speed does nothing (docs/research/engine-notes.md).
ImpracticalTransport = ImpracticalTransport or {}
-- Switches for the test bot (scripts/smoke_bot.lua), all off in normal play:
--   debug: print what the rider does; calm: no random slips and falls, so speeds can be measured; forceGround: ride as if on this ground (needs calm)

-- One profile per item. Keys ending in Run or Sprint multiply the plain rate at that gait.
-- speed: tiles per second at full pace, measured; only for the expectation in the debug log
-- tier1, tier2: pace (tiredness x ground x engine slowdown) under which the slower clips play; dirt and grass stay at full pace
-- drain: endurance lost per second of moving
-- stumble: chance per second of falling while fresh; up to 5x as likely when winded
-- slip: chance per second of losing the pedals for slipSeconds; slipFall: share of slips that end in a fall
-- mountSeconds: length of the mount and dismount clips; dismountTime: maxTime of the unequip action that shows the dismount clip (40 is about 0.5 s)
-- worn: on the feet, not in the hands: aiming stays possible and there are no mount clips
local PROFILES = {
    ["ImpracticalTransport.PogoStick"] = {
        name = "Pogo", mountSeconds = 0.8, dismountTime = 75,
        speed = { [""] = 0.86, Run = 1.6, Sprint = 2.0 },
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.0035, drainRun = 1.6, drainSprint = 2.5,
        stumble = 0.0125, stumbleRun = 3.0, stumbleSprint = 6.0,
        -- one landing per hop clip (`period` seconds, touching down at `landing` of it), which zombies hear noiseRadius tiles away; the sound we hear is an event on the nodes
        bounce = { period = 0.8, landing = 0.83, noiseRadius = 30 },
    },
    -- a child's tricycle under a grown rider: slow and tiring, but it rarely throws the rider
    ["ImpracticalTransport.Tricycle"] = {
        name = "Trike", mountSeconds = 1.1, dismountTime = 105,
        speed = { [""] = 0.58, Run = 0.78 },
        slip = 0.03, slipRun = 2.0, slipSeconds = { 1.0, 2.0 }, slipFall = 0.25,
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.003, drainRun = 1.5, drainSprint = 1.5,
        stumble = 0.0015, stumbleRun = 3.0, stumbleSprint = 3.0,      -- falling back off the seat is rare; slipping is the common failure
    },
    ["ImpracticalTransport.RollerSkates"] = {
        name = "Skates", worn = true,
        paved = 2.6, tierFast = 1.4,      -- pavement multiplies the pace, and above tierFast the fast clips play: a little faster than walking
        speed = { [""] = 0.7, Run = 1.0 },
        stopFall = { walk = 0.05, run = 0.25 },      -- chance that stopping ends in a fall (winded riders and bad ground make it likelier)
        coast = { walk = 0.6, run = 1.2 },      -- seconds of gliding on after the keys are released: the length of the Bob_SkateCoast clips
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.003, drainRun = 1.5, drainSprint = 1.5,
        stumble = 0.01, stumbleRun = 4.0, stumbleSprint = 4.0,
    },
    -- much slower than walking, falls often, and soft ground counts double (groundPow squares the SURFACES numbers)
    ["ImpracticalTransport.Stilts"] = {
        name = "Stilts", worn = true,
        groundPow = 2,
        speed = { [""] = 0.55, Run = 0.8 },
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.005, drainRun = 1.6, drainSprint = 1.6,
        stumble = 0.025, stumbleRun = 3.0, stumbleSprint = 4.0,
        fallEndurance = 0.4,      -- a fall is a drop from a second-storey floor (the clip and sound are in AnimSets bumped/fall_stilts.xml)
    },
    -- a unicycle: balance is the whole job, so it wobbles often and falls more than the tricycle
    ["ImpracticalTransport.Unicycle"] = {
        name = "Uni", mountSeconds = 1.1, dismountTime = 105,
        speed = { [""] = 0.46, Run = 0.62 },
        slip = 0.10, slipRun = 2.5, slipSeconds = { 0.8, 1.4 },      -- a wobble that usually recovers
        tier1 = 0.8, tier2 = 0.5,
        drain = 0.004, drainRun = 1.6, drainSprint = 1.6,
        stumble = 0.02, stumbleRun = 4.0, stumbleSprint = 4.0,      -- and a real fall about every 50 s
    },
}

-- Ground under the rider, first match wins (lower-cased FloorMaterial property plus floor sprite name). Every number is a multiplier on top
-- of the profile and of whatever vanilla already slows walking by: speed scales the hop, stumble scales the trip chance (endurance drain
-- rises as speed falls). Unmatched ground counts as 1. Unknown ground is printed once so this list can be extended. scripts/find_ground.py finds each class on the map.
local SURFACES = {
    { "water",  speed = 0.30, stumble = 3.0 },
    { "sand",   speed = 0.50, stumble = 2.5 },
    { "snow",   speed = 0.55, stumble = 2.5 },
    { "dirt",   speed = 0.85, stumble = 1.5 },
    { "clay",   speed = 0.85, stumble = 1.5 },      -- blends_natural_01 Clay: the same as bare dirt
    { "grass",  speed = 0.90, stumble = 1.3 },
    { "floors_exterior_natural", speed = 0.90, stumble = 1.3 },      -- the old grass floor set (no FloorMaterial)
    -- neutral, except for a profile with `paved` (skates)
    { "road_",  speed = 1.0, stumble = 1.0, paved = true },
    { "floors_exterior_street", speed = 1.0, stumble = 1.0, paved = true },      -- sidewalks and pavers (no FloorMaterial)
    { "tilesandstone", speed = 1.0, stumble = 1.0, paved = true },
}
local BUSH_STUMBLE = 4.0        -- tripping multiplier in or right before a bush or tree
local NEUTRAL = { speed = 1, stumble = 1 }
local TIER_SPEED = { ["0"] = 1.0, ["1"] = 0.6, ["2"] = 0.3, ["3"] = 2.6 }      -- how far the clips of each tier travel, against tier 0
local STUMBLE_COOLDOWN_SECONDS = 20
local WINDED_RISK = 4           -- an exhausted rider slips and falls this many times more often on top of the plain chance

local function log(format, ...)
    if ImpracticalTransport.debug then print("ImpracticalTransport " .. string.format(format, ...)) end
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
        return (water .. tostring(material) .. " " .. sprite):lower()
    end, "")
    for _, surface in ipairs(SURFACES) do
        if label:find("%f[%a]" .. surface[1]) then return surface end      -- at a word start, so "tilesandstone" is not sand
    end
    if not seenGround[label] then seenGround[label] = true; print("ImpracticalTransport unclassified ground: " .. label) end
    return NEUTRAL
end

local function groundUnder(player, profile)
    local ground = ImpracticalTransport.groundAt(player:getCurrentSquare(), ImpracticalTransport.calm and ImpracticalTransport.forceGround or nil)
    local power = profile.groundPow
    return power and { speed = ground.speed ^ power, stumble = ground.stumble ^ power, paved = ground.paved } or ground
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

-- While a timed action such as unequip, drop or place runs, step off the transport's nodes so the action's own animation can finish.
-- Walking actions (click-to-move) don't count: they are plain movement.
local WALKING = { ISWalkToTimedAction = true, ISPathFindAction = true }
local function isBusy(player)
    local ok, queue = pcall(function() return ISTimedActionQueue.getTimedActionQueue(player).queue end)
    local current = ok and queue[1]
    return current ~= nil and not WALKING[current.Type]
end

-- Putting a transport away: vanilla plays its pick-up-and-toss animation with the whole item in hand. For profiles with a `dismountTime` the unequip action
-- sets no action animation at all (an unknown action node falls back to the engine's surrender emote); the transport's own dismount node plays instead:
-- the rider steps off and the item stays where it was until the action ends.
require "TimedActions/ISUnequipAction"
local vanillaUnequipNew = ISUnequipAction.new
function ISUnequipAction:new(character, item, maxTimeInit, reason)
    local o = vanillaUnequipNew(self, character, item, maxTimeInit, reason)
    local profile = item and PROFILES[item:getFullType()]
    if profile and profile.dismountTime and reason ~= "drop" and reason ~= "place" and not o.fromHotbar then
        o.maxTime = profile.dismountTime
        o.ipDismount = true
    end
    return o
end
local vanillaUnequipStart = ISUnequipAction.start
function ISUnequipAction:start()
    if self.ipDismount then
        self.item:setJobType(getText("ContextMenu_Unequip") .. " " .. self.item:getName())
        self.item:setJobDelta(0.0)
        return
    end
    vanillaUnequipStart(self)
end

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
local riders = {}
local function riderOf(player)
    local num = player:getPlayerNum()
    riders[num] = riders[num] or { riding = false, aimBlocked = false, stumbleAfter = 0, nextPaceLog = 0 }
    return riders[num]
end

-- Ends whatever is timed: a mount, a slip, a glide.
local function clearTimed(player, rider)
    if rider.mountUntil then rider.mountUntil = nil; player:setVariable(rider.kind .. "Transition", "") end
    if rider.slipUntil then rider.slipUntil = nil; player:setVariable(rider.kind .. "Stall", false) end
    if rider.coastUntil then rider.coastUntil = nil; player:setVariable(rider.kind .. "Coast", false) end
    rider.wasMoving, rider.landAt = false, nil
end

local function setRiding(player, rider, riding)
    rider.riding = riding
    player:setVariable(rider.kind .. "Active", riding)
    log("riding=%s", tostring(riding))
end

-- Trips the rider the way vanilla's debug "stagger and fall" does (the same bump variables).
function ImpracticalTransport.stumble(player, profile)
    riderOf(player).stumbleAfter = getTimestampMs() + STUMBLE_COOLDOWN_SECONDS * 1000
    player:setBumpType("stagger")
    player:setVariable("BumpDone", false)
    player:setVariable("BumpFall", true)
    player:setVariable("BumpFallType", "pushedFront")
    local stats = player:getStats()
    stats:set(CharacterStat.ENDURANCE, math.max(0, stats:get(CharacterStat.ENDURANCE) - (profile.fallEndurance or 0.1)))
    log("stumble")
end

-- The feet lose the pedals for a moment (the slip nodes); sometimes that ends in a fall, likelier when running or winded.
function ImpracticalTransport.slip(player, profile)
    local seconds = ZombRandFloat(profile.slipSeconds[1], profile.slipSeconds[2])
    riderOf(player).slipUntil = getTimestampMs() + seconds * 1000
    player:setVariable(profile.name .. "Stall", true)
    log("slip %.1fs", seconds)
    if profile.slipFall and not ImpracticalTransport.calm then
        local endurance = player:getStats():get(CharacterStat.ENDURANCE)
        if ZombRandFloat(0, 1) < profile.slipFall * (player:isRunning() and 1.5 or 1) * (2 - endurance) then ImpracticalTransport.stumble(player, profile) end
    end
end

-- None of these is a weapon: no aiming, no swinging while one is in hand (the weapon poses would hold it at odd angles).
local function blockAiming(player, rider, isHeld)
    if isHeld == rider.aimBlocked then return end
    rider.aimBlocked = isHeld
    player:setIgnoreAimingInput(isHeld)
    player:setAuthorizeMeleeAction(not isHeld)
end

-- Gets the rider on or off, playing the mount or dismount clip of a held transport; true while riding.
local function updateRiding(player, rider, profile)
    if profile and profile.name ~= rider.kind then      -- another item took the last one's place: nothing of the old ride may keep playing
        if rider.kind then clearTimed(player, rider); setRiding(player, rider, false) end
        rider.kind = profile.name
    end
    local isHeld = profile ~= nil and not profile.worn
    local thrown = isHeld and isDown(player)            -- once up again the rider mounts anew
    local riding = profile ~= nil and not thrown and not isBusy(player)
    if riding ~= rider.riding then
        clearTimed(player, rider)
        setRiding(player, rider, riding)
        if isHeld and not thrown then
            rider.mountUntil = getTimestampMs() + profile.mountSeconds * 1000
            player:setVariable(rider.kind .. "Transition", riding and "mount" or "dismount")
        end
    end
    if rider.mountUntil and getTimestampMs() > rider.mountUntil then
        rider.mountUntil = nil
        player:setVariable(rider.kind .. "Transition", "")
    end
    return riding
end

-- Skates do not stop at once: when the rider stops moving the coast clip carries them on for a moment, or the stop ends in a fall.
local function updateCoast(player, rider, profile)
    local now, moving = getTimestampMs(), player:isPlayerMoving()
    if rider.coastUntil and (moving or now > rider.coastUntil) then
        local from = rider.coastFrom
        log("coast distance %.2f tiles", math.sqrt((player:getX() - from.x) ^ 2 + (player:getY() - from.y) ^ 2))
        rider.coastUntil = nil
        player:setVariable(profile.name .. "Coast", false)
    elseif rider.wasMoving and not moving and not isDown(player) then
        local gait = player:isRunning() and "run" or "walk"
        local fallChance = profile.stopFall[gait] * (2 - player:getStats():get(CharacterStat.ENDURANCE)) * groundUnder(player, profile).stumble
        if not ImpracticalTransport.calm and ZombRandFloat(0, 1) < fallChance then
            ImpracticalTransport.stumble(player, profile)
        else
            rider.coastUntil, rider.coastFrom = now + profile.coast[gait] * 1000, { x = player:getX(), y = player:getY() }
            player:setVariable(profile.name .. "CoastGait", gait == "run" and "Run" or "walk")
            player:setVariable(profile.name .. "Coast", true)
            log("coast %s", gait)
        end
    end
    rider.wasMoving = moving
end

local function tierFor(profile, pace)
    if profile.tierFast and pace >= profile.tierFast then return "3" end
    if pace >= profile.tier1 then return "0" end
    return pace >= profile.tier2 and "1" or "2"
end

-- Once a second while moving: every input to the pace and the speed it should give, so a test can compare it with the measured one.
local function logPace(player, rider, profile, ride)
    if not ImpracticalTransport.debug or getTimestampMs() < rider.nextPaceLog then return end
    rider.nextPaceLog = getTimestampMs() + 1000
    -- the clip that plays decides the speed, and it can differ from the engine's gait flag (a bot's walk order sets isRunning but plays the walk clip)
    local clip = tostring(player:getAnimationDebug()):match("Anim: (%S+)") or ""
    local speed = profile.speed[clip:find("Sprint", 1, true) and "Sprint" or clip:find("Run", 1, true) and "Run" or ""]
    log("pace clip=%s gait=%s tired=%.2f vanilla=%.2f ground=%.2f pace=%.2f tier=%s expected=%.2f",
        clip, ride.gait == "" and "walk" or ride.gait, ride.tired, ride.vanilla, ride.ground.speed, ride.pace, ride.tier, speed and speed * TIER_SPEED[ride.tier] or -1)
end

-- Zombies hear every landing: a timer as long as the hop clip, which is the same at every gait and tier.
local function updateBounce(player, rider, bounce)
    local now, period = getTimestampMs(), bounce.period * 1000
    if not rider.landAt then
        rider.landAt = now + bounce.landing * period
    elseif now >= rider.landAt then
        rider.landAt = now - rider.landAt > period and now + period or rider.landAt + period      -- after a long stall start over, no burst of landings
        log("bounce")
        guarded("noise", function() addSound(player, player:getX(), player:getY(), player:getZ(), bounce.noiseRadius, bounce.noiseRadius) end)
    end
end

-- Moving tires the rider: fitter ones slower, slow ground more.
local function drainEndurance(player, profile, ride)
    local perSecond = rate(profile, "drain", ride.gait) * (1.5 - ride.fitness * 0.05) / math.max(0.2, ride.terrain)
    player:getStats():set(CharacterStat.ENDURANCE, math.max(0, ride.endurance - perSecond * ride.seconds))
end

-- Random slips and falls: rarer for fit riders, much likelier once winded; never while mounting, and no second fall within the cooldown.
local function rollAccidents(player, rider, profile, ride)
    if ImpracticalTransport.calm or rider.mountUntil then return end
    local risk = (1 + (1 - ride.endurance) * WINDED_RISK) * ride.ground.stumble * ride.seconds
    if profile.slip and not rider.slipUntil and ZombRandFloat(0, 1) < rate(profile, "slip", ride.gait) * risk then
        ImpracticalTransport.slip(player, profile)
    end
    if getTimestampMs() < rider.stumbleAfter then return end
    local chance = rate(profile, "stumble", ride.gait) * risk * (1.5 - ride.fitness * 0.1) * (bushNear(player) and BUSH_STUMBLE or 1)
    if ZombRandFloat(0, 1) < chance then ImpracticalTransport.stumble(player, profile) end
end

-- Everything this tick's pace, drain and risks depend on.
local function readRide(player, profile)
    local ride = { ground = groundUnder(player, profile), vanilla = vanillaSlowdown(player), endurance = player:getStats():get(CharacterStat.ENDURANCE),
        gait = player:isSprinting() and "Sprint" or player:isRunning() and "Run" or "", fitness = player:getPerkLevel(Perks.Fitness), seconds = GameTime.getInstance():getTimeDelta() }
    ride.tired = ride.endurance >= 0.5 and 1 or 0.5 + ride.endurance * 0.9      -- slower when winded
    ride.terrain = ride.vanilla * ride.ground.speed                             -- whatever slows walking slows the ride too
    ride.pace = ride.tired * ride.terrain * (ride.ground.paved and profile.paved or 1)
    ride.tier = tierFor(profile, ride.pace)
    return ride
end

Events.OnPlayerUpdate.Add(function(player)
    local rider, profile = riderOf(player), ImpracticalTransport.getProfile(player)
    blockAiming(player, rider, profile ~= nil and not profile.worn)
    if not updateRiding(player, rider, profile) then return end
    if rider.slipUntil and getTimestampMs() > rider.slipUntil then
        rider.slipUntil = nil
        player:setVariable(profile.name .. "Stall", false)
    end
    if profile.coast then updateCoast(player, rider, profile) end

    local ride = readRide(player, profile)
    player:setVariable(profile.name .. "Tier", ride.tier)
    if not player:isPlayerMoving() then rider.landAt = nil; return end
    logPace(player, rider, profile, ride)
    if profile.bounce then updateBounce(player, rider, profile.bounce) end
    drainEndurance(player, profile, ride)
    rollAccidents(player, rider, profile, ride)
end)
