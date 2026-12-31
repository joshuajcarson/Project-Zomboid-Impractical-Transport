-- Takes what a ride costs from the player who sent it, endurance and sore muscles; the engine then syncs the new values back to them.

-- Stiffness per second at a walking pace, before the sandbox's Muscle Strain Factor. It fades by about 0.1 a second, so a fit rider barely feels it.
-- For comparison, at a factor of 0.7: a ladder costs the arms about 0.4 a second and each stomp the leg 0.5; this is about 0.16.
local STRAIN = 0.23
local MOST_SECONDS = 10      -- of strain in one message; they come once a second
local LEGS = { "UpperLeg_L", "UpperLeg_R", "LowerLeg_L", "LowerLeg_R" }
local BACK, ARMS = { "Torso_Lower" }, { "UpperArm_L", "UpperArm_R" }
-- What each ride works, by its profile's name, and how hard
local WORKS = {
    Pogo = { { LEGS, 1 }, { BACK, 0.8 } },
    Trike = { { LEGS, 1 }, { BACK, 1 } },      -- folded over a toy
    Uni = { { LEGS, 1 } },
    Skates = { { LEGS, 0.9 } },
    Stilts = { { LEGS, 0.8 }, { ARMS, 0.8 } },      -- out for balance all the time
}

local function strain(player, ride, seconds)
    local works, factor = WORKS[ride], SandboxVars.MuscleStrainFactor or 1
    if not works or not seconds or not (seconds > 0) or factor <= 0 then return end
    local amount = STRAIN * factor * math.min(seconds, MOST_SECONDS) * (15 - player:getPerkLevel(Perks.Fitness)) / 10      -- the engine's own rule, with strength, for blows
    for _, work in ipairs(works) do
        for _, part in ipairs(work[1]) do player:addStiffness(BodyPartType[part], amount * work[2]) end
    end
end

Events.OnClientCommand.Add(function(module, command, player, args)
    if module ~= "ImpracticalTransport" or command ~= "tire" then return end
    local cost = tonumber(args and args.cost)
    if not cost or not (cost > 0) then return end      -- never a gain, whatever a client sends (nor NaN)
    local stats = player:getStats()
    local endurance = stats:get(CharacterStat.ENDURANCE) - cost
    stats:set(CharacterStat.ENDURANCE, math.max(0, endurance))
    strain(player, args.ride, tonumber(args.strain))
end)
