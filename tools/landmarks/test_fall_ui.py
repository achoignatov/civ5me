"""The order of the screens after a capture with a fall (Denethor, 2026-11-30), with the BUILT files in separate Lua
states (one per UI context, as in the game) sharing one event bus (LuaEvents / Events):
  capture -> the fall plays (8 s): Aragorn's defeat message is held, the engine's leader view left at once
  -> the held message shows (MEC_FallLeader: his picture, his words) -> Continue -> the Annex / Puppet popup
  (and the ward sold). Every global the scripts touch must be stubbed here (strict globals).
Run: build/venv/bin/python tools/landmarks/test_fall_ui.py      (needs lupa; run tools/build_dlc.py first)
"""
import os

from lupa.lua51 import LuaRuntime

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
UI = os.path.join(ROOT, 'dist', 'DLC_Shared', 'Shared', 'MiddleEarth', 'UI')
LOG = []


class Event:
    def __init__(self, name):
        self.name, self.fns = name, []

    def Add(self, f):
        self.fns.append(f)

    def Remove(self, f):
        # lupa hands out a new wrapper per call: compare the Lua functions themselves (their addresses)
        self.fns = [g for g in self.fns if str(g) != str(f)]

    def __call__(self, *a):
        for f in list(self.fns):
            f(*a)


class Bus:
    def __init__(self):
        self.ev = {}

    def get(self, name):
        if name not in self.ev:
            self.ev[name] = Event(name)
        return self.ev[name]


LUA_EVENTS, ENGINE = Bus(), Bus()
BUSES = {'lua': LUA_EVENTS, 'engine': ENGINE}


def py_add(kind, name, f):
    BUSES[kind].get(name).Add(f)


def py_remove(kind, name, f):
    BUSES[kind].get(name).Remove(f)


def py_fire(kind, name, *a):
    BUSES[kind].get(name)(*a)

COMMON = r'''
-- the buses by NAME (lupa may hand a Lua call to the wrong Python object when objects are passed around)
local py_add, py_remove, py_fire = ...
local function bus(kind)
  return setmetatable({}, { __index = function(_, k)
    return setmetatable({ Add = function(f) py_add(kind, k, f) end, Remove = function(f) py_remove(kind, k, f) end },
                        { __call = function(_, ...) py_fire(kind, k, ...) end })
  end })
end
LuaEvents = bus("lua")
Events = bus("engine")
Game = { GetActivePlayer = function() return 0 end }
PopupPriority = { GenericPopup = 1, LeaderHead = 5 }
STATE = { queued = 0, dequeued = 0, hidden = true, left = 0 }
ContextPtr = { IsHidden = function() return STATE.hidden end, SetHide = function(self, b) STATE.hidden = b end,
               SetInputHandler = function(self, f) STATE.input = f end }
UIManager = { GetScreenSizeVal = function() return 1920, 1080 end,
              QueuePopup = function(self, c, p) STATE.queued = STATE.queued + 1; STATE.hidden = false end,
              DequeuePopup = function(self, c) STATE.dequeued = STATE.dequeued + 1; STATE.hidden = true end }
'''
# the game's UI Lua has no rawget / rawset (the in-game test of 2026-11-30: "attempt to call global 'rawget'")
STRICT = ('rawget, rawset = nil, nil\n'
          'setmetatable(_G, { __index = function(_, k) error("unknown global " .. tostring(k), 2) end })')


def runtime(extra, paths):
    L = LuaRuntime(unpack_returned_tuples=True)
    L.globals().print = lambda *a: LOG.append(' '.join(str(x) for x in a))
    L.execute(COMMON, py_add, py_remove, py_fire)
    L.execute(extra)
    L.execute(STRICT)
    for path in ([paths] if isinstance(paths, str) else paths):
        L.execute(open(path, encoding='latin-1').read())
    return L


def tick(seconds, dt=0.05):
    for _ in range(int(round(seconds / dt))):
        ENGINE.get('LocalMachineAppUpdate')(0, dt)


def main():
    # GenericPopup.lua includes every *Popup.lua in an order that changes: both orders must work
    stock = os.path.join(ROOT, 'vendor', 'civ5', 'PuppetCityPopup_BNW.lua')
    ours = os.path.join(UI, 'InGame', 'PopupsGeneric', 'MECFallHoldPopup.lua')
    for order in ([stock, ours], [ours, stock]):
        LUA_EVENTS.ev.clear()
        ENGINE.ev.clear()
        scenario(order)
        print('order %s: OK' % ' then '.join(os.path.basename(p) for p in order))
    print('\n'.join(LOG))
    print('OK: test_fall_ui')


def scenario(popup_files):
    # (A) MEC_FallLeader: the held leader message, shown after the fall
    A = runtime(r'''
local function stub()
  return setmetatable({ text = "", hidden = false }, { __index = {
    SetText = function(self, t) self.text = t end, SetHide = function(self, b) self.hidden = b end,
    SetTexture = function(self, t) self.tex = t end, SetSizeVal = function() end, SetTextureOffsetVal = function() end,
    SetTextureSizeVal = function() end, NormalizeTexture = function() end, SetSizeY = function() end,
    GetSize = function() return { x = 580, y = 40 } end,
    RegisterCallback = function(self, m, f) self.click = f end } })
end
local made = {}
Controls = setmetatable({}, { __index = function(t, k) made[k] = made[k] or stub(); return made[k] end })
Mouse = { eLClick = 1 }
KeyEvents = { KeyDown = 256 }
Keys = { VK_ESCAPE = 27, VK_RETURN = 13 }
Locale = { ConvertTextKey = function(k) return k end }
local function rows(t) return setmetatable(t, { __call = function() local i = 0; return function() i = i + 1; return t[i] end end }) end
GameInfo = { Leaders = { [9] = { Type = "LEADER_MEC_ARAGORN", Description = "TXT_KEY_LEADER_MEC_ARAGORN",
                                 ArtDefineTag = "gondor_scene.xml" } },
             Improvements = rows({ { ID = 50, Type = "IMPROVEMENT_MEC_LM_MINAS_TIRITH" },
                                   { ID = 51, Type = "IMPROVEMENT_MEC_LM_MINAS_TIRITH_FALL" } }) }
function include(name) end
function Vector2(x, y) return { x = x, y = y } end
function ToHexFromGrid(v) return { x = v.x - 5, y = v.y } end
REVEALED = true
local plot = { GetImprovementType = function() return 50 end, GetOwner = function() return 0 end,
               GetContinentArtType = function() return 1 end,
               IsRevealed = function(self, team, dbg) return REVEALED end }
Map = { GetPlot = function(x, y) return plot end }
Game.GetActiveTeam = function() return 0 end
LOOKED = 0
UI = { LookAt = function(p, n) LOOKED = LOOKED + 1 end }
Players = { [3] = { GetLeaderType = function() return 9 end,
                    GetCivilizationShortDescriptionKey = function() return "TXT_KEY_CIV_MEC_GONDOR_SHORT" end } }
''', os.path.join(UI, 'MEC_FallLeader.lua'))
    # (B) a stock leader screen (the root: forwards held messages) = the splice + a stand-in handler
    hold = open(os.path.join(ROOT, 'tools', 'landmarks', 'MEC_LeaderHold.lua'), encoding='utf-8').read()
    B = LuaRuntime(unpack_returned_tuples=True)
    B.globals().print = lambda *a: LOG.append(' '.join(str(x) for x in a))
    B.execute(COMMON, py_add, py_remove, py_fire)
    B.execute('SHOWN = {}; UI = { RequestLeaveLeader = function() STATE.left = STATE.left + 1 end }')
    B.execute(STRICT)
    B.execute(hold + '\nfunction LeaderMessageHandler(p, s, msg) table.insert(SHOWN, msg) end\n'
              'Events.AILeaderMessage.Add( MEC_HeldLeaderMessage( LeaderMessageHandler, true ) );')
    # (C) the capture popup (GenericPopup context with the built PuppetCityPopup.lua)
    C = runtime(r'''
PopupLayouts = {}
ButtonPopupTypes = { BUTTONPOPUP_CITY_CAPTURED = 7 }
local function rows(t) return setmetatable({}, { __call = function() local i = 0; return function() i = i + 1; return t[i] end end }) end
GameInfo = { Improvements = rows({ { ID = 50, Type = "IMPROVEMENT_MEC_LM_MINAS_TIRITH" },
                                   { ID = 51, Type = "IMPROVEMENT_MEC_LM_MINAS_TIRITH_FALL" } }),
             Buildings = rows({ { ID = 7, Type = "BUILDING_MEC_FALL_WARD" } }) }
PLOT = { GetImprovementType = function() return 51 end }
local any = setmetatable({}, { __index = function() return function() return 0 end end })
CITY = setmetatable({ GetID = function() return 3 end, Plot = function() return PLOT end,
  IsHasBuilding = function(self, b) return b == 7 end, IsBuildingSellable = function() return true end,
  GetPreviousOwner = function() return 3 end, GetNameKey = function() return "K" end,
  GetOriginalOwner = function() return 3 end }, { __index = any })
Players = { [0] = setmetatable({ GetCityByID = function() return CITY end, MayNotAnnex = function() return false end,
                                 CanRaze = function() return false end }, { __index = any }) }
Locale = { ConvertTextKey = function(k) return k end }
SHOWN_POPUP = 0
function SetPopupText() SHOWN_POPUP = SHOWN_POPUP + 1 end
function AddButton() end
SOLD = 0
TaskTypes = {}; Controls = {}
Network = { SendSellBuilding = function() SOLD = SOLD + 1 end }
UI = { LookAt = function() end }
function OnDisplay(info) return PopupLayouts[info.Type](info) end
''', popup_files)

    # 0. the first frames: the popup wrapper installs itself over whichever capture layout was included last
    tick(0.1)
    assert C.eval('PopupLayouts[7]') is not None
    # 1. the synchronised capture (MEC_LandmarkImprovements.lua) -> this client's UI holds, the camera goes there
    LUA_EVENTS.get('MEC_FallCaptured')(11, 11, 0, 50, 51, True)
    tick(0.5)
    assert A.eval('LOOKED') == 1
    # 2. the capture popup arrives (held), Aragorn's defeat message arrives (held, leader view left)
    C.execute('R = PopupLayouts[7]({ Type = 7, Data1 = 3, Data2 = 0, Data3 = 0, Data4 = 0, Data5 = -1 })')
    assert C.globals().R is False
    ENGINE.get('AILeaderMessage')(3, 4, 'You have defeated us.', 0, 0)
    assert len(B.eval('SHOWN')) == 0 and B.eval('STATE.left') == 1
    tick(8.8)
    assert A.eval('STATE.queued') == 0 and C.eval('SHOWN_POPUP') == 0
    # 3. the fall is over: Aragorn's message shows (his picture, his words); the popup still waits
    tick(1.0)
    assert A.eval('STATE.queued') == 1 and A.eval('Controls.LeaderSpeech.text') == 'You have defeated us.'
    assert A.eval('Controls.Backdrop.tex') == 'FBI_Gondor.dds', A.eval('Controls.Backdrop.tex')
    tick(20.8)
    assert C.eval('SHOWN_POPUP') == 0 and C.eval('SOLD') == 0
    # 4. Continue -> the Annex / Puppet popup, the ward sold
    A.eval('Controls.ContinueButton.click')()
    assert A.eval('STATE.dequeued') == 1
    tick(0.2)
    assert C.eval('SHOWN_POPUP') == 1 and C.eval('SOLD') == 1, (C.eval('SHOWN_POPUP'), C.eval('SOLD'))
    # 5. afterwards leader messages go straight to the stock screens again
    ENGINE.get('AILeaderMessage')(3, 4, 'Later.', 0, 0)
    assert list(B.eval('SHOWN').values()) == ['Later.'] and B.eval('STATE.left') == 1
    # 6. another player's capture holds nothing on this client
    LUA_EVENTS.get('MEC_FallCaptured')(11, 11, 2, 50, 51, True)
    ENGINE.get('AILeaderMessage')(3, 4, 'Other.', 0, 0)
    assert list(B.eval('SHOWN').values()) == ['Later.', 'Other.']


if __name__ == '__main__':
    main()
