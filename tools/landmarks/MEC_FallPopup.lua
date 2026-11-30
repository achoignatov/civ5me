-- MEC_FallPopup: spliced into the stock BNW PuppetCityPopup.lua by tools/build_dlc.py (build_capture_popup).
-- 2026-11-30, Denethor's fall: when the captured city's tile shows a landmark's FALL variant
-- (IMPROVEMENT_MEC_LM_*_FALL, set by MEC_LandmarkImprovements.lua at the capture), the Annex / Puppet / Raze popup
-- waits until the fall has played: the camera goes to the city, MEC_FALL_DELAY seconds pass, then the stock popup is
-- shown as it would have been (the same popupInfo, the stock layout below). Only this client's UI waits: the game
-- itself goes on (nothing here touches game state).
MEC_FALL_DELAY = 8.0
local MEC_FallIDs = nil

function MEC_IsFallPlot(plot)
	if MEC_FallIDs == nil then
		MEC_FallIDs = {}
		for row in GameInfo.Improvements() do
			if string.find(row.Type, "^IMPROVEMENT_MEC_LM_.+_FALL$") then MEC_FallIDs[row.ID] = true end
		end
	end
	return plot ~= nil and MEC_FallIDs[plot:GetImprovementType()] == true
end

-- Show the saved popup once the delay is over and no other generic popup is open (else keep waiting).
function MEC_DelayPopup(popupInfo, plot)
	local saved = {}
	for _, k in ipairs({ "Type", "Data1", "Data2", "Data3", "Data4", "Data5", "Data6",
	                     "Option1", "Option2", "Option3", "Option4", "Text", "Priority" }) do saved[k] = popupInfo[k] end
	saved.MEC_FallShown = true
	UI.LookAt(plot, 0)
	local waited = 0.0
	local function OnUpdate(tickCount, timeIncrement)
		waited = waited + (timeIncrement or 0.033)
		if waited < MEC_FALL_DELAY or not ContextPtr:IsHidden() then return end
		Events.LocalMachineAppUpdate.Remove(OnUpdate)
		print("MEC_FallPopup: the fall has played, showing the capture popup")
		OnDisplay(saved)
	end
	Events.LocalMachineAppUpdate.Add(OnUpdate)
	print("MEC_FallPopup: capture popup held for " .. MEC_FALL_DELAY .. " s while the fall plays")
end
