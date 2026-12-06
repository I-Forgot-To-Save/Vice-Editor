# Vice Save Editor — GTA VI v1.20 (research preview)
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

**Vehicles → Add vehicle by model…** searches vehicle templates in the opened save slots and stages a copy in the selected storage. New vehicles inserted this way or from a share code receive the `NEW1` plate when their payload has a plate field.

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
- **Focus mode (F11, or View / Share on a controller)** hides the header, tabs and side menu so only the page shows;
  **Show menus** brings them back. **Themes** has six looks (pause menu, phone, cartoon, poster, pixel, outline) and a
  **Text size** setting. A DualSense or Xbox controller moves around every page; the bar at the bottom shows its buttons.

### Saves library
![Saves panel](docs/screenshots/saves_panel.png)
Every decrypted save in your saves folder, each opening to its slots with who you play, the date, money and hours
played. Name a slot without opening it (select it, type in **Name the selected slot…**, Enter); the filter finds your
names. **Import into current slot** and **Copy current slot here…** move whole slots between saves.

### Overview
![Overview](docs/screenshots/overview.png)
Your last five saves open from the start screen. Then the most common edits on one page: cash and bank cards with **Max**, who you play as, the in-game date, and progress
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
Each wallet, bank checking and family savings as a big card with its real limit and a bar showing how full it is;
type an amount (or use **+1K / +10K / +100K**) and **Set**, or **Max**. Statistics
and the bank history are kept consistent. **Safehouse stash…** sets the cash in the safehouse stash (up to 20,000).

### Pocket & tools
![Pocket and tools](docs/screenshots/pocket.png)
Pick an item on the left; the panel shows how many Lucia and Jason carry and its stack limit. Change amounts or
give items, filtered by category; the safehouse storage is here too.

### Ammunition
![Ammunition](docs/screenshots/ammo.png)
Every ammo type per character with its full-load cap: edit a cell, **Refill all**, or add every ammo type.

### Weapons
![Weapons](docs/screenshots/weapons.png)
Pick a weapon on the left; the panel shows its parts, finishes and named variants. Swap parts, unlock variants, or add
weapons from the bar underneath.

### Player model
![Player model](docs/screenshots/player_model.png)
Shows who you play as now. **Play as** Lucia or Jason in one click, or load in as another of the game's models
(experimental; the panel warns when a model is not a playable lead).

### Wardrobe
![Wardrobe](docs/screenshots/wardrobe.png)
Both characters' 31 saved outfits and the one being worn, with the picked outfit in a panel in the middle. Search every clothing item, equip or remove pieces, wear an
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
Pick a vehicle on the left; the panel shows its plate, where it is stored and its fitted parts. Change plates (laid out like the game's, 3 + emblem + 3), modify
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
A banner counts what is unlocked. Pick one or more unlocks and cheats on the left (62 cheats, by category) and
unlock or lock them in the panel, or unlock everything the filter shows.

### Collections
![Collections](docs/screenshots/collections.png)
The game's discovery collections (vehicles, weapons, animals, places…), entry by entry, found or not.

### Collectibles
![Collectibles](docs/screenshots/collectibles.png)
Pick a collectible to see FOUND / NOT FOUND YET, when it was found and where it is on the map; mark one, a category or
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
### v1.20
- **Unlocks & cheats is now an unlocks screen.** A banner shows "40 / 127 UNLOCKED" with a progress bar. The list
  sits on the left; the panel shows the one you picked (category, name, UNLOCKED / LOCKED) or, when you pick several,
  "3 SELECTED" with how many of them are unlocked. Unlock / Lock selected sit right there (only the one that applies
  is enabled); Unlock everything shown and Unlock activity menus are at the bottom of the panel.
- Your picks stay picked after Unlock / Lock (they used to clear).

### v1.19
- **Recent saves on the start screen.** The last five saves you opened are listed under Open save… (newest first;
  files that are gone are skipped). Click one, or pick it with the controller, to open it through the usual ZIP picker.
  The list lives in this PC's settings only.
- **Bigger Overview numbers.** Cash, balances, unlocks, collections and the rest on the Overview cards use the same
  large display numbers as Money & banking.

### v1.18
- **The new screens fit every style.** Checked Vehicles, Weapons, Wardrobe, Pocket & tools, Missions and Money in the
  Cartoon, Poster, Pixel, Outline and Phone looks. Fixed a dark strip behind button groups inside the panels and a
  cut-off More button in Pixel; status chips, count boxes, quick-add buttons, the plate badge and progress bars now
  take each style's shape (rounded in Phone, outlined in Cartoon and Outline).

### Also since v0.93
- v1.17: Money & banking reads at a glance
- v1.16: Missions is now a mission screen
- v1.15: Player model is now a character-select screen
- v1.14: Collectibles is now a collectibles screen
- v1.13: Pocket & tools is now a pocket screen
- v1.12: Weapons is now an armoury screen
- v1.11: Wardrobe is now a wardrobe screen
- v1.10: Vehicles is now a garage screen
- v1.09: Focus mode: only the page
- v1.08: Five new style families, not just colours
- v1.07: Controller in the ZIP window
- v1.06: 27 more looks, 32 in all
- v1.05: Themes page
- v1.04: Opening a ZIP shows what is inside it first
- v1.03: Controller moves like a game menu now
- v1.02: Controller support
- v1.01: New look: Vice Menu
- v1.00: Take off items worn outside the outfit
- v0.99: Camo & finish
- v0.98: Game save spots
- v0.97: Lucia's story hair
- v0.96: Remove tracker
- v0.95: Fix: Raul won't call Lucia
- v0.94: Cheats before the ending

## Known limitations
See KNOWN_ISSUES.md. Full history: CHANGELOG.md.
