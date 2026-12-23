-- Timed actions of the game that go differently for a rider: putting a transport away, reading and eating on the move, getting into a car.
-- A replaced `new` must keep vanilla's parameter names: a client sends the server the fields of the action that are called like them.
require "ImpracticalTransport"
require "TimedActions/ISUnequipAction"
require "TimedActions/ISReadABook"
require "TimedActions/ISEatFoodAction"
require "TimedActions/ISDrinkFluidAction"
require "Vehicles/TimedActions/ISEnterVehicle"

-- Putting a transport away: vanilla plays its pick-up-and-toss animation with the whole item in hand. For profiles with mount clips the unequip action
-- sets no action animation at all (an unknown action node falls back to the engine's surrender emote); the transport's own dismount node plays instead:
-- the rider steps off and the item stays where it was until the action ends.
local TIME_PER_SECOND = 50      -- the unit of maxTime
local vanillaUnequipNew = ISUnequipAction.new
function ISUnequipAction:new(character, item, maxTimeInit, reason)
    local profile = item and ImpracticalTransport.PROFILES[item:getFullType()]
    local stepsOff = profile ~= nil and profile.mountSeconds ~= nil and reason ~= "drop" and reason ~= "place"
    if stepsOff then maxTimeInit = (profile.dismountSeconds or profile.mountSeconds) * TIME_PER_SECOND end      -- not o.maxTime: the server times the action, by this argument
    local o = vanillaUnequipNew(self, character, item, maxTimeInit, reason)
    o.ipDismount = stepsOff and not o.fromHotbar
    return o
end
-- Nobody takes a transport off while falling or getting up: without it their get-up would begin again on the ground.
local vanillaUnequipWait = ISUnequipAction.waitToStart
function ISUnequipAction:waitToStart()
    if self.item and ImpracticalTransport.PROFILES[self.item:getFullType()] and ImpracticalTransport.isDown(self.character) then return true end
    return vanillaUnequipWait(self)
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

-- Reading, eating and drinking go on while riding (ImpracticalTransport.isDistracted raises the fall rate). On a held transport the right hand and the
-- transport stay where they are, so the book or the food is always drawn in the left hand, whichever hand vanilla chose.
for _, action in ipairs({ ISReadABook, ISEatFoodAction, ISDrinkFluidAction }) do
    local vanillaCreate, vanillaStart = action.create, action.start
    action.create = function(self)
        if ImpracticalTransport.getRide(self.character) then self.stopOnWalk = false end
        vanillaCreate(self)
    end
    action.start = function(self)
        vanillaStart(self)
        local profile = ImpracticalTransport.getRide(self.character)
        if profile and not profile.worn then self:setOverrideHandModels(self.character:getPrimaryHandItem(), self.item) end
    end
end

-- Getting into a car: a held transport is simply carried along, skates can slip off the door sill, stilts never fit.
local vanillaEnterStart, vanillaEnterStop = ISEnterVehicle.start, ISEnterVehicle.stop
function ISEnterVehicle:start()
    if ImpracticalTransport.failToEnterCar(self.character) then
        self.ipRefused = true
        self:forceStop()
        return
    end
    vanillaEnterStart(self)
end
function ISEnterVehicle:stop()
    if self.ipRefused then return ISBaseTimedAction.stop(self) end      -- the vanilla stop would make a character leave the car it never entered
    vanillaEnterStop(self)
end
