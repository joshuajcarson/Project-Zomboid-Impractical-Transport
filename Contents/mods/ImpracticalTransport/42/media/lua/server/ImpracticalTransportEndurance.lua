-- Takes the endurance a ride costs from the player who sent it; the engine then syncs the new value back to them.
Events.OnClientCommand.Add(function(module, command, player, args)
    if module ~= "ImpracticalTransport" or command ~= "tire" then return end
    local cost = tonumber(args and args.cost)
    if not cost or not (cost > 0) then return end      -- never a gain, whatever a client sends (nor NaN)
    local stats = player:getStats()
    local endurance = stats:get(CharacterStat.ENDURANCE) - cost
    stats:set(CharacterStat.ENDURANCE, math.max(0, endurance))
end)
