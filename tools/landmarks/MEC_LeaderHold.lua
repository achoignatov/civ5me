-- MEC_LeaderHold: spliced into the stock leader screens (LeaderHeadRoot, DiscussionDialog, DiploTrade) by
-- tools/build_dlc.py (build_leader_hold). 2026-11-30, Denethor's fall: a leader message that arrives while the fall
-- plays after this player's capture (Aragorn's "you have defeated us") would cover the city. While MEC_FallLeader.lua
-- says so (LuaEvents.MEC_FallHoldState), every leader message is held: the leader view the engine opened is left at
-- once, and the root screen hands the message to MEC_FallLeader, which shows it (the leader's picture, his words)
-- when the fall is over, before the Annex / Puppet popup.
local MEC_Holding = false
LuaEvents.MEC_FallHoldState.Add(function(holding) MEC_Holding = holding end)

function MEC_HeldLeaderMessage(handler, forward)
	return function(iPlayer, iDiploUIState, szLeaderMessage, iAnimationAction, iData1)
		if MEC_Holding then
			if forward then
				print("MEC_LeaderHold: leader message of player " .. tostring(iPlayer) .. " held while the fall plays")
				UI.RequestLeaveLeader()
				LuaEvents.MEC_HeldLeaderMessage(iPlayer, iDiploUIState, szLeaderMessage, iAnimationAction, iData1)
			end
			return
		end
		return handler(iPlayer, iDiploUIState, szLeaderMessage, iAnimationAction, iData1)
	end
end
