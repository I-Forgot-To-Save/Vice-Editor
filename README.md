# Vice Save Editor — GTA VI v0.77 (research preview)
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

**Save slots** and **Import summary** show companion identity and header checks for each slot. The whole-save and selected-slot export confirmations list the affected slots, staged blocks, and companion status.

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
- **Trophies…** has an **Achievement records** tab: tick or untick any of the save's 54 achievement records (completing one clears its tracker the way the game does). **Mark all complete…** previews the count and stages all remaining achievement flags as one undoable change. Review or undo the edit before exporting.
- **Character → Character condition** has **Lucia**, **Jason** and **Both** tabs. Edit any fields and press **Apply changes**; **Max all** sets normal maximums and **Push past max…** raises health and armour to 1,000 and every pocket item that character carries to 999. The **Both** tab edits the relationship score (0–100) and level (0–3).
- **Character condition** stages experimental Strength, Cardio, and Focus edits in both the physique and stats records.
- **Completion** has separate gym membership and meditation actions for the selected slot.
- **Export → Back up source before exporting** keeps a verified copy of the source in Vice’s local application data. Folder inputs are backed up as the ZIP captured on open.

### Wardrobe

- Switch between **Lucia** and **Jason** at the top. **Wearing now** shows the active outfit and other equipped items.
- Outfits are named from their clothing; **Rename…** stores your own name in `Vice Outfits/outfit_names.json` beside the editor (change the file under **More › Outfit names file…**). Nothing is written to the save for names.
- **Quick equip** searches named garments for the selected character; double-click or press **Equip ▸**. Each piece in the outfit has an **Unequip** button. Double-click a piece, pick a replacement, then **Replace selected**.
- **Wear this outfit**, **Swap with…**, **Copy over…**, **Save outfit…** and **Load outfit…** work on the selected slot. Kits, equipped-record donors and label import are under **More**.

| Page | What you can do |
|---|---|
| Overview | Balances, time played, save time; **Fill up (within limits)…** tops up wallets, bank (current capacity), existing ammo and carried consumables (Adrenaline 3, Cigarettes 40, Macizo Cigar 3, Zombix 5 — the game's pocket limits) in one step; **Max consumables…** does just those; Review changes |
| Money & banking | Checking, Family Savings and per-character wallets, bounded by money-box capacity; statistics and ledger copies kept in sync |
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
cards (unlocks, collections, collectibles, weapons) with one-click **Max**. Below them: quick cheats
(refill ammo, max money, **max consumables**, remove map fog, unlock cheats, collections, collectibles),
**Fill up everything…** and **Review changes…**.

Outfits and cars can still be shared as text: `VICEOUTFIT1:` codes on the Wardrobe page (**More**) and
`VICECAR1:` codes on the Vehicles page.

### Save slots
![Save slots](docs/screenshots/save_slots.png)
All slots in the file side by side (character, in-game time, bank, cash, real save time, staged edits, companion
checks). Copy, swap or duplicate slots, keep a slot library, and validate each slot's wrapper.

### Money & banking
![Money](docs/screenshots/money.png)
Each wallet, bank checking and family savings with its real limit; type an amount and **Set**, or **Max**. Statistics
and the bank history are kept consistent. **Safehouse stash…** sets the cash in the safehouse stash (up to 20,000).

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
saved outfits from another slot, importing a wardrobe and loading the game's outfit kits, plus two experimental
actions: **Unlock all clothing** (every garment the game is known to write for each character) and **Wear the vest**
(puts on the vest you own so its armour shows without a wardrobe visit).

### Character condition
![Character condition](docs/screenshots/condition.png)
Health, armour, strength / cardio / focus (strength also sets the matching muscle mass), capacities and the couple's
relationship, per character or **Both**; **Max all** and **Push past max**. Also clean dirt, sweat, blood and decals.

### Vehicles
![Vehicles](docs/screenshots/vehicles.png)
Every owned vehicle with its location and plate. Change plates (laid out like the game's, 3 + emblem + 3), modify
parts, swap the model, move it to another garage, clear repair bills and impounds, and copy / paste a car as a
`VICECAR1:` code. **Discover vehicles** (experimental) fills the vehicle compendium to 100% or with every base model;
the page counters and the checklist percentage move with it.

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
The 100% checklist with each requirement's progress and weight, plus activity tools:
**Shooting ranges…** (gold any of the 42 courses; every medal counter is recounted), gym memberships,
meditation spots, phone photos and the radio (including the hidden station). **Trophies…** lists all 55 story
trophies with your progress and sets the save progress behind the 14 the save can hold (PlayStation awards the
trophy itself). **Missed events** (experimental) re-offers the Chapter 3 1010 x Grotti Collab.

## What's new
### v0.77
- **Cleaner layout**: the toolbar is one row (Save and Export on the right); the page title, file details and
  "unexported changes" share one line under it, with the page name as a large title. Name a save by typing in the
  slot box (the separate name box is gone); "Write to multiple slots…" stays on Save slots.
  The window's minimum width now fits the toolbar (about 1280), so buttons never overlap.
- **Sidebar**: tighter rows so more fits; Every record moved into Character (no one-item Inventory section);
  Progress starts with Missions, Challenges, Completion.
- **Completion**: Mark all complete… first, activity buttons grouped under "Finish activities".
- Tables right-align ≈ and − amounts; the missions Bits column shows only with advanced tools.

### v0.76
- **Bank history: Add entry…** pick a label, type an amount (+ in, − out, e.g. 5000, -250, 20k). It becomes the
  newest entry; your account moves by that amount and the entry shows the new balance. Checking keeps the game's
  100-entry limit (the oldest drops off). Savings stays within the game's $500,000 cap.
- **Checking up to $2,147,483,647** (the game's 32-bit money limit, less your largest wallet because the game also
  stores cash + checking together). Above the normal boxes the editor adds $1,500,000 cash rows, the layout the game
  kept in a garlicsaves-edited save. Overview and Money Max use it; bank history entries can go that high too.
- **Money does the math for you**: every money edit (Overview, Money page, bank history add / change amount)
  works out its limit from the rest of the save and caps itself there instead of failing: checking stops at
  2,147,483,647 less your largest wallet, a wallet at 2,147,483,647 less checking (the game's cash + checking total is
  one 32-bit value), savings at its normal limit. The status bar says what was capped and why.
- Money, DaCity Coin and item amount boxes accept $20,000, 20 000, 20k, 1.5m and 20000.00; an empty box says
  "Type an amount first" instead of "Type a whole number".

### v0.75
- **Raw save data editor, labelled**: field names from the GTA VI community hash database (613, each checked
  against the save's own hash; uncertain ones end with "?"), and a **Means** column that reads ids as items,
  missions, labels, texts or names (1,058 of the ids in a typical save). Search also matches meanings.
- **Tables tab**: every list of records in a section (bank entries, contacts, missions, vehicles… 426 in a typical
  save) shows as a spreadsheet with named columns; click a cell, type, Set value (type kept).

## Known limitations
See KNOWN_ISSUES.md. Full history: CHANGELOG.md.
