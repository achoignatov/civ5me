-- MECFallHoldPopup (UI/InGame/PopupsGeneric/, included by GenericPopup.lua with every other *Popup.lua; 2026-11-30)
-- Denethor's fall: after this player's capture, the Annex / Puppet / Raze popup waits until the fall has played and
-- a held leader message (Aragorn's defeat) has been read (MEC_FallLeader.lua: LuaEvents.MEC_FallBusy).
-- GenericPopup.lua includes EVERY matching file (the base game's, Expansion2's and ours) in an order that changes from
-- session to session, and the last one to set PopupLayouts[BUTTONPOPUP_CITY_CAPTURED] wins (the in-game test of
-- 2026-11-30: our replacement loaded first and the stock popup showed at once). So this file replaces nothing: from
-- the first frame after loading (every file is included by then) it wraps whichever layout is there, and checks
-- again every frame. (No rawget / rawset / metatable: rawget does not exist in the game's UI Lua.)
-- Multiplayer: when the held popup shows, this client sells the ward (Network.SendSellBuilding, synchronised).
local MEC_BUSY_MAX = 60.0          -- never hold the popup longer than this (a safety net)
local MEC_WardID = -1
for row in GameInfo.Buildings() do
	if row.Type == "BUILDING_MEC_FALL_WARD" then MEC_WardID = row.ID end
end
local MEC_FallBusy = false
LuaEvents.MEC_FallBusy.Add(function(busy) MEC_FallBusy = busy end)

local CAPTURED = ButtonPopupTypes.BUTTONPOPUP_CITY_CAPTURED
local g_StockLayout = nil

local function DelayPopup(popupInfo)
	local saved = {}
	for _, k in ipairs({ "Type", "Data1", "Data2", "Data3", "Data4", "Data5", "Data6",
	                     "Option1", "Option2", "Option3", "Option4", "Text", "Priority" }) do saved[k] = popupInfo[k] end
	saved.MEC_FallShown = true
	local waited = 0.0
	local function OnUpdate(tickCount, timeIncrement)
		waited = waited + (timeIncrement or 0.033)
		if waited < 0.3 or not ContextPtr:IsHidden() then return end
		if MEC_FallBusy and waited < MEC_BUSY_MAX then return end
		Events.LocalMachineAppUpdate.Remove(OnUpdate)
		print("MECFallHoldPopup: the fall has played, showing the capture popup after " .. string.format("%.1f", waited) .. " s")
		-- multiplayer: lift the ward that kept the city from being taken again during the fall (a synchronised
		-- command; if the game refuses the sale, the capturer's next turn lifts it)
		local player = Players[Game.GetActivePlayer()]
		local city = player and player:GetCityByID(saved.Data1)
		if city and MEC_WardID >= 0 and city:IsHasBuilding(MEC_WardID) then
			if city:IsBuildingSellable(MEC_WardID) then
				Network.SendSellBuilding(city:GetID(), MEC_WardID)
				print("MECFallHoldPopup: ward sold")
			else
				print("MECFallHoldPopup: ward not sellable now; the next turn lifts it")
			end
		end
		OnDisplay(saved)
	end
	Events.LocalMachineAppUpdate.Add(OnUpdate)
	print("MECFallHoldPopup: capture popup held while the fall plays")
end

local function Wrapper(popupInfo)
	if g_StockLayout == nil then return false end
	if MEC_FallBusy and not popupInfo.MEC_FallShown then
		DelayPopup(popupInfo)
		return false
	end
	return g_StockLayout(popupInfo)
end

local function Install()
	local current = PopupLayouts[CAPTURED]
	if current ~= nil and current ~= Wrapper then
		g_StockLayout = current
		PopupLayouts[CAPTURED] = Wrapper
		print("MECFallHoldPopup: wrapping the capture popup")
	end
end
Events.LocalMachineAppUpdate.Add(function() Install() end)
