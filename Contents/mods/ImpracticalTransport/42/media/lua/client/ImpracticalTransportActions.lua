-- Timed actions of the game that go differently for a rider: putting a transport away, taking something else in hand, putting clothes on, anything
-- that moves the arms, reading and eating on the move, getting into a car. On the way up on the stilts every action waits.
-- A replaced `new` must keep vanilla's parameter names: a client sends the server the fields of the action that are called like them.
require "ImpracticalTransport"
require "TimedActions/ISBaseTimedAction"
require "TimedActions/ISTimedActionQueue"
require "TimedActions/ISInventoryTransferAction"
require "TimedActions/ISUnequipAction"
require "TimedActions/ISWearClothing"
require "TimedActions/ISEquipWeaponAction"
require "TimedActions/ISReadABook"
require "TimedActions/ISEatFoodAction"
require "TimedActions/ISDrinkFluidAction"
require "Vehicles/TimedActions/ISEnterVehicle"
require "ISUI/ISFitnessUI"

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

-- Nor puts other shoes on, which takes the skates or stilts off.
local vanillaWearWait = ISWearClothing.waitToStart
function ISWearClothing:waitToStart()
    local profile = ImpracticalTransport.getRide(self.character)
    if profile and profile.worn and ImpracticalTransport.isDown(self.character) then return true end
    return vanillaWearWait(self)
end

local vanillaWearStart = ISWearClothing.start
function ISWearClothing:start()
    if ImpracticalTransport.refuseSecond(self.character, self) then return self:forceStop() end
    vanillaWearStart(self)
end

-- The game refuses here too, while a body is dragged.
local vanillaAdd = ISTimedActionQueue.add
ISTimedActionQueue.add = function(action)
    if ImpracticalTransport.refuseAction(action) then return end
    return vanillaAdd(action)
end
-- The exercise window takes the pack off and empties the hands before it orders the exercise: refused here, all of that stays.
local vanillaClick = ISFitnessUI.onClick
function ISFitnessUI:onClick(button)
    if button.internal == "OK" and ImpracticalTransport.refuseAction({ Type = "ISFitnessAction", character = self.player }) then return end
    vanillaClick(self, button)
end

-- Whatever is ordered on the way up on the stilts waits until the rider stands, and is no reason to step off before (ipWaits). Here, because nearly
-- every action has a waitToStart of its own. Walking waits too: another state of the engine would start the climb over. Only waiting to be up from a seat does not.
local vanillaBegin = ISBaseTimedAction.begin
function ISBaseTimedAction:begin()
    if ImpracticalTransport.isClimbingUp(self.character) and self.Type ~= "ISWaitWhileGettingUp" then
        self.ipWaits = true
        local vanillaWait = self.waitToStart
        self.waitToStart = function(action)
            action.ipWaits = action.ipWaits and ImpracticalTransport.isClimbingUp(action.character) or nil
            return action.ipWaits or vanillaWait(action)
        end
    end
    vanillaBegin(self)
end

-- The arms of any other action would swing a held transport round the rider, so it is out of sight meanwhile, like everything in the hands when looting
-- a container. Not if the action has already said what the hands show (pills, a magazine), and not in a fall: the transport lies beside the rider then.
-- Nor does a transport show in the hand that takes it: its place is under the rider, once the mount clip plays.
for _, setter in ipairs({ "setOverrideHandModels", "setOverrideHandModelsString" }) do
    local vanillaSetter = ISBaseTimedAction[setter]
    ISBaseTimedAction[setter] = function(self, first, second, reset)
        if (not first and not second or self.Type == "ISDetachItemHotbar") and not self.ipHandsSet and ImpracticalTransport.doesSeated(self.character, self) then return end      -- what the rider sits on stays
        self.ipHandsSet = true
        if self.Type == "ISEquipWeaponAction" and first and first == self.item and ImpracticalTransport.PROFILES[first:getFullType()] then first, second = nil, nil end
        if first or second then
            self.ipHidden, self.ipLies = nil, nil      -- the action's own, which stays in the hands in a fall too
        elseif self.ipLies and ImpracticalTransport.isDown(self.character) then
            return      -- looting goes on during the fall and would hide the transport that lies there
        end
        vanillaSetter(self, first, second, reset)
    end
end
local vanillaSetActionAnim = ISBaseTimedAction.setActionAnim
function ISBaseTimedAction:setActionAnim(action, displayItemModels)
    vanillaSetActionAnim(self, action, displayItemModels)
    local held = self.character and self.character:getPrimaryHandItem()
    if held and ImpracticalTransport.PROFILES[held:getFullType()] and not self.ipHandsSet
        and not ImpracticalTransport.isDown(self.character) and not ImpracticalTransport.doesSeated(self.character, self) then
        self:setOverrideHandModels(nil, nil)
        self.ipHidden = true
    end
end
-- Several things moved at once are one action: vanilla shows the hands again and starts the arms anew for each.
local vanillaTransferAnim = ISInventoryTransferAction.startActionAnim
function ISInventoryTransferAction:startActionAnim()
    self.ipHandsSet = nil
    vanillaTransferAnim(self)
    -- Dropping something takes a moment, too short to get down from the stilts: the rider lets it fall from up there. The ride itself still comes off for it.
    local profile = ImpracticalTransport.getProfile(self.character)
    if profile and profile.tall and not self.character:isSitOnGround() and not ImpracticalTransport.isOnSeat(self.character) and self.srcContainer == self.character:getInventory() and self.destContainer:getType() == "floor" and not ImpracticalTransport.PROFILES[self.item:getFullType()] then
        self:setAnimVariable("LootPosition", "")
    end
end

-- Taking something else in hand while on a held transport: the rider steps off it like when putting it away. From the belt it stays a quick draw, and
-- whoever just took the new item out of a bag has stepped off already.
local vanillaEquipNew = ISEquipWeaponAction.new
function ISEquipWeaponAction:new(character, item, maxTimeInit, primary, twoHands, alwaysTurnOn)
    local held = character:getPrimaryHandItem()
    local profile = held and held ~= item and ImpracticalTransport.PROFILES[held:getFullType()]
    local o = vanillaEquipNew(self, character, item, maxTimeInit, primary, twoHands, alwaysTurnOn)
    o.ipDismount = profile and not profile.worn and not o.fromHotbar
    if o.ipDismount and o.maxTime > 1 then
        o.maxTime = math.max(o.maxTime, profile.mountSeconds * TIME_PER_SECOND)
        o.maxTimeInit = o.maxTime      -- by this field the server times the action
    end
    return o
end
local vanillaEquipStart = ISEquipWeaponAction.start
function ISEquipWeaponAction:start()
    if ImpracticalTransport.refuseSecond(self.character, self) then return self:forceStop() end
    local onOrOff = ImpracticalTransport.isMounted(self.character) or ImpracticalTransport.isDown(self.character)
    if self.ipDismount and onOrOff and not self:isAlreadyEquipped(self.item) then
        self.item:setJobType(self.jobType)
        self.item:setJobDelta(0.0)
        return
    end
    vanillaEquipStart(self)
end

-- Reading, eating and drinking go on while riding (ImpracticalTransport.isDistracted raises the fall rate). On a held transport the right hand and the
-- transport stay where they are, so the book or the food is always drawn in the left hand, whichever hand vanilla chose. On a chair or a bed the transport is out of sight.
for _, action in ipairs({ ISReadABook, ISEatFoodAction, ISDrinkFluidAction }) do
    local vanillaCreate, vanillaStart = action.create, action.start
    action.create = function(self)
        if ImpracticalTransport.getRide(self.character) then self.stopOnWalk = false end
        vanillaCreate(self)
    end
    action.start = function(self)
        vanillaStart(self)
        local profile = ImpracticalTransport.getRide(self.character)
        if profile and not profile.worn and not ImpracticalTransport.isOnSeat(self.character) then self:setOverrideHandModels(self.character:getPrimaryHandItem(), self.item) end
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
