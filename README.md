# Vice Save Editor — GTA VI v0.66 (research preview)
Created by iforgottosave. An unofficial, offline story-mode editor for GTA VI story saves (JSAV v3 and supported game-level ASAV).

**Before you start:** this is a research preview. No feature is guaranteed to work on a console. Keep the original
save, change one thing at a time on a save you can lose, and test it in game before relying on it. Features marked
*experimental* add new records to the save.

## Quick start
1. Install Python 3.10+ and run `start.bat` (Windows), or `python -m pip install -r requirements.txt` then `python app.py`. `start.bat` opens no console window; you can also double-click `Vice Save Editor.pyw`. If the editor does not appear, open a command prompt in this folder and run `python app.py` to see the error.
2. Click **Saves ▾**, choose your default saves folder, expand a save and double-click a slot (or use **Import into current slot** / **Copy current slot here…** to move slots between saves). Or use **Open save…** for a decrypted ZIP, a loose JSAV/ASAV story file such as `SARC0000` or `memory.dat`, or a standalone SLAYER1 `chives.dat` with verified story data. Use **Open folder…** for an extracted save. Choose the manual save or autosave in the top bar. **Overview → Import summary…** lists editable snapshots and companion files.
3. Edit on the task pages, staging each change, then check **Review changes…** on the Overview.
4. Export:
   - **Selected slot ZIP for re-encryption…** writes the selected slot and its companion files as a ZIP for a compatible re-encryption tool.
   - **Whole decrypted ZIP…** or **Whole decrypted folder…** exports all slots and companion files.
   - **Selected slot ZIP with rebuilt ASAV…** and **Whole ZIP with rebuilt ASAV…** write game-level ASAV story files and synchronized companions.
   - **Raw save file (JSAV)…** writes just the selected snapshot.

   **Export** writes a new file or folder. **Save** (Ctrl+S) validates and replaces the opened ZIP or loose JSAV/ASAV, creating a verified original in the adjacent **Vice Backups** folder. Saving reloads the file and starts a new Undo history.

**Overview → Quick cheats** refills existing ammo, maxes editable balances within current capacity, and reveals map fog. **Completion boost** stages known collection entries, eligible story challenges, and achievement flags. Find all collectibles stages supported tracker records. Collectible rewards and inventory changes remain separate. These edits have no verified PlayStation trophy-unlock behavior.

**Save to new slot…** creates a full decrypted ZIP copy with the selected manual save and its staged edits in an unused slot. Choose a destination slot that is also empty on the console if your export omitted some saves. The editor retargets the new folder, chives metadata, and the SFO save-directory field. The source entries are preserved. The resulting archive can be reopened in Vice, but re-encryption and console loading of a newly created slot are unverified. If a service requires its own destination metadata, use the game-created placeholder workflow below.

To duplicate into a manual slot from a separate export, first create that placeholder in GTA VI. In **Save slots**, select your source and click **Duplicate to another ZIP…**. Choose the decrypted ZIP containing the placeholder and select a different manual slot number. Vice writes a new single-slot ZIP for re-encryption with the source snapshot’s staged edits and the destination’s companion files.

Vice verifies supported ASAV inputs before opening them and verifies rebuilt headers, lengths, integrity tags, and JSAV read-back before publishing an export. When an edited slot has a `chives.dat`, Vice rebuilds it alongside the story. A decoded slot without a template can still be saved as JSAV. PS5 container encryption is a separate step before console transfer.

**Save slots** and **Import summary** show companion identity and header checks for each slot. **Validate save slots** checks the original wrapper integrity and story match. The whole-save and selected-slot export confirmations list the affected slots, staged blocks, and companion status.

### Moving saves to and from the PS5

- Vice edits decrypted saves. Decrypt and re-encrypt them with a PS5 save service such as GarlicSaves (and move them
  with GarlicTransfer), both by Earth Onions. The ASAV/JSAV encryption work is alfizari's. See CREDITS.md.
- **When re-encrypting, the New Account ID must be exactly the Previous Account ID the service shows** (unless you
  are moving the save to another PSN account). A different ID makes every file, even untouched ones, fail to load.
- Delete the GTA VI save on the PS5 before copying the new one over; an existing save may not be overwritten.
- Test one change at a time on a save you can lose. An untouched control slot tells you whether a problem comes from
  an edit or from the transfer.

### Vehicle and money controls

In **Vehicles** and **Scooter Bros**, filter replacement models by class and search by display name, internal model name, or hex hash (with or without `0x`). Select a match from the dropdown if a name matches more than one model. **Move to space**, **Copy share code** and **Insert from code…** (experimental) move a car between the spaces the game uses (0, 1, 2, 13), copy a car as a `VICECAR1:` text code, and add a shared car to one of your storages. **Money & banking** shows one card per balance, including DaCity Coin, with **Max** and **Set**.

DaCity Coin can be set on its Money & banking card or on the Overview. For experimental balances above the normal limits, enable **Allow values above normal edit limits** in Overview, then use **Max** or type an amount on the card. The game may cut money back to its limits when it loads.

### Build a native app

Run `python build.py` in the source or extracted release folder with Python 3.10 or newer. On Windows you can also run `py -3 build.py`, and on macOS or Linux use `python3 build.py`. The builder uses a temporary Python environment and downloads PyQt6 and PyInstaller on each build. In the source tree it runs the release builder first.

The result goes into a new platform and architecture folder under `build-output`. Windows and Linux produce a single executable. macOS produces a `ViceSaveEditor.app` bundle. Run the builder on each target OS. The macOS app is built for local use without Developer ID signing or notarization.

### Completion and character condition

- **Progress → Completion** shows 35 checklist requirements, the percentage saved by the game, and the weighted percentage calculated from the checklist. Approximate counts derived from a saved percentage have an `≈` marker. Editable checklist values update recorded progress, which the game may recalculate. The challenge action also updates matching challenge flags when the saved counters agree.
- **Trophy trackers…** shows achievement-related records. **Edit achievement flag…** stages a single story-save completion flag by ID and clears its tracker the way the game does. **Mark all complete…** previews the count and stages all remaining achievement flags as one undoable change. Review or undo the edit before exporting. The effect on PlayStation trophy awards is unverified.
- **Character → Character condition** has **Lucia**, **Jason** and **Both** tabs. Edit any fields and press **Apply changes**; **Max all** sets normal maximums and **Push past max…** (experimental) raises health and armour to 1,000 and every pocket item that character carries to 999. The **Both** tab edits the relationship score (0–100) and level (0–3).
- **Overview → Validate save slots…** checks local read-back, reports staged changes and inventory usage, and flags mismatched capacity copies.
- **Character condition** stages experimental Strength, Cardio, and Focus edits in both the physique and stats records.
- **Completion** has separate gym membership and meditation actions for the selected slot.
- **Completion → Basketball hoop report…** compares each hoop’s found and scored flags with the world tracker and saved totals. Enable **Experimental basketball edits** to stage one hoop and its related counters. The bulk collectible action skips hoops because scoring uses separate records.
- **Completion → Robbery and fencing report…** shows robbery flags by location alongside the saved vault and fencing checklist values.
- **Export → Back up source before exporting** keeps a verified copy of the source in Vice’s local application data. Folder inputs are backed up as the ZIP captured on open.

### Wardrobe

- Switch between **Lucia** and **Jason** at the top. **Wearing now** shows the active outfit and other equipped items.
- Outfits are named from their clothing; **Rename…** stores your own name in `Vice Outfits/outfit_names.json` beside the editor (change the file under **More › Outfit names file…**). Nothing is written to the save for names.
- **Quick equip** searches named garments for the selected character; double-click or press **Equip ▸**. Each piece in the outfit has an **Unequip** button. Double-click a piece, pick a replacement, then **Replace selected**.
- **Wear this outfit**, **Swap with…**, **Copy over…**, **Save outfit…** and **Load outfit…** work on the selected slot. Kits, equipped-record donors and label import are under **More**.

| Page | What you can do |
|---|---|
| Overview | Balances, time played, save time; **Fill up (within limits)…** tops up wallets, bank (current capacity), existing ammo and carried consumables (Adrenaline 3, Cigarettes 40, Macizo Cigar 3, Zombix 5 — the game's pocket limits) in one step; **Max consumables…** does just those; Review changes |
| Money & banking | Checking, Family Savings and per-character wallets, bounded by money-box capacity; statistics and ledger copies kept in sync; optional capacity boxes up to 2,000,000 (experimental) |
| Ammunition | Edit or refill existing ammo; add a missing type (experimental) |
| World & location | Position (copy from another snapshot, bookmarks), in-game clock (all three copies) |
| Vehicles | Stored vehicles by model name; licence plates (CRC-safe edits); change a car into another road vehicle (experimental); swap modifications (spoiler, rims, paint, seats…) for other options from the game's own lists (experimental) |
| Weapons | Every weapon with its parts (barrel, muzzle, stock, sight, finish, wood tone…); swap a part for another part the game's weapon data lists for that weapon; **add any of 63 weapons** (guns, melee, thrown) to Lucia, Jason or both; **unlock named variants** (121, e.g. Neon Sunset Type 9, San4San K17) (experimental) |
| Pocket & tools | Safehouse storage (64 foods and drinks) and 72 pocket items (drugs, cigarettes, jewellery, cards, data, snacks…) and 23 tools (lockpick, bolt cutters, jammers, lures, parachute…) with each character's amount and the game's stack limit: give to Lucia, Jason or both (experimental) |
| Player model | Switch between Lucia and Jason; **experimental test field** that writes another ped personality (295 from the game data: people, 11 gangs, law and military, animals, unnamed ones) or any id into the player slot |
| Unlocks & cheats | 118 named unlocks (cheats, story activities, races, arcade, drone-race payments) and 8 garages: unlock or lock (experimental) |
| Collections | 1,010 animals, fish, vehicles, weapons and equipment from the game's collection lists: mark as found (experimental) |
| Statistics | Searchable statistics table; raw value edits (experimental) |
| Inventory | Every inventory record with its **in-game name** (e.g. Klose K17, Sprunk Soda, Fishing Rod) where the game has one, internal item/slot names ("(inferred)" where only the hash and context match) and section labels |
| Research tools, Save comparison | Audits, forensics, cross-save comparison, mapping reports |
| Game data | Browse and export hash names for save sections, fields and inventory slots |

**Research tools → Saved script state…** lists script blocks in the selected slot. Choose a reference slot to compare block bytes and mission tracker flags.

Command line: `python vice_cli.py --help` (info, money, ammo, vehicles, fillup, stats, diff, purchases).

## Tour

Every screenshot below is the editor running on a real decrypted save. Changes stay in memory (and can be undone)
until you **Save** or **Export**; nothing touches your files before that.

### Top bar
![Search](docs/screenshots/search.png)
- **Open save… / Open folder… / Saves ▾** – open a decrypted ZIP, folder or story file, or pick one from your saves
  library.
- **Slot dropdown + "Name this save…"** – switch between the manual saves and the autosave in the file. Type a name in
  the box next to it (or over the dropdown text) and press Enter to label the slot, e.g. "Before the heist".
- **Search (🔍 or Ctrl+K)** – finds pages *and everything in the open save*, grouped in folders: ammo per character,
  weapons, cars, outfits and every clothing item, unlocks and cheats, collections, collectibles, challenges, stats,
  completion rows and more. Pick a result to jump straight to that row. Words can match the folder too
  ("collectibles card").
- **Undo / Redo**, **Save** (replaces the opened save after making a verified backup) and **Export** (always a new file).

### Saves library
![Saves panel](docs/screenshots/saves_panel.png)
Every decrypted save in your saves folder, each opening to its slots with who you play, the date, money and hours
played. Name a slot without opening it (select it, type in **Name the selected slot…**, Enter); the filter finds your
names. **Import into current slot** and **Copy current slot here…** move whole slots between saves.

### Overview
![Overview](docs/screenshots/overview.png)
The most common edits on one page: cash and bank cards with **Max**, who you play as, the in-game date, and progress
cards (unlocks, collections, collectibles, weapons) with one-click **Max**. Below them: presets, quick cheats
(refill ammo, max money, **max consumables**, remove map fog, unlock cheats, collections, collectibles),
**Fill up everything…**, **Review changes…** and **Validate save slots…**.

### Presets and share codes
![Presets](docs/screenshots/presets.png)
- **Apply preset…** runs a bundle of edits (Payday, Clean slate, 100% progress…) on this slot, or on **All slots**.
- **Make preset…** – tick steps (money, ammo, consumables, cheats, map, challenges, cleanup, shooting ranges…) and
  amounts (set an account, safehouse stash), name it, and it appears under ★ in the list.
- **Copy code** turns any preset into a short `VICEPRESET1:` text code to share; **Paste code…** applies or keeps a
  code from someone else. Codes hold only steps and numbers, never save data, and only known steps are accepted.
- The same **Paste code…** box takes outfit codes (`VICEOUTFIT1:`) and car codes (`VICECAR1:`).

### Save slots
![Save slots](docs/screenshots/save_slots.png)
All slots in the file side by side (character, in-game time, bank, cash, real save time, staged edits, companion
checks). Copy, swap or duplicate slots, keep a slot library, and validate each slot's wrapper.

### Money & banking
![Money](docs/screenshots/money.png)
Each wallet, bank checking and family savings with its real limit; type an amount and **Set**, or **Max**. Statistics
and the bank history are kept consistent. **Safehouse stash…** sets the cash in the safehouse stash (up to 20,000).
*Big bank* (experimental) can go far above the normal limits.

### Pocket & tools
![Pocket and tools](docs/screenshots/pocket.png)
What each character carries (pocket items, tools) and the safehouse storage, with the game's own stack limits. Change
amounts or add items, filtered by category.

### Ammunition
![Ammunition](docs/screenshots/ammo.png)
Every ammo type per character with its full-load cap: edit a cell, **Refill all**, or add every ammo type.

### Weapons
![Weapons](docs/screenshots/weapons.png)
Each character's weapons with their variants, parts and finishes. Add weapons, unlock variants and swap parts.

### Player model
![Player model](docs/screenshots/player_model.png)
Load in as a different character model (experimental), picked from a searchable list of the game's models.

### Wardrobe
![Wardrobe](docs/screenshots/wardrobe.png)
Both characters' 31 saved outfits and the one being worn. Search every clothing item, equip or remove pieces, wear an
outfit, rename, swap or copy outfits, save/load outfit files, and copy an outfit as a share code. **More** holds copying
saved outfits from another slot, importing a wardrobe and loading the game's outfit kits.

### Character condition
![Character condition](docs/screenshots/condition.png)
Health, armour, strength / cardio / focus (strength also sets the matching muscle mass), capacities and the couple's
relationship, per character or **Both**; **Max all** and **Push past max**. Also clean dirt, sweat, blood and decals.

### Vehicles
![Vehicles](docs/screenshots/vehicles.png)
Every owned vehicle with its location and plate. Change plates (laid out like the game's, 3 + emblem + 3), modify
parts, swap the model, move it to another garage, clear repair bills and impounds, and copy / paste a car as a
`VICECAR1:` code.

### Scooter Bros
![Scooter Bros](docs/screenshots/scooter_bros.png)
Every vehicle grouped by where it is parked or stored, so you can find any car quickly.

### Location & time
![Location and time](docs/screenshots/location.png)
Where you load in (with bookmarks and copying a position from another slot), the in-game date and time, the season
(weather pattern), Skydive / HALO launch, and world resets (heat, gang retaliation, store alarms, business cooldowns).

### Unlocks & cheats
![Unlocks and cheats](docs/screenshots/unlocks.png)
All unlockable content and the 61 cheats, by category, with their state; unlock one, a category or everything.

### Collections
![Collections](docs/screenshots/collections.png)
The game's discovery collections (vehicles, weapons, animals, places…), entry by entry, found or not.

### Collectibles
![Collectibles](docs/screenshots/collectibles.png)
Every collectible (trading cards, and more) with when it was found and where it is on the map; mark one, a category or
all of them found.

### Stats
![Stats](docs/screenshots/stats.png)
All 23,760 statistics in the save, with the game's own names where known, grouped like the in-game stats screen;
filter and edit any value.

### Challenges
![Challenges](docs/screenshots/challenges.png)
The 80 story challenges by group (Combat, Criminal, Exploration, Fitness, High Roller, Sports, Survivalist, Vehicle);
complete any of them, with their trackers kept consistent.

### Completion
![Completion](docs/screenshots/completion.png)
The 100% checklist with each requirement's progress and weight, plus activity tools: trophy trackers, achievement
flags, **Shooting ranges…** (gold any of the 42 courses; every medal counter is recounted), gym memberships,
meditation spots, phone photos and the radio (including the hidden station).

## What's new
### v0.66
- **README tour**: screenshots of every page with what each one does (docs/screenshots, shipped with the release).
- Credits: Earth Onions (GarlicSaves, GarlicTransfer) and alfizari (ASAV/JSAV decryption and encryption).
- **Shareable presets** (Overview › Presets): Make preset… picks steps (money, ammo, consumables, cheats, map,
  challenges, cleanup, shooting ranges…) plus amounts (set an account, stash) and keeps it in ★ My presets.
  Copy code turns any preset into a short VICEPRESET1: text code; Paste code… applies or keeps a code someone sent.
  Codes hold only steps and numbers, never save data, and only known steps with valid values are accepted.
  "All slots" applies a preset to every slot of the opened save (each slot keeps its own undo).
- **Outfit codes** (Wardrobe › More): Copy outfit code / Paste a code… puts a shared outfit (VICEOUTFIT1:) into an
  empty outfit slot. Vehicle codes (VICECAR1:) can be pasted in the same box.
- **Search everything** (the search button / Ctrl+K): besides pages, it now finds what is in the open slot, in folders:
  money, pocket/tools/storage items, ammunition (per character), weapons, vehicles, outfits, every clothing item,
  unlocks and cheats, collections, collectibles, challenges, completion rows, shooting-range courses, condition
  fields and on-screen stats. Pick a result to open its page on that row (or with its name in the page filter).
- **Saves ▾ list**: name a slot without opening it (select it, type in "Name the selected slot…", Enter); the filter
  now finds your slot names (and slot summaries) and opens the matching save with only those slots shown.
- **No console**: double-clicking app.py no longer leaves a console window (the editor hides a console opened just
  for it); "Vice Save Editor.pyw" is a console-free launcher too.
- **Safehouse stash** (Money › Safehouse stash…): set the cash in the safehouse stash, up to its 20,000 limit. Only
  a stash that already holds cash is changed (put some in, in game, first). Box F03AF3B9 under property_storage.
- Big bank tooltip and KNOWN_ISSUES now carry Save Garage's caution (only a box's first row is spent; many rows stutter).
- **Strength fix**: changing the strength level now also sets muscle mass to match (4 per level: level 3 -> 12, top
  -> 16), as every game-written save has it. Before, mass stayed 0 and contradicted the level (found via Neon Tide 0.5.16).
- **No console left open**: start.bat now starts the editor without a console window and closes at once.
- **Name your saves**: type in the "Name this save…" box beside the slot dropdown (Enter or clicking away saves it;
  clear it to remove the name), or type over the dropdown's text, or right-click a slot in Saves ▾ › Name this slot…. Names show in the dropdown, the Saves ▾ list (bold)
  and on the Save slots page ("Before the heist — Manual save · SARC0003"). A name follows the slot and the
  moment the game saved it, so it survives renaming or re-exporting the ZIP. Stored in Vice Names\save_names.json.
- **Money safety fix**: statistic 274 holds a character's cash + checking. In extended mode each could be set up to
  2,147,483,647, which pushed 274 past the 32-bit limit (up to 4,294,967,294 on the sample). Such edits are now refused
  with a clear message and nothing is staged. Found by auditing against Save Garage 1.37's money write rules.
- **Max consumables** (Overview › Quick cheats; also part of Fill up): raises carried Adrenaline, Cigarettes, Macizo
  Cigar and Zombix to the most a character carries (game pocket limits 3/40/3/5). Existing records only; amounts
  already above the limit are left alone.
- **Shooting ranges, course by course** (Completion › Shooting ranges…): gold chosen courses; bronze/silver/gold/
  total counters per range, location, tier and overall are recounted (rule matches a game-played save exactly).
  The "Shooting range gold medals" checklist row and "Apply realistic completion stats" now gold the 42 courses
  instead of only setting the counter to 42 (which left every course at no medal).
- **Plates** laid out like the game's (3 characters, 2 blanks under the state emblem, 3 characters: 704 of 941
  plates in unedited saves): typing ABC123 or ABC 123 writes ABC  123, so no letter hides under the emblem.
- **Copy saved outfits from another slot** (Outfits, experimental): fills this slot's empty outfit slots with the
  other slot's outfits for both characters; duplicates and the worn outfit are left alone. Game clothing ids only.
- Radio: the hidden station is named (The Vault Radio, from the refreshed GTA VI hash DB radio catalogue).
- Hash DB names refreshed (2026-11-30 tables; +1 stat name). Script globals (C5C89169) still have no public names:
  1 coincidental hit in 2.42M community names.

### v0.65
- **Weapons**: parts without an in-game name can now be swapped too (labelled from their internal name); on the sample
  save the number of changeable parts went from 107 to 288 of 457.
- Character condition **Both** tab: relationship score (0-100) and level (0-3) are editable; Max all on Both maxes them.
- Fixed: redrawing the Character condition form or the money cards opened dozens of stray windows.
- Money & banking: the advanced option checkboxes are hidden (defaults kept: bank history stays consistent).
- Vehicle spaces limited to the ones the game uses (0, 1, 2, 13; the game gives them no names).
- **Saves panel** (toolbar › Saves ▾): choose your default saves folder once. Every decrypted save in it and its
  subfolders is listed, newest first: ZIPs and folders whose sdimg_* folders hold slot files (loose slot folders
  count too; only those folders are loaded, never the whole folder). Encrypted saves (sdimg_* files, or "enc" in the
  name) are skipped. Expand a save for its slots: each shows its PS5 subtitle (e.g. "Cooties") at once, then who
  you play as, in-game date, bank, cash and hours played (read in the background, about 50 ms per slot).
  - **Open** (double-click) opens that save on that slot.
  - **Import into current slot** copies a slot from another save into the slot you have open (staged, undoable).
  - **Copy current slot here…** writes a NEW copy of another save with one slot replaced by yours.
- Fixed: opening a folder that holds slot folders next to other files (e.g. Downloads) tried to load everything and
  stopped at the 256 MiB limit; only the sdimg_* slot folders are read now.
- **Faster**: opening a 16-slot ZIP and showing the Overview takes about 1.2 s instead of 3.6 s (a byte-level save check
  replaces a slow deep comparison; time played is read directly; the theme is applied once); Game data opens in a
  fraction of a second instead of 2.5 s.
- Money cards reflow to 3, 2 or 1 per row with the window width.
- Fixed: a vehicle-space lookup that never matched hex labels; a stray accent line on the Overview; the Unlocks page
  notice described the old unlock method.
- README: new "Moving saves to and from the PS5" tips (account ID, delete the old save first).
- **App icon** now shows on the taskbar and in every window (Windows app ID set at start-up).
- **Search palette** (Ctrl+K) closes when you click anywhere outside it.
- **Sidebar drop-downs**: Money, Pocket & tools, Weapons, Wardrobe and Vehicles have a ▸ button that lists what this
  save holds; click an entry to jump to it. Lists are read only when opened, so start-up is not slower.
- Page titles removed to give the tools more room (the breadcrumb at the top still names the page).
- **Money & banking** shows every balance as a card (bank checking, family savings, each wallet, DaCity Coin) with
  Max and Set on each.
- **Pocket & tools** grouped into categories (Health & boosts, Drugs & smokes, Valuables, Data & cards, Keepsakes (Zombix counts as healing);
  Break-in, Electronics, Fishing lures, Gear; Food, Drinks) with a chip per category.
- **Character condition**: Lucia | Jason | Both tabs, every field editable at once (Apply changes), plus **Max all** and
  **Push past max** (health / armour to 1,000 and every pocket item the character carries to 999; experimental).
- **Vehicles**: the special-version column names the car's preset (280 named presets, e.g. Firebug Dominator); move a
  car to another space; **Copy share code** packs a car (model, preset, parts, plate) into a text code and **Insert
  from code…** adds it to a storage as a new car (experimental, untested on a console).
- **Fix (likely corruption cause): Unlock all cheats / unlocks.** Each unlock block holds an id list and a
  same-length state list. Old versions appended ids to 6DF5D2CF without a state (and moved ids out of 7F587594),
  so the two lists no longer matched. That was the only structural fault found in a corrupt test save, and the only
  console copy with unequal lists was corrupt too. Unlocking now sets state bit 2 in place, the
  method Save Garage / EizoVoid tested on a PS5. Ids are never added or moved.
- Export safety net: side-by-side arrays that had equal lengths must still match, or the export is refused.
- **New Wardrobe page** (was Outfits): Lucia | Jason switch, a Wearing now card (active outfit + other equipped
  items), the 31 outfit slots with automatic names from their clothing (rename them; names are kept in a names file
  beside the editor, not in the save), the clothing in each outfit with an Unequip button per piece, and Quick equip:
  search 2,700+ named garments for that character and equip with a double-click. Wear this outfit, Swap with,
  Copy over, Save / Load outfit. Advanced tools (kits, equipped-record donors, labels) moved under More.
- Clothing names: 2,713 garment codes (joaat-verified, from Neon Tide's table) shown as readable names, e.g.
  "Denim pants · style 43, colour 5". The wording is built from the game's internal codes.
- 872 more joaat-verified names (weapon mods, wardrobe slots, vehicles, collectibles) found in Save Garage and Neon

### v0.64
- Removed the JSON editor tab. Research tools now lists saved script blocks and compares mission and activity flags between slots.
- Added verified hash names for clothing, save sections, fields, inventory slots, and robbery locations.
- Completion includes experimental single-hoop scoring and a read-only robbery and fencing report.
- Save validation identifies misconfigured `chives.dat` and `chives.json` companions by slot.
- Season now also sets the weather cycle the game pairs with that season (Spring/Autumn/Winter; 79/79 owner
  snapshots never mix them). Earlier versions changed only the season. Summer: cycle left as is (no game example).
- Presets: **Payday** (money to normal limits, carried ammo to each type's cap) and **Clean slate** (Fresh start +
  Ghost protocol). No experimental steps.
- Verify re-encryption return now also reports slots rebuilt at the wrong size (the "corrupt" cause) and save files
  the round trip changed that the editor never edits (Player, settings).

## Known limitations
See KNOWN_ISSUES.md. Full history: CHANGELOG.md.
