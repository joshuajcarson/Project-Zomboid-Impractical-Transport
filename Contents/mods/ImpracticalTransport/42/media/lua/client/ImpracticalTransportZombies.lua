-- A player who dies infected in the skates or on the stilts rises in them: the game itself moves the worn items over. On skates a zombie walks as ever. On stilts it stands and walks
-- on the poles (the nodes in AnimSets/zombie ask for StiltsZombie) and every doorway is a head too low, as for a player. Nothing else makes them fall.
require "ImpracticalTransport"

local STILTS = "ImpracticalTransport.Stilts"
local squares = {}      -- zombie on stilts -> the square it was on

local function wearsStilts(zombie)
    local worn = zombie:getWornItems()
    for i = 0, worn:size() - 1 do
        if worn:get(i):getItem():getFullType() == STILTS then return true end
    end
    return false
end

local function fall(zombie)
    zombie:knockDown(true)
    zombie:setHitFromBehind(true)      -- on its face, like a player
end

local function updateZombie(zombie)
    if not zombie:isReanimatedPlayer() then return end      -- only they wear anything of ours
    local tall = wearsStilts(zombie) and not zombie:getEatBodyTarget()      -- a meal is on the ground
    if zombie:getVariableBoolean("StiltsZombie") ~= tall then zombie:setVariable("StiltsZombie", tall) end
    local square, last = zombie:getCurrentSquare(), squares[zombie]
    squares[zombie] = tall and square or nil
    if not tall or not last or square == last or zombie:isRemoteZombie() or zombie:isOnFloor() or zombie:isDead() then return end
    local state = zombie:getActionStateName():lower()
    if state:find("falldown", 1, true) or state:find("knockeddown", 1, true) then return end      -- toppling through the door already: isOnFloor() only comes when it lies
    if ImpracticalTransport.throughDoor(last, square) then
        fall(zombie)
        -- the game sends how a zombie walks, not a fall from Lua: the other players would see it stand there
        if isClient() then sendClientCommand("ImpracticalTransport", "zombieFalls", { id = zombie:getOnlineID() }) end
    end
end
Events.OnZombieUpdate.Add(updateZombie)
Events.OnServerCommand.Add(function(module, command, args)
    if module ~= "ImpracticalTransport" or command ~= "zombieFalls" then return end
    local zombies = getCell() and getCell():getZombieList()
    for i = 0, zombies and zombies:size() - 1 or -1 do
        local zombie = zombies:get(i)
        if zombie:getOnlineID() == args.id and zombie:isRemoteZombie() and wearsStilts(zombie) then fall(zombie); return end
    end
end)
Events.OnZombieDead.Add(function(zombie) squares[zombie] = nil end)
