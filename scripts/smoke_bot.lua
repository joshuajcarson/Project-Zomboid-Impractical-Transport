-- smoke_bot.lua: commands of the test bot, appended to the RL harness's client-side rl_bot_dev.lua by scripts/game.py (the `commands` table and `log` come from there).
-- A command gets the player and its arguments (a.a, a.b, a.c) and returns ok, message. `python scripts/live.py bot <command> [args]` runs one; what it prints is in the client log.
ImpracticalTransport.debug = true      -- the mod prints what the rider does; the scripts read those lines

-- smokechat|/command ...: type an admin chat command (e.g. /startrain); needs the admin role (server `admin|user`).
-- shortcut: drives ISChat's own entry path; unverified in B42.21, logs the error if the UI shape changed.
commands.smokechat = function(p, a)
    local ok, err = pcall(function()
        ISChat.instance.textEntry:setText((a and a.a) or "")
        ISChat.onCommandEntered()
    end)
    if not ok then log("smokechat failed: " .. tostring(err)) end
    return ok, tostring(err or "sent")
end

-- the harness re-equips its weapon whenever the hands are empty; turn that off so items can be put away by hand
RL.autoRearm = false
-- smokeunequipaction: put the held item away the way a player does (a real timed action); smokehands then reports the result in the log
commands.smokeunequipaction = function(p, a)
    local item = p:getPrimaryHandItem() or p:getSecondaryHandItem()
    if not item then return true, "nothing held" end
    local action = ISUnequipAction:new(p, item, 50)
    print("UNEQUIP maxTime=" .. tostring(action.maxTime) .. " dismount=" .. tostring(action.ipDismount) .. " fromHotbar=" .. tostring(action.fromHotbar))
    ISTimedActionQueue.add(action)
    return true, "queued"
end
commands.smokehands = function(p, a)
    return p:getPrimaryHandItem() == nil, "hands " .. (p:getPrimaryHandItem() and "full" or "empty")
end

-- smokeequipaction|Type|left: equip like a player (a real timed action, which the server validates against ITS copy of the item)
commands.smokeequipaction = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse((a and a.a) or "PogoStick")
    if not item then return false, "not in inventory" end
    ISTimedActionQueue.add(ISEquipWeaponAction:new(p, item, 50, a == nil or a.b ~= "left", item:isTwoHandWeapon()))
    return true, "queued"
end

-- smokeclear|Type: drop every copy of an item from this client's inventory (hands are left to real actions) (earlier runs left client-only copies that the server rejects)
commands.smokeclear = function(p, a)
    p:getInventory():RemoveAll((a and a.a) or "PogoStick")
    return true, "cleared"
end

-- smokelooks|Type: the look of every such item in the pack: id=model or texture number/ground model/icon
commands.smokelooks = function(p, a)
    getPlayerInventory(0):refreshBackpacks()
    local out, items = {}, p:getInventory():getItemsFromType(a.a)
    for i = 0, items:size() - 1 do
        local item = items:get(i)
        local look = instanceof(item, "HandWeapon") and item:getWeaponSprite() or item:getVisual():getTextureChoice()
        table.insert(out, item:getID() .. "=" .. look .. "/" .. item:getWorldStaticItem():gsub("Base%.", "") .. "/" .. (item:getTex() and item:getTex():getName():match("Item_([%w_]+)") or "none"))
    end
    return true, table.concat(out, " ")
end

-- smokestumble: force the stumble the rider would otherwise get by chance (the mod's own function, so its variables are the ones tested)
commands.smokestumble = function(p, a)
    local profile = ImpracticalTransport.getProfile(p)
    if not profile then return false, "not riding" end
    ImpracticalTransport.stumble(p, profile)
    return true, "stumbled"
end

-- smokehit: for ten ticks the player's state reads as a zombie's bite. There are no zombies in the test world, and the engine clears a setHitReaction from Lua within a tick
commands.smokehit = function(p, a)
    local methods, ticks = getmetatable(p).__index, 10
    local real = methods.getActionStateName
    methods.getActionStateName = function() return "hitreaction-bite" end
    local function count()
        ticks = ticks - 1
        if ticks <= 0 then methods.getActionStateName = real; Events.OnTick.Remove(count) end
    end
    Events.OnTick.Add(count)
    return true, "bitten"
end

-- smokethreat|1 or 0: the client's list of zombies holds one, a tile away and part of a floor higher, as on stairs
commands.smokethreat = function(p, a)
    local methods = getmetatable(getCell()).__index
    ImpracticalTransport.smokeZombies = ImpracticalTransport.smokeZombies or methods.getZombieList
    local zombie = { getZ = function() return p:getZ() + 0.4 end, DistTo = function() return 1 end, isDead = function() return false end, isFakeDead = function() return false end }
    setmetatable(zombie, { __index = function() return function() return 0 end end })      -- the harness asks it for more
    methods.getZombieList = tonumber(a.a) == 1 and function() return { size = function() return 1 end, get = function() return zombie end } end or ImpracticalTransport.smokeZombies
    return true, "threat " .. tostring(a.a)
end

-- smokegrab: our items on the ground nearby go into the pack
commands.smokegrab = function(p, a)
    local found = 0
    for dx = -3, 3 do
        for dy = -3, 3 do
            local sq = getCell():getGridSquare(p:getX() + dx, p:getY() + dy, p:getZ())
            local objects = sq and sq:getWorldObjects()
            for i = 0, (objects and objects:size() or 0) - 1 do
                if objects:get(i):getItem():getFullType():find("ImpracticalTransport", 1, true) then found = found + 1; ISTimedActionQueue.add(ISGrabItemAction:new(p, objects:get(i), 1)) end
            end
        end
    end
    return true, "grabbed " .. found
end

-- smokemap|1 or 0: open or close the world map; no argument: is the player kept from moving?
commands.smokemap = function(p, a)
    if a and a.a == "1" then ISWorldMap.ShowWorldMap(p:getPlayerNum()) elseif a and a.a == "0" then ISWorldMap.HideWorldMap(p:getPlayerNum()) end
    return true, "held " .. tostring(p:isBlockMovement())
end

-- smokesit|1, 0 or then: sit down on the ground, as the player's menu does, get up again, or get up for an action as after a click on a door
commands.smokesit = function(p, a)
    if a and a.a == "then" then ISTimedActionQueue.add(ISWaitWhileGettingUp:new(p))
    elseif a and a.a == "0" then p:setVariable("forceGetUp", true) else p:reportEvent("EventSitOnGround") end
    return true, "sitting " .. tostring(a and a.a)
end

-- smokefall: the game's own stagger and fall, without a ride
commands.smokefall = function(p, a)
    p:setBumpType("stagger"); p:setVariable("BumpDone", false); p:setVariable("BumpFall", true); p:setVariable("BumpFallType", "pushedFront")
    return true, "falling"
end

-- smokebusy|seconds: a timed action that does nothing else, so any that the menus offer
commands.smokebusy = function(p, a)
    local Busy = ISBaseTimedAction:derive("SmokeBusy")
    function Busy:isValid() return true end
    function Busy:perform() print("SMOKEBUSY done"); ISBaseTimedAction.perform(self) end
    local action = ISBaseTimedAction.new(Busy, p)
    action.maxTime = tonumber(a.a) * 50
    ISTimedActionQueue.add(action)
    return true, "busy"
end

-- smoketrip: the next fence is one to fall over (the game leaves that to chance)
commands.smoketrip = function(p, a)
    local giveUp = getTimestampMs() + 10000
    local function trip(player)
        local climbing = p:getActionStateName() == "climbfence"
        if player ~= p or not climbing and getTimestampMs() < giveUp then return end
        if climbing then p:setVariable("ClimbFenceOutcome", "fall") end
        Events.OnPlayerUpdate.Remove(trip)
    end
    Events.OnPlayerUpdate.Add(trip)
    return true, "will trip"
end

-- smokeview|zoomsteps: hide every UI panel and zoom the camera in (negative steps zoom out), so a screen capture shows the rider and nothing else
commands.smokeview = function(p, a)
    local steps = tonumber(a and a.a) or 6
    local ok, err = pcall(function()
        ISUIHandler.setVisibleAllUI(true)      -- the handler skips a hide it believes is done: a chat message pops the chat back up behind its back
        ISUIHandler.setVisibleAllUI(false)
        if ISChat and ISChat.instance then ISChat.instance:setVisible(false) end
        local before = getCore():getZoom(0)
        for _ = 1, math.abs(steps) do getCore():doZoomScroll(0, steps > 0 and -1 or 1) end
        print("smokeview zoom " .. tostring(before) .. " -> " .. tostring(getCore():getZoom(0)))
    end)
    return ok, tostring(err or "view set")
end
-- smokeui: bring the UI back
commands.smokeui = function(p, a) ISUIHandler.setVisibleAllUI(true); return true, "ui on" end

-- smokegait|walk|run|sprint: hold that gait every update (stands in for the run/sprint keys, which the bot cannot press)
local gaitHandler
local sightLogged
commands.smokegait = function(p, a)
    local gait = (a and a.a) or "walk"
    if gaitHandler then Events.OnPlayerUpdate.Remove(gaitHandler); gaitHandler = nil end
    if gait ~= "walk" then
        gaitHandler = function(player)
            if player ~= p then return end
            player:setRunning(gait == "run"); player:setSprinting(gait == "sprint")
        end
        Events.OnPlayerUpdate.Add(gaitHandler)
    else
        p:setRunning(false); p:setSprinting(false)
    end
    return true, "gait " .. gait
end

-- smokestate: log the gait the engine is in and what it cancels a sprint for (IsoPlayer.updateInternal2: walk speed under 1/3, walk injury over 0.5, trees)
commands.smokestate = function(p, a)
    print(string.format("STATE running=%s sprinting=%s moving=%s canSprint=%s walkSpeed=%.2f walkInjury=%.2f inTrees=%s endurance=%.2f", tostring(p:isRunning()), tostring(p:isSprinting()),
        tostring(p:isPlayerMoving()), tostring(p:canSprint()), p:getVariableFloat("WalkSpeed", -1), p:getVariableFloat("WalkInjury", -1), tostring(p:isInTrees()), p:getStats():get(CharacterStat.ENDURANCE)))
    return true, "logged"
end

-- smokesneak|1/0: crouch, or stand up again
commands.smokesneak = function(p, a)
    p:setSneaking(tostring(a and a.a) == "1")
    return true, tostring(p:isSneaking())
end
-- smokeprofile|field|value: change a number in the profile of the transport in use (e.g. stumble|0.5); experiments only, a restart restores the file's values
commands.smokeprofile = function(p, a)
    local field, value = a and a.a, a and a.b
    local profile = ImpracticalTransport.getProfile(p)
    if not profile then return false, "not riding" end
    local group, inner = field:match("^(%w+)%.(%w+)$")      -- such as stopFall.walk
    if group then profile, field = profile[group], inner end
    if value then profile[field] = tonumber(value) end      -- without one: only tell
    return true, field .. "=" .. tostring(profile[field])
end

-- Repeatable test conditions: smokereset puts the character, weather, clock and surroundings into a fixed state (and keeps the clock there every update), smokecheck logs what it finds and fails if anything is off, so a measurement can be trusted.
local NEEDS = {"HUNGER", "THIRST", "FATIGUE", "STRESS", "BOREDOM", "UNHAPPINESS", "SICKNESS", "PAIN"}
local NOON, BODY_TEMP, CORPSE_RADIUS = 12, 37, 20
local resetHandler

local function corpsesNear(p, remove)
    local sq, count = p:getCurrentSquare(), 0
    if not sq then return 0 end
    local cell = getCell()
    for dx = -CORPSE_RADIUS, CORPSE_RADIUS do
        for dy = -CORPSE_RADIUS, CORPSE_RADIUS do
            local s = cell:getGridSquare(sq:getX() + dx, sq:getY() + dy, sq:getZ())
            local bodies = s and s:getDeadBodys()
            for i = (bodies and bodies:size() or 0) - 1, 0, -1 do
                count = count + 1
                if remove then s:removeCorpse(bodies:get(i), false) end
            end
        end
    end
    return count
end

commands.smokereset = function(p, a)
    local stats = p:getStats()
    for _, n in ipairs(NEEDS) do if CharacterStat[n] then stats:set(CharacterStat[n], 0) end end
    stats:set(CharacterStat.ENDURANCE, 1)
    if resetHandler then Events.OnPlayerUpdate.Remove(resetHandler) end
    resetHandler = function(player)
        if player ~= p then return end
        getGameTime():setTimeOfDay(NOON)
    end
    Events.OnPlayerUpdate.Add(resetHandler)
    return true, "reset, corpses removed " .. corpsesNear(p, true)
end

commands.smokecheck = function(p, a)
    local stats, inv, problems = p:getStats(), p:getInventory(), {}
    local function read(label, fn)      -- an API that does not exist is reported, not fatal
        local ok, v = pcall(fn)
        if ok and v ~= nil then return v end
        problems[#problems + 1] = "cannot read " .. label
        return 0
    end
    for _, n in ipairs(NEEDS) do
        local v = CharacterStat[n] and stats:get(CharacterStat[n]) or 0
        if v > 0.01 then problems[#problems + 1] = n:lower() .. "=" .. string.format("%.2f", v) end
    end
    local weight, cap = read("weight", function() return p:getInventoryWeight() end), read("capacity", function() return p:getMaxWeight() end)
    if weight > cap then problems[#problems + 1] = string.format("overweight %.1f/%.1f", weight, cap) end
    local temp, hour = read("temperature", function() return p:getBodyDamage():getThermoregulator():getCoreTemperature() end), read("hour", function() return getGameTime():getTimeOfDay() end)
    if math.abs(temp - BODY_TEMP) > 0.5 then problems[#problems + 1] = string.format("temperature=%.1f", temp) end
    if math.abs(hour - NOON) > 0.5 then problems[#problems + 1] = string.format("hour=%.1f", hour) end
    if read("rain", function() return getClimateManager():isRaining() end) == true then problems[#problems + 1] = "raining" end
    local corpses = read("corpses", function() return corpsesNear(p, false) end)
    if corpses > 0 then problems[#problems + 1] = "corpses=" .. corpses end
    local report = string.format("temp=%.1f hour=%.1f weight=%.1f/%.1f endurance=%.2f corpses=%d", temp, hour, weight, cap, stats:get(CharacterStat.ENDURANCE), corpses)
    if #problems > 0 then report = report .. " PROBLEMS " .. table.concat(problems, ", ") end
    print("SMOKECHECK " .. report)
    return #problems == 0, report
end

-- smokeweather|free: log whether it is raining (free = drop the client-side overrides first, so the server's weather shows)
commands.smokeweather = function(p, a)
    local clim = getClimateManager()
    if a and a.a == "free" then for _, f in ipairs({3, 5}) do clim:getClimateFloat(f):setEnableOverride(false) end end
    local function read(fn) local ok, v = pcall(fn); if not ok or v == nil then return "?" end return type(v) == "number" and string.format("%.2f", v) or tostring(v) end
    local msg = string.format("WEATHER raining=%s snowing=%s storm=%s precip=%s fog=%s wind=%s temp=%s running=%s",
        read(function() return clim:isRaining() end), read(function() return clim:isSnowing() end),
        read(function() return clim:getThunderStorm():isRunning() end), read(function() return clim:getClimateFloat(3):getInternalValue() end),
        read(function() return clim:getClimateFloat(5):getInternalValue() end), read(function() return clim:getClimateFloat(6):getInternalValue() end),
        read(function() return clim:getAirTemperatureForCharacter(p) end), read(function() return clim:getWeatherPeriod():isRunning() end))
    print(msg)
    return true, msg
end

-- smokesnow|on or off: draw snow on the ground although it is not winter; the server has to be told too, see snow() in game.py. Shows after the area is loaded again.
commands.smokesnow = function(p, a)
    getCore():setForceSnow(a ~= nil and a.a == "on")
    local square = p:getCurrentSquare()
    return true, "snow here: " .. tostring(getCell():gridSquareIsSnow(square:getX(), square:getY(), square:getZ()))
end

-- smokeslip: force a pedal slip on the held tricycle or unicycle (logs "ImpracticalTransport slip")
commands.smokeslip = function(p, a)
    local profile = ImpracticalTransport.getProfile(p)
    if not (profile and profile.slip) then return false, "no slipping transport in hand" end
    ImpracticalTransport.slip(p, profile)
    return true, "slip"
end

-- smokeset|variable|value: set an anim variable, to play what needs a second player (TrikePushed, TrikePushing); no value = ""
commands.smokeset = function(p, a)
    p:setVariable(a.a, a.b or "")
    return true, a.a .. "=" .. p:getVariableString(a.a)
end

-- smokespeed|1-4: the sandbox setting for the speed of the rides (default, slow, walking speed, fast), on this client only
commands.smokespeed = function(p, a) SandboxVars.ImpracticalTransport.Speed = tonumber(a.a); return true, "speed setting " .. a.a end

-- smokescan|radius: count the ground types (as the mod classifies them) and bushes or trees around the player and log the first square of each as "SCAN <type> n=<count> first=<x>,<y>"
commands.smokescan = function(p, a)
    local r = tonumber(a and a.a) or 40
    local cell, px, py = getCell(), math.floor(p:getX()), math.floor(p:getY())
    local seen, order = {}, {}
    for dx = -r, r do
        for dy = -r, r do
            local sq = cell:getGridSquare(px + dx, py + dy, 0)
            if sq then
                local g = ImpracticalTransport.groundAt(sq)
                local keys = { tostring(g[1] or "neutral") }
                if sq:HasTree() then keys[#keys + 1] = "TREE" end
                if sq:getBush() ~= nil then keys[#keys + 1] = "BUSH" end
                for _, key in ipairs(keys) do
                    if not seen[key] then seen[key] = { n = 0, x = px + dx, y = py + dy }; order[#order + 1] = key end
                    seen[key].n = seen[key].n + 1
                end
            end
        end
    end
    for _, key in ipairs(order) do print(string.format("SCAN %s n=%d first=%d,%d", key, seen[key].n, seen[key].x, seen[key].y)) end
    return true, "scanned " .. #order .. " kinds"
end

-- smokewear|Type: wear a clothing item from the inventory like a player (a real timed action)
commands.smokewear = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse((a and a.a) or "")
    if not item then return false, "not in inventory" end
    ISTimedActionQueue.add(ISWearClothing:new(p, item, 50))
    return true, "queued"
end

-- smokeworn: which of our rides is on the feet, or nothing
commands.smokeworn = function(p, a)
    for i = 0, p:getWornItems():size() - 1 do
        local item = p:getWornItems():get(i):getItem()
        if item:getFullType():find("ImpracticalTransport.", 1, true) then return true, item:getType() end
    end
    return true, ""
end

-- smokeunwear|Type: take a worn clothing item off like a player (a real unequip action)
commands.smokeunwear = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse((a and a.a) or "")
    if not item then return true, "not in inventory" end
    ISTimedActionQueue.add(ISUnequipAction:new(p, item, 50))
    return true, "queued"
end

-- smokeattach|ModelName|ox,oy,oz,rx,ry,rz: LIVE attachment tuner. Sets the offset and rotate of a model script's Bip01_Prop1 attachment in the running game, and of its looks B, C and D (the same
-- Vector3f objects the vanilla debug attachment editor edits); no value = just log the current ones. ModelName without the module is looked up in Base ("Unicycle_3d").
commands.smokeattach = function(p, a)
    local name = (a and a.a) or "Unicycle_3d"
    if not name:find(".", 1, true) then name = "Base." .. name end
    local script = getScriptManager():getModelScript(name)
    if not script then return false, "no model script " .. name end
    local attach = script:getAttachmentById("Bip01_Prop1")
    if not attach then return false, "no Bip01_Prop1 attachment on " .. name end
    local v = a and a.b
    if v and v ~= "" then
        local n = {}
        for x in tostring(v):gmatch("[^,]+") do n[#n + 1] = tonumber(x) end
        if #n ~= 6 then return false, "need ox,oy,oz,rx,ry,rz" end
        for _, look in ipairs({ "", "_B", "_C", "_D" }) do
            local model = getScriptManager():getModelScript(name .. look)
            local at = model and model:getAttachmentById("Bip01_Prop1")
            if at then at:getOffset():set(n[1], n[2], n[3]); at:getRotate():set(n[4], n[5], n[6]) end
        end
    end
    local o, r = attach:getOffset(), attach:getRotate()
    local msg = string.format("ATTACH %s offset %.4f %.4f %.4f rotate %.4f %.4f %.4f", name, o:x(), o:y(), o:z(), r:x(), r:y(), r:z())
    print(msg)
    return true, msg
end

-- smokecars|radius|remove: log the vehicles within `radius` tiles of the player ("CARS n=.. at x,y ..."); with a second argument `remove` also ask the server to remove them
-- (the vanilla vehicle command "remove", the one the debug menu uses), so a test walk is not blocked by parked cars.
commands.smokecars = function(p, a)
    local r = tonumber(a and a.a) or 30
    local found, removed = {}, 0
    local it = getCell():getVehicles():iterator()      -- not an ArrayList: no get(), iterate it
    while it:hasNext() do
        local v = it:next()
        local sq = v:getSquare() or v:getCurrentSquare()
        if sq and math.abs(sq:getX() - p:getX()) <= r and math.abs(sq:getY() - p:getY()) <= r then
            found[#found + 1] = string.format("%d@%d,%d", v:getId(), sq:getX(), sq:getY())
            if a and a.b == "remove" then
                sendClientCommand(p, "vehicle", "remove", { vehicle = v:getId() })
                removed = removed + 1
            end
        end
    end
    local msg = string.format("CARS n=%d removed=%d %s", #found, removed, table.concat(found, " "))
    print(msg)
    return true, msg
end

-- smokecalm|1/0: no random slips or stumbles (speed measurements); forced ones (smokeslip, smokestumble) still happen
commands.smokecalm = function(p, a)
    ImpracticalTransport.calm = (a and a.a) ~= "0"
    return true, "calm " .. tostring(ImpracticalTransport.calm)
end

-- smokeground|class|off: make the mod see that ground under the rider (a SURFACES pattern such as sand, road_, or neutral), whatever tile is really there; only works while
-- smokecalm is on, so normal play never sees it. "off" (or no argument) releases it.
commands.smokeground = function(p, a)
    local class = a and a.a
    if not class or class == "" or class == "off" then ImpracticalTransport.forceGround = nil; return true, "ground released" end
    if not ImpracticalTransport.calm then return false, "needs smokecalm 1 first" end
    ImpracticalTransport.forceGround = class
    return true, "ground forced to " .. class
end

-- smokehold|value: keep endurance at that level every update (god mode refills it), so the winded-rider tiers can be tested; no value = stop holding
local holdHandler
commands.smokehold = function(p, a)
    if holdHandler then Events.OnPlayerUpdate.Remove(holdHandler); holdHandler = nil end
    local v = tonumber(a and a.a)
    if not v then return true, "hold off" end
    holdHandler = function(player) if player == p then player:getStats():set(CharacterStat.ENDURANCE, v) end end
    Events.OnPlayerUpdate.Add(holdHandler)
    return true, "holding endurance at " .. v
end

-- smokenode|ticks: log which anim node plays, once per change, for `ticks` updates ("NODE <tick> t=<ms> <node>/<clip>")
commands.smokenode = function(p, a)
    local left, tick, last = tonumber(a and a.a) or 300, 0, nil
    local function sample(player)
        if player ~= p then return end
        tick = tick + 1
        local d = tostring(player:getAnimationDebug())
        local node, clip = d:match("Node: (%S+)"), d:match("Anim: (%S+)")
        local key = tostring(node) .. "/" .. tostring(clip) .. (d:find("EquipItem") and "+EquipItem" or "") .. (d:find("busy_") and "+Seated" or "") .. (d:find("LootLow") and d:find("aim_stilts") and "+LowHeldUp" or "")      -- the arms of an equip action play on top
        if key ~= last then last = key; print("NODE " .. tick .. " t=" .. getTimestampMs() .. " " .. key) end
        if tick >= left then Events.OnPlayerUpdate.Remove(sample) end
    end
    Events.OnPlayerUpdate.Add(sample)
    return true, "sampling " .. left
end

-- smokeloot|ListName|ref: the chance per container of each of our items and of a vanilla reference item in the merged procedural list, by the game's own formula
-- (the admin LootZed spawn-rate tool: per roll weight * ItemPickerJava.getLootModifier / 100, over the list's rolls). Logs "LOOT list rolls=.. Item=pct% ..".
commands.smokeloot = function(p, a)
    local list, ref = (a and a.a) or "CrateToys", (a and a.b) or "Base.Doll"
    local dist = ProceduralDistributions.list[list]
    if not dist then return false, "no list " .. list end
    local out, rolls = {}, dist.rolls
    for i = 1, #dist.items, 2 do
        local name, w = dist.items[i], dist.items[i + 1]
        if name:find("ImpracticalTransport", 1, true) or name == ref then
            local chance = w * ItemPickerJava.getLootModifier(name) / 100
            out[#out + 1] = string.format("%s=%.1f%%", name:gsub("^.-%.", ""), 100 * (1 - (1 - chance) ^ rolls))
        end
    end
    local msg = "LOOT " .. list .. " rolls=" .. rolls .. " " .. table.concat(out, " ")
    print(msg)
    return true, msg
end

-- smokecontainers|x|y|radius: count the containers in the loaded squares around x,y (all floors) by room, and list our items found inside them.
-- Logs one "CONTAINERS room containers=.. withOurs=.." line per room and a "CONTAINERHIT room container x,y,z Item" line per item. Use after smokechat /teleportto.
commands.smokecontainers = function(p, a)
    local cx, cy, r = tonumber(a and a.a) or p:getX(), tonumber(a and a.b) or p:getY(), tonumber(a and a.c) or 40
    local cell, rooms, total, squares = getCell(), {}, 0, 0
    local objs, inroom
    for z = 0, 3 do for x = cx - r, cx + r do for y = cy - r, cy + r do
        local sq = cell:getGridSquare(x, y, z)
        if sq then
            squares = squares + 1
            if z == 0 then objs = (objs or 0) + sq:getObjects():size(); if sq:getRoom() then inroom = (inroom or 0) + 1 end end
            local room = sq:getRoom() and sq:getRoom():getName() or "outside"
            for i = 0, sq:getObjects():size() - 1 do
                local c = sq:getObjects():get(i):getContainer()
                if c then
                    local rec = rooms[room] or {n = 0, ours = 0}; rooms[room] = rec
                    rec.n, total = rec.n + 1, total + 1
                    local hit = false
                    for k = 0, c:getItems():size() - 1 do
                        local t = c:getItems():get(k):getFullType()
                        if t:find("ImpracticalTransport", 1, true) then
                            hit = true; print(string.format("CONTAINERHIT %s %s %d,%d,%d %s", room, c:getType(), x, y, z, t))
                        end
                    end
                    if hit then rec.ours = rec.ours + 1 end
                end
            end
        end
    end end end
    for room, rec in pairs(rooms) do print(string.format("CONTAINERS %s containers=%d withOurs=%d", room, rec.n, rec.ours)) end
    local msg = "CONTAINERS total containers=" .. total .. " squares=" .. squares .. " z0objs=" .. tostring(objs) .. " inRoom=" .. tostring(inroom) .. " at=" .. cx .. "," .. cy .. " player=" .. math.floor(p:getX()) .. "," .. math.floor(p:getY()) .. "," .. p:getZ()
    print(msg); return true, msg
end

-- smokesound|Name: play a sound script on the player and log the emitter handle (0 or error = the sound is not registered / its clip is missing)
commands.smokesound = function(p, a)
    local name = (a and a.a) or "ImpracticalTransportPogoBounce"
    local ok, h = pcall(function() return p:getEmitter():playSound(name) end)
    local known = pcall(function() return GameSounds.isKnownSound(name) end) and tostring(GameSounds.isKnownSound(name)) or "n/a"
    local gs = pcall(function() return GameSounds.getSound(name) end) and GameSounds.getSound(name)
    local clips = gs and gs.clips and tostring(gs.clips:size()) or "n/a"
    local msg = "SOUND known=" .. known .. " clips=" .. clips .. " " .. name .. " handle=" .. tostring(h) .. " ok=" .. tostring(ok) .. " playing=" .. tostring(ok and p:getEmitter():isPlaying(name))
    print(msg); return true, msg
end

-- smokeoption|volume, frequency or fallRate|share: move a slider of the mod's options (1 = 100%)
commands.smokeoption = function(p, a)
    ImpracticalTransport.setOption(a.a, tonumber(a.b))
    return true, a.a .. "=" .. ImpracticalTransport.option(a.a)
end

-- smokehear: from now on logs every step sound of a ride when it is due, "HEAR <ms> coast=<is the skater gliding>", and "PLAYED <floor>" for each that sounds (the test client has no sound)
commands.smokehear = function(p, a)
    if not ImpracticalTransport.smokeHears then      -- once, also after a reload of the bot
        local option = ImpracticalTransport.option
        ImpracticalTransport.smokeHears = true
        ImpracticalTransport.option = function(id)
            if id == "frequency" then print(string.format("HEAR %d coast=%s", getTimestampMs(), tostring(p:getVariableBoolean("SkatesCoast")))) elseif id == "volume" then print("PLAYED " .. ImpracticalTransport.stepFloor(p)) end
            return option(id)
        end
    end
    return true, "listening"
end

-- smokeface|dx|dy: turn on the spot towards that direction, as a click does
commands.smokeface = function(p, a)
    p:faceLocation(p:getX() + tonumber(a.a), p:getY() + tonumber(a.b))
    return true, "facing"
end

-- smokestow|Type|Type|Type: from the pack into the bag on the back, up to three in one go; what is in that bag comes out
commands.smokestow = function(p, a)
    local bag = p:getClothingItem_Back()
    for _, type in ipairs({ a.a, a.b, a.c }) do
        local item = p:getInventory():getFirstTypeRecurse(type)
        if not item or not bag then return false, "no item or no bag" end
        local from, inside = item:getContainer(), bag:getInventory()
        ISTimedActionQueue.add(ISInventoryTransferAction:new(p, item, from, from == inside and p:getInventory() or inside))
    end
    return true, "stowing"
end

-- smokemenu|Type: "Equip Two Hands" of the item's menu, which takes it out of a bag first
commands.smokemenu = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse(a.a)
    if not item then return false, "not in inventory" end
    local from = tostring(item:getContainer():getType())
    ISInventoryPaneContextMenu.OnTwoHandsEquip({ item }, p:getPlayerNum())      -- it says primary = false
    return true, "from " .. from
end

-- smokepill|Type: take one
commands.smokepill = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse(a.a)
    if not item then return false, "not in inventory" end
    ISTimedActionQueue.add(ISTakePillAction:new(p, item))
    return true, "queued"
end

-- smokesight: from now on log when what is in the hands goes out of sight and comes back, outside of the arms' own say: "SIGHT <ms> true <state of the player>" is hidden
commands.smokesight = function(p, a)
    if sightLogged ~= nil then return true, "on" end
    sightLogged = false
    Events.OnTick.Add(function()      -- not OnPlayerUpdate: what the end of an action changes comes after that, and is what the picture shows
        local player = getSpecificPlayer(0)
        local hidden = player ~= nil and player:isHideWeaponModel()
        if hidden == sightLogged then return end
        sightLogged = hidden
        print("SIGHT " .. getTimestampMs() .. " " .. tostring(hidden) .. " " .. tostring(player:getActionStateName()))
    end)
    return true, "on"
end

-- smokedetach|Type: the action that takes it off the belt (it need not be there); "DETACHED" when it is over
commands.smokedetach = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse(a.a)
    if not item then return false, "not in inventory" end
    local action = ISDetachItemHotbar:new(p, item)
    action.perform = function(self) print("DETACHED"); ISDetachItemHotbar.perform(self) end
    p:setVariable("AttachAnim", "belt left")
    ISTimedActionQueue.add(action)
    return true, "detaching"
end

-- smokecancel: stop whatever the rider is doing, as Esc or a step does
commands.smokecancel = function(p, a) ISTimedActionQueue.clear(p); return true, "cancelled" end

-- smokefiddle|seconds|Type|action: an action that moves the arms for so long, whatever happens, and then shows that item in the left hand (none: nothing); it passes for that action of the game
commands.smokefiddle = function(p, a)
    SmokeFiddle = SmokeFiddle or ISBaseTimedAction:derive("SmokeFiddle")
    function SmokeFiddle:isValid() return true end
    function SmokeFiddle:start()
        self.till = getTimestampMs() + tonumber(a.a) * 1000
        self:setActionAnim("Loot")
        if self.prop then self:setOverrideHandModels(nil, self.prop) end
    end
    function SmokeFiddle:update() if getTimestampMs() > self.till then self:forceComplete() end end
    function SmokeFiddle:perform()      -- "OVER true": what is in the hands is out of sight in the first picture after it
        ISBaseTimedAction.perform(self)
        local function over()
            Events.OnTick.Remove(over)
            print("OVER " .. tostring(p:isHideWeaponModel()))
        end
        Events.OnTick.Add(over)
    end
    local action = ISBaseTimedAction.new(SmokeFiddle, p)
    action.Type = a.c or action.Type
    action.prop, action.maxTime, action.stopOnWalk, action.stopOnRun, action.stopOnAim = a.b and p:getInventory():getFirstTypeRecurse(a.b), 100000, false, false, false
    ISTimedActionQueue.add(action)
    return true, "hands busy"
end

-- smokewindow|where: the square of the nearest window within 30 squares, and whether it is on its north side; without "where" open or close it as its menu does
commands.smokewindow = function(p, a)
    local best, near
    for dx = -30, 30 do
        for dy = -30, 30 do
            local sq = getCell():getGridSquare(p:getX() + dx, p:getY() + dy, 0)
            for i = 0, (sq and sq:getObjects():size() or 0) - 1 do
                local object = sq:getObjects():get(i)
                if instanceof(object, "IsoWindow") and not object:isSmashed() and not object:isPermaLocked() and (not near or dx * dx + dy * dy < near) then best, near = object, dx * dx + dy * dy end
            end
        end
    end
    if not best then return false, "no window" end
    local sq = best:getSquare()
    if a.a == "where" then return true, sq:getX() .. " " .. sq:getY() .. " " .. tostring(best:getNorth()) end
    best:setIsLocked(false)
    ISTimedActionQueue.add(ISOpenCloseWindow:new(p, best))
    return true, best:IsOpen() and "closing" or "opening"
end

-- smokearms: from now on log whose arms hide what is in the hands: "ARMS <action> hidden", or what they show
commands.smokearms = function(p, a)
    if armsLogged then return true, "on" end
    armsLogged = ISBaseTimedAction.setOverrideHandModels
    function ISBaseTimedAction:setOverrideHandModels(first, second, reset)
        armsLogged(self, first, second, reset)
        print("ARMS " .. tostring(self.Type) .. (first == nil and second == nil and " hidden" or " show " .. tostring(first) .. " " .. tostring(second)))
    end
    return true, "on"
end

-- smokefloor|Type|Type|Type: lay these on the ground; without a type pick up everything within a square, as the menus do
commands.smokefloor = function(p, a)
    p:setTimedActionInstantCheat(false)
    if a.a then
        for _, kind in ipairs({ a.a, a.b, a.c }) do ISInventoryPaneContextMenu.dropItem(p:getInventory():getFirstTypeRecurse(kind), p:getPlayerNum()) end
        return true, "laying down"
    end
    local lying = {}
    for dx = -1, 1 do
        for dy = -1, 1 do
            local sq = getCell():getGridSquare(p:getX() + dx, p:getY() + dy, p:getZ())
            for i = 0, (sq and sq:getWorldObjects():size() or 0) - 1 do lying[#lying + 1] = sq:getWorldObjects():get(i) end
        end
    end
    if #lying == 0 then return false, "nothing on the ground" end
    for _, object in ipairs(lying) do      -- not onGrabAllWItems: what was laid down a moment ago has no container yet
        local item = object:getItem()
        ISTimedActionQueue.add(ISInventoryTransferAction:new(p, item, item:getContainer() or ISInventoryPage.floorContainer[1], p:getInventory()))
    end
    return true, "picking up " .. #lying
end

-- smokemove|window, tallfence, ladder or seat: go to the nearest one within 15 squares and climb it or sit down, as its menu does
commands.smokemove = function(p, a)
    p:setTimedActionInstantCheat(false)
    local best, near, act
    for dx = -15, 15 do
        for dy = -15, 15 do
            local sq = getCell():getGridSquare(p:getX() + dx, p:getY() + dy, 0)
            for i = 0, (sq and sq:getObjects():size() or 0) - 1 do
                local object, does = sq:getObjects():get(i), nil
                if a.a == "window" and instanceof(object, "IsoWindow") and object:canClimbThrough(p) then
                    does = function() ISWorldObjectContextMenu.onClimbThroughWindow(nil, object, p:getPlayerNum()) end
                elseif a.a == "tallfence" and object:isTallHoppable() then
                    does = function() ISWorldObjectContextMenu.onClimbOverFence(nil, object, nil, p:getPlayerNum()) end
                elseif a.a == "ladder" and p:getClimbLadder(sq) then
                    does = function() ISWorldObjectContextMenu.onClimbLadder(sq, false, p, p:getClimbLadder(sq)) end
                elseif a.a == "seat" and object:getSprite() and tostring(object:getSprite():getName()):find("furniture_seating_indoor", 1, true) then
                    does = function() ISWorldObjectContextMenu.onRest(object, p:getPlayerNum()) end
                end
                if does and (not near or dx * dx + dy * dy < near) then near, act, best = dx * dx + dy * dy, does, sq:getX() .. "," .. sq:getY() end
            end
        end
    end
    if not act then return false, "no " .. a.a end
    act()
    return true, a.a .. " at " .. best
end

-- smokeuse|read or eat|Type: what the item's menu does, taking it out of a bag first
commands.smokeuse = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse(a.b)
    if not item then return false, "no item " .. a.b end
    p:setTimedActionInstantCheat(false)      -- an admin's actions are over at once
    if a.a == "read" then ISInventoryPaneContextMenu.readItem(item, p:getPlayerNum()) else ISInventoryPaneContextMenu.eatItem(item, 1, p:getPlayerNum()) end
    return true, a.a
end

-- smokesquats: a minute of them, as from the fitness window; answers how many actions are queued
commands.smokesquats = function(p, a)
    ISTimedActionQueue.add(ISFitnessAction:new(p, "squats", 1, FitnessExercises.exercisesType.squats, "squats"))
    return true, "queued " .. #ISTimedActionQueue.getTimedActionQueue(p).queue
end

-- smokedrag: orders to put away what is in the hands and take hold of a body, as the game queues them (there is no body: the order must be refused)
commands.smokedrag = function(p, a)
    ISTimedActionQueue.add(ISUnequipAction:new(p, p:getPrimaryHandItem(), 50))
    ISTimedActionQueue.add({ Type = "ISGrabCorpseAction", character = p })
    return true, "queued " .. #ISTimedActionQueue.getTimedActionQueue(p).queue
end

-- smokebreak|item: wear out that item in the pack and try to put it on; answers how many actions are queued
commands.smokebreak = function(p, a)
    local item = p:getInventory():getFirstTypeRecurse(a.a)
    if not item then return false, "no " .. a.a end
    item:setCondition(0); ISTimedActionQueue.add(ISWearClothing:new(p, item))
    return true, "queued " .. #ISTimedActionQueue.getTimedActionQueue(p).queue
end

-- smokehonk: the tricycle's horn
commands.smokehonk = function(p, a) return ImpracticalTransport.honk(p), "honk" end

-- smokecar|1: get into the nearest car (1: out of it again)
commands.smokecar = function(p, a)
    if a and a.a == "1" then ISTimedActionQueue.add(ISExitVehicle:new(p)); return true, "getting out" end
    local vehicle, all = p:getNearVehicle(), getCell():getVehicles():iterator()      -- the game's own answer wants them at a door
    while not vehicle and all:hasNext() do
        local other = all:next()
        if other:DistTo(p) < 5 then vehicle = other end
    end
    if not vehicle then return false, "no car near" end
    ISTimedActionQueue.add(ISEnterVehicle:new(p, vehicle, 0))
    return true, "getting in"
end

-- smokerack: rack the gun in hand, as the game does after every shot of a shotgun
commands.smokerack = function(p, a)
    local gun = p:getPrimaryHandItem()
    gun:setCurrentAmmoCount(2)
    ISTimedActionQueue.add(ISRackFirearm:new(p, gun))
    return true, gun:getType()
end

-- smokemask: what the engine plays on the left hand's layer (LeftHandMask)
commands.smokemask = function(p, a)
    return true, p:getVariableString("LeftHandMask")
end

-- smokewhere: what the engine is doing with the character
commands.smokewhere = function(p, a)
    local msg = string.format("WHERE %.2f,%.2f,%d state=%s car=%s name=%s anim=%s", p:getX(), p:getY(), p:getZ(), tostring(p:getActionStateName()), tostring(p:getVehicle() ~= nil),
        p:getPrimaryHandItem() and p:getPrimaryHandItem():getName() or "-", (tostring(p:getAnimationDebug()):gsub("Variables:.*", ""):gsub("%s+", " ")))
    print(msg); return true, msg
end

-- smokefind|fence (low ones), door or stairs|radius: the squares nearest to the player that have one on their north or west edge, or stairs that go up that way ("FIND fence 10,20,N 11,20,N ...")
commands.smokefind = function(p, a)
    local r, found = tonumber(a.b) or 30, {}
    for dx = -r, r do
        for dy = -r, r do
            local sq = getCell():getGridSquare(p:getX() + dx, p:getY() + dy, 0)
            for _, side in ipairs(sq and { "N", "W" } or {}) do
                local other = sq:getAdjacentSquare(IsoDirections[side])
                local hit = a.a == "stairs" and (side == "N" and sq:HasStairsNorth() or side == "W" and sq:HasStairsWest()) or other and (a.a == "door" and other:getDoorTo(sq) or a.a == "fence" and sq:has(IsoFlagType["Hoppable" .. side]))
                if hit then found[#found + 1] = { dx * dx + dy * dy, string.format("%d,%d,%s", sq:getX(), sq:getY(), side) } end
            end
        end
    end
    table.sort(found, function(x, y) return x[1] < y[1] end)
    local names = {}
    for i = 1, math.min(10, #found) do names[i] = found[i][2] end
    local msg = "FIND " .. a.a .. " " .. table.concat(names, " ")
    print(msg); return #found > 0, msg
end

-- smokefacing: where the player looks, in degrees, and whether they sit on the ground
commands.smokefacing = function(p, a)
    return true, string.format("%.0f sitting=%s", math.deg(math.atan2(p:getForwardDirectionY(), p:getForwardDirectionX())), tostring(p:isSitOnGround()))
end

-- smokelying: every ride of ours on the ground within two tiles: "Type x,y,z turn" for each
commands.smokelying = function(p, a)
    local found = {}
    for dx = -2, 2 do
        for dy = -2, 2 do
            local square = getCell():getGridSquare(p:getX() + dx, p:getY() + dy, p:getZ())
            local objects = square and square:getWorldObjects()
            for i = 0, objects and objects:size() - 1 or -1 do
                local object = objects:get(i)
                if object:getItem():getFullType():find("ImpracticalTransport", 1, true) then
                    found[#found + 1] = string.format("%s %.2f,%.2f,%.2f turn %.0f", object:getItem():getType(), object:getWorldPosX(), object:getWorldPosY(), object:getWorldPosZ(), object:getItem():getWorldZRotation())
                end
            end
        end
    end
    return true, #found == 0 and "nothing" or table.concat(found, "; ")
end

-- smokeleft: every item of the mod still on or near the player: worn, in hand, in the pack or its bags, on the ground. Fails if there is one.
commands.smokeleft = function(p, a)
    local found = {}
    local function check(item, where)
        if item and item:getFullType():find("ImpracticalTransport", 1, true) then found[#found + 1] = item:getType() .. " " .. where end
    end
    for type in pairs(ImpracticalTransport.PROFILES) do
        if p:getInventory():getFirstTypeRecurse(type) then found[#found + 1] = type .. " in the pack" end
    end
    check(p:getPrimaryHandItem(), "in hand"); check(p:getSecondaryHandItem(), "in hand")
    for i = 0, p:getWornItems():size() - 1 do check(p:getWornItems():get(i):getItem(), "worn") end
    for i = 0, p:getAttachedItems():size() - 1 do check(p:getAttachedItems():get(i):getItem(), "attached") end
    for dx = -15, 15 do
        for dy = -15, 15 do
            local sq = getCell():getGridSquare(p:getX() + dx, p:getY() + dy, p:getZ())
            local objects = sq and sq:getWorldObjects()
            for i = 0, (objects and objects:size() or 0) - 1 do check(objects:get(i):getItem(), "on the ground") end
        end
    end
    return #found == 0, #found == 0 and "nothing left" or "left: " .. table.concat(found, ", ")
end

-- smokeclock: the exact position on this client and its clock in ms; the server's copy lags up to a second.
commands.smokeclock = function(p, a) return true, string.format("%.3f %.3f %d", p:getX(), p:getY(), getTimestampMs()) end

-- the nearest zombie that was a player
local function risen(p)
    local best, near = nil, 100
    local all = getCell():getZombieList()
    for i = 0, all:size() - 1 do
        local z = all:get(i)
        if z:isReanimatedPlayer() and z:DistTo(p) < near then best, near = z, z:DistTo(p) end
    end
    return best
end
-- smokezombie: what it wears of ours, its state and the clips it plays; smokezombie|x|y: it walks there; smokezombie|shove: it is pushed over backwards
commands.smokezombie = function(p, a)
    local z = risen(p)
    if not z then return true, "none" end
    if a.a == "shove" then z:setHitFromBehind(false); z:knockDown(false) elseif a.a then z:pathToLocation(tonumber(a.a), tonumber(a.b), 0) end
    local ours, nodes, worn = 0, {}, z:getWornItems()
    for i = 0, worn:size() - 1 do if worn:get(i):getItem():getFullType():find("^ImpracticalTransport") then ours = ours + 1 end end
    for node in tostring(z:getAnimationDebug()):gmatch("Node: (%S+)") do nodes[#nodes + 1] = node end
    return true, string.format("ours=%d state=%s nodes=%s at %.2f %.2f", ours, tostring(z:getActionStateName()), table.concat(nodes, "+"), z:getX(), z:getY())
end
-- smokedoor|x|y: opens the door of that square
commands.smokedoor = function(p, a)
    local objects = getSquare(tonumber(a.a), tonumber(a.b), 0):getObjects()
    for i = 0, objects:size() - 1 do
        local door = objects:get(i)
        if instanceof(door, "IsoDoor") then if not door:IsOpen() then door:ToggleDoor(p) end; return true, tostring(door:IsOpen()) end
    end
    return false, "no door"
end
-- smokelife|1 to 4: from the death screen to a new character, a page at a time
commands.smokelife = function(p, a)
    local page = tonumber(a.a)
    if page == 1 then ISPostDeathUI.instance[0]:onRespawn() elseif page == 2 then CoopMapSpawnSelect.instance:clickNext()
    elseif page == 3 then CoopCharacterCreation.instance.charCreationProfession.playButton:forceClick() else CoopCharacterCreation.instance.charCreationMain.playButton:forceClick() end
    return true, "page " .. page
end
