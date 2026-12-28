-- Off a held ride and down with it: the drop action of the game, but the ride stays in the hands until the rider's clips have laid it on the ground.
-- In shared/, because the server times and completes the action (from the arguments of `new`, by their names).
require "TimedActions/ISDropWorldItemAction"
ImpracticalTransportLayDownAction = ISDropWorldItemAction:derive("ImpracticalTransportLayDownAction")

local TIME_PER_SECOND = 50

function ImpracticalTransportLayDownAction:getDuration() return self.character:isTimedActionInstant() and 1 or self.seconds * TIME_PER_SECOND end

function ImpracticalTransportLayDownAction:isValid()
    return self.character:getPrimaryHandItem() ~= nil and self.character:getPrimaryHandItem():getID() == self.item:getID() and ISDropWorldItemAction.isValid(self)
end

function ImpracticalTransportLayDownAction:complete()
    self.character:removeFromHands(self.item)
    sendEquip(self.character)
    return ISDropWorldItemAction.complete(self)
end

function ImpracticalTransportLayDownAction:new(character, item, sq, xoffset, yoffset, zoffset, rotation, seconds)
    local o = ISBaseTimedAction.new(self, character)
    o.item, o.sq, o.xoffset, o.yoffset, o.zoffset, o.rotation, o.seconds = item, sq, xoffset, yoffset, zoffset, rotation, seconds
    o.stopOnWalk, o.stopOnRun, o.stopOnAim = false, false, false
    o.maxTime = o:getDuration()
    o.ipDismount = true
    return o
end
