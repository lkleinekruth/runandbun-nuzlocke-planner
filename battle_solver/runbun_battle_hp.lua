-- Both parties' HP for the battle mirror (read by battle_solver/bar_reader.py; settings in run.json).
--
-- Load the copy in your run folder (battle-hp.lua, written by the fight app), not this template:
-- mGBA 0.10 or later, Tools > Scripting, File > Load script. It only reads the game's memory.
-- Loading it again replaces the earlier copy.
--
-- Every frame it reads the opponent's party and the player's (six slots each) and appends a JSON
-- line to battle-hp.jsonl whenever an HP value changes: the exact HP and, for the opponent, the
-- bar's pixels as the game draws them. Of the opponent the fight app uses only the pixels (the
-- exact HP is for the log); the player's HP is shown in the game as numbers and used as it is.
-- With the Run & Bun exporter loaded, the player's lines carry the species, read with
-- the exporter's own decoder, so the app knows whose HP it is. The console shows only what the
-- game shows too (the opponent's level and bar pixels, your party's HP), and whether the files
-- are written.
--
-- The constants below come from the run's run.json ("emulator"; the fight app fills them in
-- when it writes battle-hp.lua). The values in this template are the defaults, Pokemon Run & Bun's:
-- the opponent's party is assumed to start 600 bytes (six Pokemon of 100 bytes) after the
-- player's, as in Emerald, and the player's party address is the one the Run & Bun exporter
-- (github.com/luisvega23/pokemon-run-bun-exporter) uses. If the console shows no opponent or
-- wrong levels in a battle, run findEnemy(level, maxhp) in the scripting console with the
-- opponent's level and the max HP the fight app shows ("simulator: 21/21"), then
-- setEnemy(0x...) with the address it prints (and put it into run.json for the next time).
--
-- It also exports the box for the fight app: when the app writes export-request.txt into
-- the run folder, the script calls the exporter's own global functions (that script must be
-- loaded too; it is not changed) and writes their text into box.txt ("Showdown Export"),
-- encounters.txt ("Encounter List") and hidden_powers.txt ("Hidden Powers"), keeping the
-- previous box.txt as box-previous.txt, then answers in export-done.txt. exportFiles() in the
-- scripting console does the same by hand.

local OUT_DIR = "@OUT_DIR@"
local PLAYER_PARTY = 0x02023A98 -- the player's party in memory
local OPPONENT_OFFSET = 600 -- the opponent's party, in bytes after the player's
local SLOT_SIZE = 100 -- bytes per party Pokemon
local LEVEL_AT = 84 -- in a party Pokemon: the level (1 byte)
local HP_AT = 86 -- the HP (2 bytes)
local MAX_HP_AT = 88 -- the max HP (2 bytes)
local BAR = 48 -- pixels of the opponent's HP bar
local EXPORT_BOX = "printPartyStatus" -- the exporter's function for the "Showdown Export"
local EXPORT_ENCOUNTERS = "getEncounters" -- for the "Encounter List"
local EXPORT_HIDDEN_POWERS = "getHiddens" -- for the "Hidden Powers"
-- The exporter's decoder of one party Pokemon and its table of species names (its globals).
local EXPORT_READ_MON, EXPORT_SPECIES_NAMES = "readPartyMon", "mons"
-- The GBA's work RAM, where findEnemy looks.
local WORK_RAM_FROM, WORK_RAM_TO = 0x02000000, 0x02040000

local checkExportRequest

-- Loading the script again replaces the earlier copy instead of running both.
if battleHp ~= nil and battleHp.callback ~= nil then callbacks:remove(battleHp.callback) end
battleHp = battleHp or {}
battleHp.buffer = battleHp.buffer or console:createBuffer("Battle HP")
-- An address set with setEnemy survives loading the script again, unless the settings' address changed.
local defaultEnemy = PLAYER_PARTY + OPPONENT_OFFSET
if battleHp.enemyParty == nil or battleHp.enemyDefault ~= defaultEnemy then battleHp.enemyParty = defaultEnemy end
battleHp.enemyDefault = defaultEnemy
local buffer = battleHp.buffer
local frame = 0
local file = nil
-- The two parties: the opponent's first, so its lines come first when both change in one frame.
local sides = {
	{name = "opponent", base = function() return battleHp.enemyParty end, last = {}, slots = {}, species = {}},
	{name = "player", base = function() return PLAYER_PARTY end, last = {}, slots = {}, species = {}},
}

-- Whether this mGBA lets the script write its files: tested once at load, kept on screen.
local function checkFiles()
	-- The placeholder is written in two pieces, so that filling in the folder leaves this check alone.
	if OUT_DIR:find("@OUT" .. "_DIR@", 1, true) then
		return "NOT WRITING: this is the template; load battle-hp.lua from your run folder"
	end
	if io == nil then
		return "NOT WRITING: this mGBA gives scripts no file access (no io library)"
	end
	local test, problem = io.open(OUT_DIR .. "/battle-hp-alive.txt", "w")
	if test == nil then
		return "NOT WRITING: cannot write to " .. OUT_DIR .. " (" .. tostring(problem) .. ")"
	end
	test:write("0\n")
	test:close()
	return "writing to " .. OUT_DIR
end
local fileStatus = checkFiles()

local function writing()
	return fileStatus:sub(1, 11) ~= "NOT WRITING"
end

local function pixels(hp, maxhp)
	if hp <= 0 or maxhp <= 0 then return 0 end
	local px = (hp * BAR) // maxhp
	if px < 1 then px = 1 end
	return px
end

local function readSlotAt(base, slot)
	local at = base + slot * SLOT_SIZE
	return emu:read8(at + LEVEL_AT), emu:read16(at + HP_AT), emu:read16(at + MAX_HP_AT)
end

-- The species of a party Pokemon through the exporter's own decoder, when it is loaded (else nil).
local function speciesAt(address)
	local read, names = _ENV[EXPORT_READ_MON], _ENV[EXPORT_SPECIES_NAMES]
	if type(read) ~= "function" or type(names) ~= "table" then return nil end
	local ok, mon = pcall(read, address)
	if not ok or type(mon) ~= "table" or mon.species == nil then return nil end
	local name = names[mon.species]
	if type(name) ~= "string" or name == "" then return nil end
	return name
end

local function speciesField(side, s)
	if side.name ~= "player" or s.maxhp <= 0 then return "" end
	if side.species[s.slot] == nil then side.species[s.slot] = speciesAt(side.base() + s.slot * SLOT_SIZE) end
	local name = side.species[s.slot]
	if name == nil then return "" end
	return ',"species":"' .. (name:gsub('[%c"\\]', '')) .. '"'
end

local function write(line)
	if not writing() then return end
	if file == nil then
		local problem
		file, problem = io.open(OUT_DIR .. "/battle-hp.jsonl", "a")
		if file == nil then
			fileStatus = "NOT WRITING: cannot open battle-hp.jsonl (" .. tostring(problem) .. ")"
			return
		end
	end
	file:write(line .. "\n")
	file:flush()
end

local function show()
	buffer:clear()
	buffer:print("Files: " .. fileStatus .. "\n")
	buffer:print(string.format("Opponent's party at 0x%08X (frame %d)\n", battleHp.enemyParty, frame))
	local any = false
	for _, s in ipairs(sides[1].slots) do
		if s.maxhp > 0 and s.level > 0 then
			buffer:print(string.format("  slot %d: Lv %d, bar %d/%d px\n", s.slot + 1, s.level, pixels(s.hp, s.maxhp), BAR))
			any = true
		end
	end
	if not any then buffer:print("  (no opponent: not in a battle yet)\n") end
	buffer:print("Your party\n")
	for _, s in ipairs(sides[2].slots) do
		if s.maxhp > 0 and s.level > 0 then
			buffer:print(string.format("  slot %d: %s Lv %d, %d/%d HP\n", s.slot + 1, sides[2].species[s.slot] or "?",
				s.level, s.hp, s.maxhp))
		end
	end
end

local function readSide(side)
	local slots, changed = {}, false
	local base = side.base()
	for slot = 0, 5 do
		local level, hp, maxhp = readSlotAt(base, slot)
		slots[#slots + 1] = {slot = slot, level = level, hp = hp, maxhp = maxhp}
		local before = side.last[slot]
		if before == nil or before.level ~= level or before.maxhp ~= maxhp then changed = true end
	end
	return slots, changed
end

local function onFrame()
	frame = frame + 1
	local redraw = false
	for _, side in ipairs(sides) do
		local slots, partyChanged = readSide(side)
		if partyChanged then
			side.species = {}
			local parts = {}
			for _, s in ipairs(slots) do
				parts[#parts + 1] = string.format('{"slot":%d,"level":%d,"hp":%d,"maxhp":%d,"px":%d%s}',
					s.slot, s.level, s.hp, s.maxhp, pixels(s.hp, s.maxhp), speciesField(side, s))
			end
			write(string.format('{"type":"party","side":"%s","frame":%d,"slots":[%s]}', side.name, frame,
				table.concat(parts, ",")))
			redraw = true
		else
			for _, s in ipairs(slots) do
				if side.last[s.slot].hp ~= s.hp then
					write(string.format('{"type":"hp","side":"%s","frame":%d,"slot":%d,"level":%d,"hp":%d,"maxhp":%d,"px":%d%s}',
						side.name, frame, s.slot, s.level, s.hp, s.maxhp, pixels(s.hp, s.maxhp), speciesField(side, s)))
					redraw = true
				end
			end
		end
		for _, s in ipairs(slots) do side.last[s.slot] = s end
		side.slots = slots
	end
	if redraw then show() end
	if frame % 60 == 0 and writing() then
		local alive = io.open(OUT_DIR .. "/battle-hp-alive.txt", "w")
		if alive ~= nil then
			alive:write(tostring(frame) .. "\n")
			alive:close()
		end
		checkExportRequest()
	end
end

-- The exporter's text for one of its buffers: its functions print into whatever they are given.
local function collect(fill)
	local parts = {}
	local fake = {}
	function fake:print(text) parts[#parts + 1] = text end
	function fake:clear() parts = {} end
	setmetatable(fake, {__index = function() return function() end end})
	fill(fake)
	return table.concat(parts)
end

local function writeFile(name, text)
	local handle, problem = io.open(OUT_DIR .. "/" .. name, "w")
	if handle == nil then return "cannot write " .. name .. " (" .. tostring(problem) .. ")" end
	handle:write(text)
	handle:close()
	return nil
end

-- box.txt, encounters.txt and hidden_powers.txt from the exporter's functions; nil, or what went wrong.
-- The functions are globals of the exporter's script, looked up by name (_ENV[name] is the global name).
local function exportToFiles()
	if not writing() then return fileStatus end
	local box, encounters, hidden = _ENV[EXPORT_BOX], _ENV[EXPORT_ENCOUNTERS], _ENV[EXPORT_HIDDEN_POWERS]
	if type(box) ~= "function" or type(encounters) ~= "function" or type(hidden) ~= "function" then
		return "the exporter is not loaded in mGBA (no function " .. EXPORT_BOX .. ", " .. EXPORT_ENCOUNTERS
			.. " or " .. EXPORT_HIDDEN_POWERS .. ")"
	end
	local ok, texts = pcall(function()
		return {collect(box), collect(encounters), collect(hidden)}
	end)
	if not ok then return "the exporter failed: " .. tostring(texts) end
	local old = io.open(OUT_DIR .. "/box.txt", "r")
	if old ~= nil then
		local text = old:read("a")
		old:close()
		writeFile("box-previous.txt", text)
	end
	return writeFile("box.txt", texts[1]) or writeFile("encounters.txt", texts[2])
		or writeFile("hidden_powers.txt", texts[3])
end

function exportFiles()
	local problem = exportToFiles()
	console:log(problem or ("exported box.txt, encounters.txt and hidden_powers.txt to " .. OUT_DIR))
end

-- A request from the fight app: export-request.txt holds a token, export-done.txt answers it.
checkExportRequest = function()
	local request = io.open(OUT_DIR .. "/export-request.txt", "r")
	if request == nil then return end
	local token = request:read("l") or ""
	request:close()
	if token == battleHp.lastToken then return end
	battleHp.lastToken = token
	local problem = exportToFiles()
	writeFile("export-done.txt", token .. "\n" .. (problem or "ok") .. "\n")
	if os ~= nil and os.remove ~= nil then os.remove(OUT_DIR .. "/export-request.txt") end
end

-- Addresses of a party Pokemon with this level and max HP (the HP itself is not shown).
function findEnemy(level, maxhp)
	local found = 0
	for address = WORK_RAM_FROM, WORK_RAM_TO - SLOT_SIZE, 4 do
		if emu:read8(address + LEVEL_AT) == level and emu:read16(address + MAX_HP_AT) == maxhp
			and emu:read16(address + HP_AT) <= maxhp then
			console:log(string.format("candidate: 0x%08X", address))
			found = found + 1
		end
	end
	console:log(string.format("%d candidate(s); setEnemy(address) with the one of the opponent's first Pokemon", found))
end

function setEnemy(address)
	battleHp.enemyParty = address
	sides[1].last = {}
	console:log(string.format("reading the opponent's party at 0x%08X", address))
end

battleHp.callback = callbacks:add("frame", onFrame)
buffer:clear()
buffer:print("Files: " .. fileStatus .. "\n")
buffer:print("Waiting for the first frame...\n")
