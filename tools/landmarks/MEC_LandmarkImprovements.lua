-- MEC_LandmarkImprovements
-- Landmark models as tile IMPROVEMENTS (docs/LANDMARKS.md).
--
-- A city whose name matches a landmark gets that purely visual improvement on its plot, and so does the ORIGINAL
-- capital of the landmark's civilization (or city-state) whatever it is called (the Third Age maps rename cities by
-- their founding tile: the Hobbits' capital becomes Bag End, Tuckborough...). Every other city keeps stock art. The city's own art
-- is never touched.
-- Founding and capture clear a city plot's improvement (CvCity::init), so every sync re-applies it.
--
-- Multiplayer: runs on every client and changes game state only from synchronised GameEvents, deciding from
-- synchronised data only (players, plots, civilization types), so every client sets exactly the same plots.
-- Log lines start with "MEC_LMI" and report what the plot says AFTER the change (read back from the game).
--------------------------------------------------------------

-- @@LANDMARK_TABLE@@  (replaced at build time by tools/landmarks/improvements.py)

-- Lookups by iterating the rows (direct GameInfo.X["TYPE"] indexing returned wrong rows in game, 2026-11-23).
local g_ID, g_Type = {}, {}
for row in GameInfo.Improvements() do
	g_ID[row.Type] = row.ID
	g_Type[row.ID] = row.Type
end
local g_IsOurs = {}
local g_ByName = {}      -- city name key, or lower-cased typed name -> improvement ID
for _, def in ipairs(g_LandmarkDefs) do
	local id = g_ID[def.Improvement]
	if id then
		g_IsOurs[id] = true
		for _, k in ipairs(def.Keys) do g_ByName[k] = id end
		for _, a in ipairs(def.Aliases) do g_ByName[string.lower(a)] = id end
	else
		print("MEC_LMI: improvement " .. def.Improvement .. " missing from the database")
	end
end
-- v5 (2026-11-30): a landmark with a FALL variant (Minas Tirith: Denethor's one run and fall) shows it from the
-- moment its city is captured until the capturer's next turn; then the plain landmark again. The FALL variant uses
-- the ANIMATED layout handler: a fresh model starts its hour-long clip at 0 (the in-game tests). g_Falling[plot
-- index] = the player whose next turn ends it; set and cleared only from synchronised GameEvents, so every client
-- has the same improvement. (Swapping only the ART from Lua failed in game: the renderer obeys a Lua
-- SerialEventImprovementDestroyed but not a Lua SerialEventImprovementCreated.)
local g_Falling = {}
local g_FallID = {}      -- plain improvement ID -> its fall variant's ID
for plain, fall in pairs(g_FallOf or {}) do
	if g_ID[plain] and g_ID[fall] then
		g_FallID[g_ID[plain]] = g_ID[fall]
		g_IsOurs[g_ID[fall]] = true
	else
		print("MEC_LMI: fall variant " .. tostring(fall) .. " of " .. tostring(plain) .. " missing from the database")
	end
end

-- The WARD (multiplayer): a captured city whose fall plays can't be taken again meanwhile. The capture gives it
-- the hidden building g_FallWard (+10000 hit points); the capturer's client sells it (a synchronised network command)
-- when its Annex/Puppet popup appears after the fall (MEC_FallPopup.lua); else the capturer's next turn removes it.
local g_WardID = -1
for row in GameInfo.Buildings() do
	if row.Type == g_FallWard then g_WardID = row.ID end
end
local g_Warded = {}      -- plot index -> the capturer (his next turn ends the ward at the latest)

local g_CivID
local g_ByCiv = {}       -- civilization ID -> improvement ID (for that civilization's original capital)
for row in GameInfo.Civilizations() do
	if row.Type == g_AnchorCiv then g_CivID = row.ID end
	for _, def in ipairs(g_LandmarkDefs) do
		if def.Civ == row.Type and g_ID[def.Improvement] then g_ByCiv[row.ID] = g_ID[def.Improvement] end
	end
end

local g_ByMinor = {}     -- minor civilization ID -> improvement ID (for that city-state's original capital)
for row in GameInfo.MinorCivilizations() do
	for _, def in ipairs(g_LandmarkDefs) do
		if def.Minor == row.Type and g_ID[def.Improvement] then g_ByMinor[row.ID] = g_ID[def.Improvement] end
	end
end

local function Name(id)
	if id == nil or id < 0 then return "none" end
	return g_Type[id] or tostring(id)
end

-- Set the plot's improvement (no builder: -1 is the DLL's own default) and log what the game reports back.
local function SetPlot(plot, id, why)
	local before = plot:GetImprovementType()
	if before == id then return end
	plot:SetImprovementType(id, -1)
	print("MEC_LMI: " .. why .. " (" .. plot:GetX() .. "," .. plot:GetY() .. ") " .. Name(before) .. " -> " .. Name(id)
		.. ", plot now reports " .. Name(plot:GetImprovementType()))
end

-- The city's name KEY (synchronised; the same with or without Dynamic City Naming), else a name a player typed
-- (compared case-insensitively). Never the localised display name: it differs between clients.
local function LandmarkFor(city)
	if g_AllCities then return g_ID[g_AllCities] end
	local key = city:GetNameKey()
	local own = key and (g_ByName[key] or g_ByName[string.lower(key)])
	if own then return own end
	-- the founding capital of a civilization with a landmark (synchronised: original owner, original capital)
	if city:IsOriginalCapital() then
		local founder = Players[city:GetOriginalOwner()]
		local civ = founder and g_ByCiv[founder:GetCivilizationType()]
		if civ then return civ end
		-- ...or of a city-state with one (Entwood: Treebeard)
		local minor = founder and founder:IsMinorCiv() and g_ByMinor[founder:GetMinorCivType()]
		if minor then return minor end
	end
	-- size-ladder render test (improvements.TEST_LADDER): every other city gets a variant by its map position
	if #g_Ladder > 0 then
		return g_ID[g_Ladder[(5 * city:GetX() + 3 * city:GetY()) % #g_Ladder + 1]]
	end
	return nil
end

local function SyncCity(city)
	if not city then return end
	local plot = city:Plot()
	local want = LandmarkFor(city)
	if want and g_Falling[plot:GetPlotIndex()] ~= nil and g_FallID[want] then
		want = g_FallID[want]
	end
	if want then
		SetPlot(plot, want, "city " .. tostring(city:GetNameKey()))
	elseif g_IsOurs[plot:GetImprovementType()] then
		SetPlot(plot, -1, "city " .. tostring(city:GetNameKey()) .. " (no landmark)")
	end
end

-- Control plots next to the anchor capital (Mordor's, else the first human's): land, not a mountain, not impassable,
-- no city, and no improvement other than ours. Fixed direction order 0..5, so every client picks the same plots.
local g_ControlPlots = nil
local function ControlCity()
	for playerID = 0, GameDefines.MAX_MAJOR_CIVS - 1 do
		local p = Players[playerID]
		if p and p:IsAlive() and g_CivID and p:GetCivilizationType() == g_CivID and p:GetCapitalCity() then
			return p:GetCapitalCity()
		end
	end
	for playerID = 0, GameDefines.MAX_MAJOR_CIVS - 1 do
		local p = Players[playerID]
		if p and p:IsAlive() and p:IsHuman() and p:GetCapitalCity() then return p:GetCapitalCity() end
	end
end

local function SyncControls()
	local city = ControlCity()
	if not city then return end
	if not g_ControlPlots then
		g_ControlPlots = {}
		local n = 1
		for dir = 0, 5 do
			local plot = Map.PlotDirection(city:GetX(), city:GetY(), dir)
			if n <= #g_Controls and plot and not plot:IsWater() and not plot:IsMountain() and not plot:IsImpassable()
				and not plot:IsCity() and (plot:GetImprovementType() < 0 or g_IsOurs[plot:GetImprovementType()]) then
				g_ControlPlots[n] = plot
				print("MEC_LMI: control " .. g_Controls[n][1] .. " = " .. g_Controls[n][2] .. " at ("
					.. plot:GetX() .. "," .. plot:GetY() .. "), next to " .. tostring(city:GetNameKey()))
				n = n + 1
			end
		end
	end
	for i, plot in ipairs(g_ControlPlots) do
		local id = g_ID[g_Controls[i][2]]
		if id and not plot:IsCity() then SetPlot(plot, id, "control " .. g_Controls[i][1]) end
	end
end

local function SyncAll()
	for playerID = 0, GameDefines.MAX_PLAYERS - 1 do
		local player = Players[playerID]
		if player and player:IsAlive() then
			for city in player:Cities() do SyncCity(city) end
		end
	end
	SyncControls()
end

local function SyncAt(x, y)
	local plot = Map.GetPlot(x, y)
	if plot then SyncCity(plot:GetPlotCity()) end
	SyncControls()
end

-- Start a fall at a city plot (if its landmark has one): its FALL variant until the player's next turn (a NEW model:
-- cleared first if it is already there). ward: also give the city the ward (captures).
local function StartFall(x, y, playerID, why, ward)
	local plot = Map.GetPlot(x, y)
	local city = plot and plot:GetPlotCity()
	local want = city and LandmarkFor(city)
	if not (want and g_FallID[want]) then return end
	g_Falling[plot:GetPlotIndex()] = playerID
	if plot:GetImprovementType() == g_FallID[want] then SetPlot(plot, -1, "restart fall") end
	SyncAt(x, y)
	print("MEC_LMI: " .. why .. " at (" .. x .. "," .. y .. "): the fall plays until player " .. playerID .. "'s next turn")
	if ward and g_WardID >= 0 then
		city:SetNumRealBuilding(g_WardID, 1)
		g_Warded[plot:GetPlotIndex()] = playerID
		print("MEC_LMI: ward on (" .. x .. "," .. y .. "): " .. city:GetMaxHitPoints() .. " hit points")
	end
	-- this client's UI (MEC_FallLeader.lua): for the capturer, hold leader messages and the capture popup while the
	-- fall plays (and log the art events)
	LuaEvents.MEC_FallCaptured(x, y, playerID, want, g_FallID[want], ward == true)
end

-- The capture test (g_CaptureTest, off in a release): an AI founds a city with a fall (Gondor: Minas Tirith) -> the
-- first human player meets it, declares war, and gets Musketmen on every free tile next to the city and Artillery on
-- every free tile two away. Runs inside the synchronised founding event, deciding from synchronised data only.
local function UnitID(t)
	for row in GameInfo.Units() do if row.Type == t then return row.ID end end
	return -1
end
local function FreeTile(plot)
	return plot ~= nil and not plot:IsWater() and not plot:IsMountain() and not plot:IsImpassable()
		and not plot:IsCity() and plot:GetNumUnits() == 0
end
local function CaptureTestArmy(founderID, x, y)
	local founder = Players[founderID]
	if founder:IsHuman() then return end
	local plot = Map.GetPlot(x, y)
	local want = LandmarkFor(plot:GetPlotCity())
	if not (want and g_FallID[want]) then return end
	local human
	for i = 0, GameDefines.MAX_MAJOR_CIVS - 1 do
		local p = Players[i]
		if p and p:IsAlive() and p:IsHuman() then human = p break end
	end
	if not human then return end
	local team = Teams[human:GetTeam()]
	if not team:IsHasMet(founder:GetTeam()) then team:Meet(founder:GetTeam(), false) end
	if not team:IsAtWar(founder:GetTeam()) then team:DeclareWar(founder:GetTeam()) end
	local musket, artillery = UnitID("UNIT_MUSKETMAN"), UnitID("UNIT_ARTILLERY")
	local ring1, ring2, seen = {}, {}, { [plot:GetPlotIndex()] = true }
	for d = 0, 5 do
		local p1 = Map.PlotDirection(x, y, d)
		if p1 and not seen[p1:GetPlotIndex()] then seen[p1:GetPlotIndex()] = true; table.insert(ring1, p1) end
	end
	for _, p1 in ipairs(ring1) do
		for d = 0, 5 do
			local p2 = Map.PlotDirection(p1:GetX(), p1:GetY(), d)
			if p2 and not seen[p2:GetPlotIndex()] and Map.PlotDistance(x, y, p2:GetX(), p2:GetY()) == 2 then
				seen[p2:GetPlotIndex()] = true; table.insert(ring2, p2)
			end
		end
	end
	local n1, n2 = 0, 0
	for _, p in ipairs(ring1) do
		if musket >= 0 and FreeTile(p) then human:InitUnit(musket, p:GetX(), p:GetY()); n1 = n1 + 1 end
	end
	for _, p in ipairs(ring2) do
		if artillery >= 0 and FreeTile(p) then human:InitUnit(artillery, p:GetX(), p:GetY()); n2 = n2 + 1 end
	end
	print("MEC_LMI: TEST capture army for player " .. human:GetID() .. " round (" .. x .. "," .. y .. "): "
		.. n1 .. " Musketmen, " .. n2 .. " Artillery; at war with player " .. founderID .. ": "
		.. tostring(team:IsAtWar(founder:GetTeam())))
end

GameEvents.PlayerCityFounded.Add(function(playerID, x, y)
	if g_FallOnFound then StartFall(x, y, playerID, "TEST founding") end
	SyncAt(x, y)
	if g_CaptureTest then CaptureTestArmy(playerID, x, y) end
end)
GameEvents.CityCaptureComplete.Add(function(oldOwner, isCapital, x, y, newOwner)
	StartFall(x, y, newOwner, "capture by player " .. newOwner, true)
	SyncAt(x, y)
end)
-- the ward is never built nor bought
GameEvents.CityCanConstruct.Add(function(playerID, cityID, buildingType)
	return buildingType ~= g_WardID
end)
-- (not while the plot is still cleared: during a capture the city briefly carries the new owner's default name, and
-- syncing then put Bag End on Minas Tirith for an instant, in the same frame as the FALL variant; the capture's and
-- the founding's own events sync it right after)
GameEvents.SetPopulation.Add(function(x, y, oldPop, newPop)
	local plot = Map.GetPlot(x, y)
	if plot and plot:GetImprovementType() < 0 then return end
	SyncAt(x, y)
end)
GameEvents.PlayerDoTurn.Add(function(playerID)
	for idx, who in pairs(g_Falling) do
		if who == playerID then g_Falling[idx] = nil end
	end
	for idx, who in pairs(g_Warded) do
		if who == playerID then
			g_Warded[idx] = nil
			local city = Map.GetPlotByIndex(idx):GetPlotCity()
			if city and g_WardID >= 0 and city:IsHasBuilding(g_WardID) then
				city:SetNumRealBuilding(g_WardID, 0)
				print("MEC_LMI: ward off (" .. city:GetX() .. "," .. city:GetY() .. ") at player " .. playerID .. "'s turn")
			end
		end
	end
	SyncAll()
end)
SyncAll()     -- loaded games, and cities that exist before this script runs
print("MEC_LMI: active, " .. #g_LandmarkDefs .. " landmark(s)"
	.. (g_AllCities and (", TEST: every city gets " .. g_AllCities) or ", matched by city name and by civilization's original capital")
	.. (#g_Ladder > 0 and (", TEST ladder on the other cities: " .. table.concat(g_Ladder, " / ")) or "")
	.. ", controls " .. #g_Controls .. ", anchor " .. tostring(g_AnchorCiv) .. (g_CivID and "" or " (not in the database)"))

-- g_RevealMap: render test without fog of war; every plot revealed and kept visible for every human team
-- (the same on every client, so it also works in multiplayer).
if g_RevealMap then
	local teams, n = {}, 0
	for playerID = 0, GameDefines.MAX_MAJOR_CIVS - 1 do
		local player = Players[playerID]
		if player and player:IsAlive() and player:IsHuman() then teams[player:GetTeam()] = true end
	end
	for team in pairs(teams) do
		for i = 0, Map.GetNumPlots() - 1 do
			local plot = Map.GetPlotByIndex(i)
			plot:SetRevealed(team, true)
			plot:ChangeVisibilityCount(team, 1, -1, true, true)
		end
		n = n + 1
	end
	print("MEC_LMI: TEST: fog of war removed for " .. n .. " human team(s), " .. Map.GetNumPlots() .. " plots")
end
