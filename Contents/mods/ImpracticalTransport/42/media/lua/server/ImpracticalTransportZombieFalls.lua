-- A zombie on stilts fell at a doorway in the game of the player who runs it: passed on to everybody, who let their copy of it fall (ImpracticalTransportZombies.lua).
Events.OnClientCommand.Add(function(module, command, player, args)
    local id = module == "ImpracticalTransport" and command == "zombieFalls" and tonumber(args and args.id)
    if id then sendServerCommand("ImpracticalTransport", "zombieFalls", { id = id }) end
end)
