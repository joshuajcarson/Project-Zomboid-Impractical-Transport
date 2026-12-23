-- A few transports lie in fixed places of the Kentucky map, in toy stores and daycares, so that a player who explores finds one sooner or later. Each is placed
-- once per save, the first time its square loads (the server's work in multiplayer). The rooms come from scripts/find_rooms.py.
if isClient() then return end

local PLACED = {
    { 6478, 5309, "PogoStick" },          -- toy store, Riverside
    { 8002, 11518, "Tricycle" },          -- daycare, Rosewood
    { 11731, 6917, "Tricycle" },          -- daycare, West Point
    { 10006, 12735, "RollerSkates" },     -- daycare, March Ridge
    { 2012, 6370, "PogoStick" },          -- toy store, west of Irvington
    { 12576, 1306, "Unicycle" },          -- toy stores, Louisville
    { 13414, 1467, "Stilts" },
    { 13589, 5667, "Stilts" },            -- toy stores, the malls south of Louisville
    { 13928, 5792, "Unicycle" },
}
local bySquare = {}
for _, place in ipairs(PLACED) do bySquare[place[1] * 100000 + place[2]] = place[3] end

Events.LoadGridsquare.Add(function(square)
    if square:getZ() ~= 0 then return end
    local key = square:getX() * 100000 + square:getY()
    local item = bySquare[key]
    if not item then return end
    local mark = square:getModData()      -- saved in the same chunk file as the item, so a crash keeps or loses both
    if mark.ImpracticalTransportPlaced then return end
    local old = ModData.get("ImpracticalTransportPlaced")      -- the marks of saves from before 2026-12-23: only read, never written
    if old and old[tostring(key)] then return end
    square:AddWorldInventoryItem("ImpracticalTransport." .. item, 0.5, 0.5, 0)
    mark.ImpracticalTransportPlaced = true
end)
