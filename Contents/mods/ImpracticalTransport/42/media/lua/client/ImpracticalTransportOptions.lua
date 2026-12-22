-- The player's own settings (Options > Mods). In multiplayer everyone keeps their own: the volume is what you hear, the fall rate is how often you fall.
require "PZAPI/ModOptions"
ImpracticalTransport = ImpracticalTransport or {}

local options = PZAPI.ModOptions:create("ImpracticalTransport", getText("UI_ImpracticalTransport_Options"))
local sliders = {}
local function slider(id, max, step)
    local text = "UI_ImpracticalTransport_" .. id
    sliders[id] = options:addSlider(id, getText(text), 0, max, step, 100, getText(text .. "_tooltip"))
end
slider("volume", 100, 5)
slider("frequency", 100, 5)
slider("fallRate", 300, 10)

-- A setting as a share of its default: 1 = 100%.
function ImpracticalTransport.option(id) return sliders[id]:getValue() / 100 end
-- For the test bot, which has no mouse.
function ImpracticalTransport.setOption(id, share) sliders[id]:setValue(share * 100) end
