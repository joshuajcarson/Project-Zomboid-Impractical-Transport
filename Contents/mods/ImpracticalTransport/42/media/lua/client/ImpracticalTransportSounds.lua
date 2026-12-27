-- What every ride sounds like, and the tricycle's horn. Each client plays the rides of all players it can see: their clips set RideStep on its copy of them
-- (tools/make_gait_nodes.py) and only the horn needs a message, the synced variable TrikeHorn.
require "ImpracticalTransport"

local STEP_SOUND = { Pogo = "PogoBounce", Trike = "TrikeSqueak", Uni = "UniCreak", Skates = "SkateRoll", Stilts = "StiltClonk" }
local HEARING = 60              -- tiles; farther riders are silent, except for the horn
local HORN_NOISE = 150          -- tiles in which zombies hear it, the same as a car's horn
local HORN_SECONDS = 0.7

-- ms; nearer steps are one clip fading into the next, when the pace changes with the ground or a skater begins to roll
local STEP_GAP, SHORT_GAP = 450, 200
local QUICK = { "Skates", "Uni" }      -- their own steps come nearer than STEP_GAP
local HEARD = 0.5                -- the share of the steps that sound, so that the joke lasts
local COAST_VOLUME = 0.6        -- the wheels of a gliding skater slow down

local heard = {}                -- per player: horn = the last TrikeHorn value, step = when the last step was, due = part of a step sound still owed (the frequency option)

-- The ending of a step sound's name on the floor under the player; the plain name is the street's.
function ImpracticalTransport.stepFloor(player)
    local square, kind = player:getCurrentSquare(), ImpracticalTransport.groundOf(player).sound or ""
    return kind == "Smooth" and square and square:isOutside() and "" or kind      -- a porch has no walls to echo
end

local function play(player, sound, share)
    local volume = share * ImpracticalTransport.option("volume") * getCore():getOptionSoundVolume() / 10      -- the game's own slider does not reach sounds that are files
    if volume <= 0 then return end
    local emitter = player:getEmitter()
    local handle = emitter:playSoundImpl("ImpracticalTransport" .. sound, nil)      -- only here; playSound is also for this client alone, but skips invisible players
    if volume < 1 then emitter:setVolume(handle, volume) end
end

local function gapOf(player)
    for _, name in ipairs(QUICK) do
        if player:getVariableBoolean(name .. "Active") then return SHORT_GAP end
    end
    return STEP_GAP
end

local function listenTo(player, me)
    local key = player:getUsername() .. player:getPlayerNum()
    local ears = heard[key]
    local horn = player:getVariableString("TrikeHorn")
    if not ears then ears = { horn = horn, step = 0, due = 0 }; heard[key] = ears end
    if horn ~= ears.horn then
        ears.horn = horn
        if horn ~= "" then play(player, "TrikeHorn", 1) end      -- a new character, or one who joined again, has not honked yet
    end
    if not player:getVariableBoolean("RideStep") then return end
    player:setVariable("RideStep", false)
    if getTimestampMs() - ears.step < gapOf(player) then return end
    ears.step = getTimestampMs()
    if math.abs(player:getX() - me:getX()) > HEARING or math.abs(player:getY() - me:getY()) > HEARING then return end
    for name, sound in pairs(STEP_SOUND) do
        if player:getVariableBoolean(name .. "Active") then
            ears.due = ears.due + HEARD * ImpracticalTransport.option("frequency") * ZombRandFloat(0.5, 1.5)      -- uneven, or it would always be the same foot
            if ears.due >= 1 then ears.due = ears.due - 1; play(player, sound .. ImpracticalTransport.stepFloor(player), (player:getVariableBoolean("SkatesCoast") and COAST_VOLUME or 1) * ZombRandFloat(0.7, 1)) end
        end
    end
end

Events.OnTick.Add(function()
    local me = getSpecificPlayer(0)
    if not me then return end
    local online = isClient() and getOnlinePlayers()
    if online then
        for i = 0, online:size() - 1 do listenTo(online:get(i), me) end
    else
        for i = 0, getNumActivePlayers() - 1 do
            local player = getSpecificPlayer(i)
            if player then listenTo(player, me) end
        end
    end
end)

local function canHonk(player)
    local profile = player and not player:isDead() and ImpracticalTransport.isRiding(player) and ImpracticalTransport.getProfile(player)
    return profile and profile.name == "Trike"
end

local nextHonk = 0
function ImpracticalTransport.honk(player)
    if not canHonk(player) or getTimestampMs() < nextHonk then return false end
    nextHonk = getTimestampMs() + HORN_SECONDS * 1000
    player:setVariable("TrikeHorn", tostring(getTimestampMs()))
    addSound(player, player:getX(), player:getY(), player:getZ(), HORN_NOISE, HORN_NOISE)      -- on a client the engine passes it on to the server's zombies
    return true
end
addVariableToSyncList("TrikeHorn")

-- The car horn's key. It is also the key for shouting unless the player changed one of them, so on a tricycle the horn replaces the shout.
Events.OnKeyStartPressed.Add(function(key)
    if getCore():isKey(KeybindId.VEHICLE_HORN, key) then ImpracticalTransport.honk(getSpecificPlayer(0)) end
end)
require "ISUI/ISEmoteRadialMenu"
local vanillaKeyReleased = ISEmoteRadialMenu.onKeyReleased
function ISEmoteRadialMenu.onKeyReleased(key)
    if getCore():isKey(KeybindId.VEHICLE_HORN, key) and canHonk(getSpecificPlayer(0)) and not getPlayerRadialMenu(0):isReallyVisible() then return end
    vanillaKeyReleased(key)
end
