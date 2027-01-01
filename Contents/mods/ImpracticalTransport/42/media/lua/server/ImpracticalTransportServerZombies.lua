-- What the games of the players cannot tell each other about a risen player (client/ImpracticalTransportZombies.lua).
local function risen(id)
    local zombies = getCell():getZombieList()
    for i = 0, zombies:size() - 1 do
        local zombie = zombies:get(i)
        if zombie:getOnlineID() == id and zombie:isReanimatedPlayer() then return zombie end
    end
end

Events.OnClientCommand.Add(function(module, command, player, args)
    local id = module == "ImpracticalTransport" and tonumber(args and args.id)
    local zombie = id and risen(id)
    if not zombie then return end
    if command == "zombieFalls" then sendServerCommand("ImpracticalTransport", "zombieFalls", { id = id })
    elseif command == "zombieWears" then
        local worn = zombie:getWornItems()
        for i = 0, worn:size() - 1 do
            local item = worn:get(i):getItem()
            if item:getModule() == "ImpracticalTransport" then
                sendServerCommand(player, "ImpracticalTransport", "zombieWears", { id = id, type = item:getFullType(), look = item:getVisual():getTextureChoice() })
            end
        end
    end
end)
