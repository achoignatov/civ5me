-- MEC_FallLeader (in-game addin, tools/build_dlc.py): the order of things after this player captures a city whose
-- landmark has a fall (Denethor, 2026-11-30): (1) the fall plays (MEC_FALL_DELAY s; leader messages are held, see
-- MEC_LeaderHold.lua), (2) a held leader message is shown here (the leader's scene picture, his words), (3) then the
-- Annex / Puppet popup (MEC_FallPopup.lua waits while LuaEvents.MEC_FallBusy says so). Only this client's UI: nothing
-- here changes game state.
--
-- The fall itself is the landmark's FALL variant, set in the game state by MEC_LandmarkImprovements.lua (a Lua swap
-- of the ART alone failed in game: the renderer obeys a Lua SerialEventImprovementDestroyed, not a Created; ShowArt
-- is kept unused for the record). For 30 s after a capture every art event is logged (diagnostics).
-- @@LEADER_IMAGES@@  (replaced at build time: g_MEC_LeaderImages = { [scene xml, lower case] = picture })
include("FLuaVector")
local MEC_FALL_DELAY = 10.0       -- the game creates the art ~1.2 s after the capture, the fall takes 7.7 s
local FALL_START = 0.3           -- after the capture's own art changes have settled
local FALL_END = 8.6             -- FALL_START + the run and fall (7.7 s) + a margin: he is gone by then
local CREATE_AFTER = 0.25        -- the in-game test of 2026-11-30: Destroyed + Created in ONE frame left the tile
                                 -- empty (the destroy wins); so the create comes a little later
local g_Diag = -1.0              -- log every art event until this g_Clock time (diagnostics after a capture)
local g_Clock = 0.0
local g_Jobs = {}                -- { at = g_Clock time, fn = function }
local g_Seen = {}                -- "hexX,hexY" -> the arguments of the engine's last SerialEventImprovementCreated
local g_FallSet = {}             -- improvement ID -> true for the FALL variants (our own events)
for row in GameInfo.Improvements() do
	if string.find(row.Type, "^IMPROVEMENT_MEC_LM_.+_FALL$") then g_FallSet[row.ID] = true end
end
local g_Logged = 0

local function Diag(what)
	if g_Clock <= g_Diag then print(string.format("MEC_FallLeader: [%.2f] %s", g_Clock, what)) end
end
Events.SerialEventImprovementCreated.Add(function(hexX, hexY, culture, continent, player, imp, res, era, state)
	Diag("event ImprovementCreated(" .. table.concat({ tostring(hexX), tostring(hexY), tostring(culture),
		tostring(continent), tostring(player), tostring(imp), tostring(res), tostring(era), tostring(state) }, ", ") .. ")")
	if g_FallSet[imp] then return end
	g_Seen[hexX .. "," .. hexY] = { hexX, hexY, culture, continent, player, imp, res, era, state }
	if g_Logged < 3 and imp ~= nil and imp >= 0 then
		g_Logged = g_Logged + 1
		print("MEC_FallLeader: engine SerialEventImprovementCreated(" .. table.concat({ tostring(hexX), tostring(hexY),
			tostring(culture), tostring(continent), tostring(player), tostring(imp), tostring(res), tostring(era),
			tostring(state) }, ", ") .. ")")
	end
end)

Events.SerialEventImprovementDestroyed.Add(function(hexX, hexY) Diag("event ImprovementDestroyed(" .. tostring(hexX)
	.. ", " .. tostring(hexY) .. ")") end)
Events.SerialEventCityCreated.Add(function(hex, playerID, cityID) Diag("event CityCreated(player " .. tostring(playerID)
	.. ", city " .. tostring(cityID) .. ")") end)
Events.SerialEventCityDestroyed.Add(function(hex, playerID, cityID) Diag("event CityDestroyed(player "
	.. tostring(playerID) .. ", city " .. tostring(cityID) .. ")") end)
Events.SerialEventCityCaptured.Add(function(hex, playerID, cityID, newPlayerID) Diag("event CityCaptured(player "
	.. tostring(playerID) .. " -> " .. tostring(newPlayerID) .. ")") end)

local function After(dt, fn)
	table.insert(g_Jobs, { at = g_Clock + dt, fn = fn })
end

-- this client's renderer: the tile's art becomes improvement imp (the engine's own arguments for that tile):
-- destroyed now, created CREATE_AFTER s later
local function ShowArt(x, y, imp, why)
	local hex = ToHexFromGrid(Vector2(x, y))
	local a = g_Seen[hex.x .. "," .. hex.y]
	if a == nil then
		local plot = Map.GetPlot(x, y)
		local owner = plot:GetOwner()
		local era = (owner >= 0 and Players[owner]) and Players[owner]:GetCurrentEra() or 0
		a = { hex.x, hex.y, plot:GetContinentArtType(), plot:GetContinentArtType(), owner, imp, -1, era, 2 }
		print("MEC_FallLeader: no engine event seen for (" .. x .. "," .. y .. "): made-up arguments")
	end
	print("MEC_FallLeader: art of (" .. x .. "," .. y .. ") -> improvement " .. imp .. " (" .. why .. "), args "
		.. table.concat({ tostring(a[1]), tostring(a[2]), tostring(a[3]), tostring(a[4]), tostring(a[5]), tostring(imp),
		tostring(a[7]), tostring(a[8]), tostring(a[9]) }, ", "))
	Events.SerialEventImprovementDestroyed(hex.x, hex.y)
	After(CREATE_AFTER, function()
		Events.SerialEventImprovementCreated(a[1], a[2], a[3], a[4], a[5], imp, a[7], a[8], a[9])
	end)
end
local g_Held = {}          -- leader messages held during the fall, in order
local g_Timer = nil        -- seconds since the capture while holding, else nil
local g_Showing = false

local function FitBackdrop(tex)
	local screenW, screenH = UIManager:GetScreenSizeVal()
	local texW, texH = 1600, 900
	local scale = math.max(screenW / texW, screenH / texH)
	local u, v = screenW / scale, screenH / scale
	Controls.Backdrop:SetTexture(tex)
	Controls.Backdrop:SetSizeVal(screenW, screenH)
	Controls.Backdrop:SetTextureOffsetVal(math.floor((texW - u) / 2), math.floor((texH - v) / 2))
	Controls.Backdrop:SetTextureSizeVal(u, v)
	Controls.Backdrop:NormalizeTexture()
end

local function Finish()
	g_Showing = false
	LuaEvents.MEC_FallBusy(false)
	print("MEC_FallLeader: done, the capture popup may show")
end

local function ShowNext()
	local m = table.remove(g_Held, 1)
	if not m then
		UIManager:DequeuePopup(ContextPtr)
		Finish()
		return
	end
	g_Showing = true
	local player = Players[m.player]
	local leader = player and GameInfo.Leaders[player:GetLeaderType()]
	local tex = leader and leader.ArtDefineTag and g_MEC_LeaderImages[string.lower(leader.ArtDefineTag)]
	Controls.Backdrop:SetHide(tex == nil)
	if tex then FitBackdrop(tex) end
	local title = ""
	if leader then
		title = Locale.ConvertTextKey(leader.Description)
		if player:GetCivilizationShortDescriptionKey() then
			title = title .. " - " .. Locale.ConvertTextKey(player:GetCivilizationShortDescriptionKey())
		end
	end
	Controls.TitleText:SetText(title)
	Controls.LeaderSpeech:SetText(m.text or "")
	local h = Controls.LeaderSpeech:GetSize().y + 48
	Controls.SpeechFrame:SetSizeY(h)
	Controls.SpeechBorder:SetSizeY(h + 4)
	if ContextPtr:IsHidden() then UIManager:QueuePopup(ContextPtr, PopupPriority.LeaderHead) end
	print("MEC_FallLeader: showing the held message of player " .. tostring(m.player))
end
Controls.ContinueButton:RegisterCallback(Mouse.eLClick, ShowNext)
ContextPtr:SetInputHandler(function(uiMsg, wParam, lParam)
	if uiMsg == KeyEvents.KeyDown and (wParam == Keys.VK_ESCAPE or wParam == Keys.VK_RETURN) then
		ShowNext()
		return true
	end
end)

local function OnUpdate(tickCount, timeIncrement)
	local dt = timeIncrement or 0.033
	g_Clock = g_Clock + dt
	local due = {}
	for i = #g_Jobs, 1, -1 do
		if g_Jobs[i].at <= g_Clock then table.insert(due, 1, table.remove(g_Jobs, i)) end
	end
	for _, j in ipairs(due) do j.fn() end
	if g_Timer == nil then return end
	g_Timer = g_Timer + dt
	if g_Timer < MEC_FALL_DELAY then return end
	g_Timer = nil
	LuaEvents.MEC_FallHoldState(false)
	if #g_Held > 0 then ShowNext() else Finish() end
end
Events.LocalMachineAppUpdate.Add(OnUpdate)

-- from MEC_LandmarkImprovements.lua (the synchronised capture, on every client): the fall plays on this client's
-- renderer if it can see the tile; this player's own capture also holds the leader messages and the popup
LuaEvents.MEC_FallCaptured.Add(function(x, y, newOwner, plainImp, fallImp, isCapture)
	local plot = Map.GetPlot(x, y)
	g_Diag = g_Clock + 30.0
	Diag("MEC_FallCaptured at (" .. x .. "," .. y .. ") by player " .. tostring(newOwner)
		.. ", the plot reports improvement " .. tostring(plot and plot:GetImprovementType()))
	if not isCapture or newOwner ~= Game.GetActivePlayer() then return end
	UI.LookAt(plot, 0)
	g_Timer = 0.0
	LuaEvents.MEC_FallBusy(true)
	LuaEvents.MEC_FallHoldState(true)
	print("MEC_FallLeader: capture at (" .. x .. "," .. y .. "): leader messages held for " .. MEC_FALL_DELAY .. " s")
end)

LuaEvents.MEC_HeldLeaderMessage.Add(function(iPlayer, iDiploUIState, szLeaderMessage, iAnimationAction, iData1)
	table.insert(g_Held, { player = iPlayer, text = szLeaderMessage })
end)

ContextPtr:SetHide(true)
