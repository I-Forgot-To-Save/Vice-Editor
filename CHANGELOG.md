# Changelog
## v1.48
- **Repair body (Character condition).** Strength edits from older editors (ours before v1.48 among them) could leave
  the body value out of step with strength and weight; the game keeps it, so the character stops gaining or losing
  muscle and fat. Is it ready? now warns about it, and Repair body writes 4 x strength + weight from the save's own
  levels. One of our older samples had it on both characters, in saves the game had written again since.
- **Edited saves are dated now.** The game's Continue loads the save with the newest time in its header. Exports kept
  the original save's time, so the game took an edited save as older than anything it had saved since, and the next
  autosave could pass it by (found by Save Garage, 1.52.0). An edited slot now gets the time of the export; an
  unedited one stays byte for byte.
- **More edits confirmed by players on a PS5** (Save Garage's tests, same method): shooting-range gold, Lucia's
  story hair, the 1010 x Grotti re-offer; Is it ready? no longer lists them as untested.
- **Call in with the phone (Vehicles).** Adds a car beside one parked in your garage (same model, next free space)
  that brings an aircraft or military vehicle when you call it with the phone; the app shows it under the car's name
  and your car stays as it is. This needs a record the game wrote for
  that vehicle, from this file or another decrypted save. Call it outside in an open area, and don't open the garage
  door where it's parked: it can clip and explode. Save Garage players confirmed it on a PS5 for helicopters, planes,
  military vehicles and tanks. Ours has the same shape; its preset and serial come from the road car.
- **17 more vehicles** the game has outside the collections, now in the model list and the game database: Wheelchair
  (marked "might crash game": one called this way crashed a player's game), Police Maverick, Dorado, Double-T,
  Vigero ZX Convertible, Marshall, Pulsebike, D7700, '95 Bison, two Ambulances, Bombora, Hemming, two inflatables,
  Spreader and Voyager.
- **Plates stick on more cars.** Some car records hold a fixed plate part (768 known from the game data). The game
  shows that part's plate and writes it back over any plate you set, which is why some plate edits did nothing in
  the game. Setting a plate now takes the part out, as Save Garage tested on a PS5 Pro (6 Dec 2026). Insert vehicle
  does the same, so an added car shows its NEW1 plate and can be renamed.
- **Strength edits no longer flatten the body.** The game keeps one body value, 4 x strength + weight, and never
  works it out again. Changing strength used to reset the weight part to 0 (always at the top level), which can leave
  a character unable to gain or lose muscle or fat (found by Save Garage, Dec 2026). The weight part is now kept.
- **Untested amounts count as untested.** Checking above $1,985,000 or savings above $2,000,000 (the most seen
  working on a PS5), and condition values past the normal maximum (Extended limits), now show in Is it ready? as
  not tried on a console.
- **Goals are as sure as their weakest step.** Ready to Play and 100% Push name their untested steps (Fill up,
  Complete checklist); Everything Found lists its collections and collectibles steps.
## v1.47
- **Is it ready? says which edits are untested.** A new row, Tested in the game?, lists the edits you made that
  nobody has tried on a console yet, so you can test those one at a time on a save you can lose. Edits another
  editor has confirmed on a PS5 with the same method (plates on parked cars, cheats, the clock, the map and more)
  are not listed.

## v1.46
- **The editor says where the game won't keep an edit** (from Save Garage's PS5 tests):
  - Max all mentions that Lucia's criminal profile may stay as the story set it, and that armour only shows
    while a vest is worn.
  - "Don't Touch My Deck" is no longer set: raising the card-set count without the cards didn't award it on a PS5.
    Marking trading cards found says the game does not give you the cards.
  - Go there (Collectibles) warns that a spot on a roof, upper floor or bridge can load you underneath it.
  - Setting a story-flow unlock says that, ahead of the story, it can keep that task from starting.

## v1.45
- **Plates that don't change in the game.** The game only keeps a new plate on a car parked in a garage spot whose
  record already holds a real plate. On personal and edition cars, on cars it still keeps as street cars, and on
  cars showing the stand-in plate BOB RU, it puts its own plate back. The editor used to change those anyway, so
  the edit seemed to do nothing. Those cars now say why under New plate, and Apply is greyed out. Apply to all plates
  skips them and says how many it skipped. (Rule from Save Garage's PS5 test, title update 930.087.001.)
- **No boats or aircraft in a car garage.** Change model no longer turns a garage car into a boat, jet or helicopter:
  the game doesn't deliver those from a car garage. It still works for a vehicle stored where the game already
  parks that kind.
- **Adding a car** asks where to put it inside the window (it was a pop-up) and says the game gives an added car a
  plate of its own.
- Tests: the full suite had fallen behind the program (an old rule against the Backups page, a stub test five
  screens out of date, controller tests that changed result with a pad plugged in); all brought up to date.

## v1.44
- **Top bar fits in every look.** In the chunky Cartoon looks "Open save…", "Saves" and "Save" lost their first
  letters; the buttons now keep their full text and the save picker gives way instead.
- **Collectibles list shows names.** Every row read "Unnamed discoveries" because the name column was squeezed out;
  the list now shows the collectible's name (category and date are in the panel beside it).

## v1.43
- **Starts about four times faster.** The window now appears in about half a second instead of 1.7 s: controller
  support loads just after the window has drawn, and the update check's network code loads only when it is used.

## v1.42
- **Compare saves shows cards.** Compare saves › What changed? now asks in the window which save to compare with
  (the other save in this file, or another file) and shows every difference as a before → after card, the same
  way as Review changes: this save with your edits on the left, the other on the right.
- Ammo names: SMG and MG ammo instead of "Smg" / "Mg"; a type one save doesn't have shows "none → 200".

## v1.41
- **Is it ready?** Export › Is it ready?, the Overview button or search runs the same checks Export uses and shows
  them as cards: PASS / CHECK / FAIL for the side-by-side lists (the cheat-list problem behind earlier corruption),
  rebuilding and reopening, inventory room (out of 4,095), capacity copies and the console copy in chives.dat. The
  title says Ready to export, Ready with warnings or Not ready; **Export now…** opens the Export menu. Nothing is
  written. Differences the game itself wrote are shown as INFO, not as a warning.

## v1.40
- **Search finds things to do.** The search palette (Ctrl+K, or Y / Triangle) now lists actions next to pages: the
  100% checklist, Review changes, each Goal (opens its preview), Backups and Show the tour. Type "goal",
  "checklist" or "tour" and press Enter.

## v1.39
- **Controller in the overlays.** In the 100% checklist, Review changes and the tour, the D-pad moves between the
  overlay's own buttons (it never wanders to the page behind), confirm presses the highlighted one (so **Go to**
  works from the pad), back closes, and the right stick scrolls long lists.

## v1.38
- **Plain words instead of codes.** Review changes, Fill up and the Inventory panel now say "Lucia · Pistol ammo" and
  "Kept in: Safehouse storage" instead of "group 0 pistol" and "D140C7B7 slotid_safehouse_storage". Codes the editor
  has no name for are still shown as they are, so nothing is hidden.

## v1.37
- **Inventory is a game screen.** The list shows who owns each thing, its in-game name and the amount. Pick one and
  the panel on the right shows its name big, the amount big, where it is kept and its code name, with New amount and
  Set amount underneath. The item stays picked after you change it. Technical columns still brings the codes back
  into the list.

## v1.36
- **No more pop-up boxes.** Every question, notice and error now appears as a card over the editor window in the
  same style as the rest of the menus. Enter or the controller's confirm button answers Yes, Esc or back answers No.
  Long reports scroll inside the card. The Stunts and Robberies pickers use the same cards.
- Fixed: temporary copies (opening a backup, screenshot runs) no longer push real saves off the Recent saves list.

## v1.35
- **Live 100% checklist.** A button in the header always shows where the open save stands ("100% · 37.5% · 34
  LEFT") and updates as you edit. Click it for the full checklist: every requirement with how far along it is, the
  unfinished ones first, ordered by how much of the 100% each is still worth, and a **Go to** button that opens the
  page that fixes it (Missions, Challenges, Collections or Completion). Esc or back closes it.

## v1.34
- **Update check (off until set up).** Themes › Options can check for a new version when the editor starts, or on
  demand. It only reads a tiny version file and shows the answer in the status bar, with an **Open the download page**
  button when there is something new. It never downloads or installs anything. It stays greyed out until a public
  address for the version file is chosen.
- **Builder:** `Make builds.bat --publish` also puts the apps on a GitHub Release (in the private build repo) with
  the version file the update check reads.

## v1.33
- **Edits survive a crash.** Two seconds after each change the editor keeps a copy of your staged edits. If it
  crashes or the PC switches off, the start screen shows **Unsaved edits from last time** with **Put them back** and
  **Throw away**. They go back only onto the very same save (it checks the file's fingerprint), and one Undo removes
  them. Closing the editor normally leaves no copy behind.

## v1.32
- **Save › Backups.** Every backup Vice has made (Save always makes one; Export can too) in one list, newest first,
  with the original file name, when it was made and its size. Pick one: the panel checks it ("Checked OK" or
  "Damaged") and offers **Restore to a new file…** (never overwrites anything), **Open a copy in the editor** (the
  backup itself can't be saved over) and **Show the folder**.

## v1.31
- **Review changes shows cards.** Instead of a text box, Review changes covers the window with one card per change:
  what it is, the old value small and the new value big ("59,643 → 100,000"), plus a "You did" line listing your edits
  in order. Esc, Close or the controller's back button returns to the page.

## v1.30
- **Goals on the Overview.** Pick **Ready to play** (full money, ammo and consumables, every cheat), **Everything
  found** (every collection entry, every collectible, the whole map) or **100% push** (everything found plus the
  completion checklist). The editor first works out on a copy what each step would change ("59 cheats unlocked",
  "checklist 37.50% → 75.74%") and shows it in a panel; **Do it** stages everything, and one Undo takes it all back.

## v1.29
- **A first-run tour.** The first time you start the editor, three cards walk you through it: open your save, change
  anything (and how Undo and focus mode work), then save or export. Enter or the controller's confirm button goes to the
  next card; Esc or back skips. Themes › **Show the tour** brings it back any time.

## v1.28
- **The editor remembers how you left it.** If you closed it in focus mode, it starts in focus mode. After the first
  save you open, it goes back to the page you were on last time (later opens in the same run stay where you are).

## v1.27
- **World & location is now a settings screen.** A banner shows how much of Leonida you have uncovered ("58%
  UNCOVERED · 41 / 52 REGIONS") with a bar, and where you load in and the in-game date under it. The sections
  (Position, In-game date and time, Weather, Launch, World resets, Map) are a big list on the left; the one you pick
  fills the right side, the way a game's settings menu works.

## v1.26
- **Save slots is now a save-select screen.** The slots are listed on the left with who you play and the in-game
  date; the panel shows the picked save's name, bank and cash in big numbers, when it was saved, staged changes and
  the companion-file checks, with every slot action (save to new slot, copy, swap, duplicate, restore, store in
  library) as tiles. The slot you have open is picked when you arrive.

## v1.25
- **Scooter Bros is now a garage app screen.** A banner counts your vehicles and how many are in garages. Pick a car
  to see its model, plate badge, where it is parked and who drove it last, with **Change model**, **Move to garage**
  and **Plate and parts…** in the panel. Clear repair bills and Grant garages sit at the bottom.
- Changing the model no longer asks first (Undo takes it back), and the car stays picked afterwards.

## v1.24
- **Completion is now a checklist screen.** A banner shows the game's recorded total ("37.46% COMPLETE") with a bar,
  and the line under it shows the projected total after your changes. Pick a requirement to see its share of the
  total, "51.48 / 100 %" with its own bar, and DONE / READ ONLY / how far along it is. Set it to any value or press
  **Finish this one** (no pop-up; the projected total moves straight away, Undo takes it back). Mark all complete,
  Trophies and Missed events sit at the bottom of the panel.

## v1.23
- **Stats is now a stats screen.** Pick a statistic on the left; the panel shows its name, category and kind, its value
  in big numbers and who or what it counts, with New value + Apply right there. The bulk tools (Set all to No / Yes / 0,
  realistic completion stats) sit at the bottom of the panel.
- The statistic you edited stays picked (it used to jump back to nothing).

## v1.22
- **Challenges is now a challenges screen.** A banner shows "12 / 80 CHALLENGES DONE" with a progress bar. Pick a
  challenge to see its group, DONE / NOT DONE YET and what to do in the panel, or pick several to see how many are done.
  Complete selected sits in the panel; Complete everything shown is at the bottom.
- Completing no longer asks "are you sure" first (Undo takes it back), and your picks stay picked.

## v1.21
- **Collections is now a collections screen.** A banner shows "208 / 1,010 FOUND" with a progress bar. Pick an entry
  on the left to see its collection and FOUND / NOT FOUND YET in the panel, or pick several to see how many are found.
  Mark selected as found sits in the panel; Mark everything shown as found is at the bottom.
- Your picks stay picked after marking them found.

## v1.20
- **Builds for Windows, macOS and Linux.** Each comes as a package with its own launcher (Python 3.10+ needed; the
  Mac and Linux launchers set everything up on first run), plus ready-to-run apps that need no Python: a Windows .exe, Mac .dmg (Apple Silicon and Intel) and a
  Linux app.
- Opening the saves library folder now works on Mac and Linux. In the ready-to-run app, slot and outfit names are kept
  in a "Vice Save Editor" folder in your home folder.
- **Unlocks & cheats is now an unlocks screen.** A banner shows "40 / 127 UNLOCKED" with a progress bar. The list
  sits on the left; the panel shows the one you picked (category, name, UNLOCKED / LOCKED) or, when you pick several,
  "3 SELECTED" with how many of them are unlocked. Unlock / Lock selected sit right there (only the one that applies
  is enabled); Unlock everything shown and Unlock activity menus are at the bottom of the panel.
- Your picks stay picked after Unlock / Lock (they used to clear).
## v1.19
- **Recent saves on the start screen.** The last five saves you opened are listed under Open save… (newest first;
  files that are gone are skipped). Click one, or pick it with the controller, to open it through the usual ZIP picker.
  The list lives in this PC's settings only.
- **Bigger Overview numbers.** Cash, balances, unlocks, collections and the rest on the Overview cards use the same
  large display numbers as Money & banking.
## v1.18
- **The new screens fit every style.** Checked Vehicles, Weapons, Wardrobe, Pocket & tools, Missions and Money in the
  Cartoon, Poster, Pixel, Outline and Phone looks. Fixed a dark strip behind button groups inside the panels and a
  cut-off More button in Pixel; status chips, count boxes, quick-add buttons, the plate badge and progress bars now
  take each style's shape (rounded in Phone, outlined in Cartoon and Outline).
## v1.17
- **Money & banking reads at a glance.** Each balance is much bigger, with a bar showing how full it is against its
  limit (a wallet at $8,572 of 20,000 is a bit under half). New +1K / +10K / +100K buttons on every card add to the
  amount box (capped at the limit); nothing is written until you press Set, as before.
## v1.16
- **Missions is now a mission screen.** A banner shows "46 / 62 MISSIONS DONE" in large type with a progress bar.
  The mission list (chapter, name, status) sits on the left; the picked mission opens in a panel with its chapter,
  story / optional and order, its name, a DONE chip, and Mark done / Reset mission (only the one that applies is
  enabled). Whole-chapter actions sit at the bottom of the panel.
- The picked mission stays picked after Mark done / Reset (it used to deselect).
## v1.15
- **Player model is now a character-select screen.** A NOW PLAYING AS banner at the top shows who you load in as
  in large type, with Play as Lucia / Play as Jason beside it. The personality list sits on the left; the picked one
  opens in a panel with its group and ID, its name, a "TEST: the game may reset it or refuse the save" tag for
  anyone who isn't Lucia or Jason, and the Use button. Typing a model name or ID is in the same panel.
## v1.14
- **Collectibles is now a collectibles screen.** The list stays on the left (with the found count under it); the
  picked collectible opens in a panel with its category, its name in large type, a FOUND / NOT FOUND YET chip, when
  it was found, where it is, and a full-width Go there button. Long internal names use a smaller size so they fit.
## v1.13
- **Pocket & tools is now a pocket screen.** Items stay in a big list on the left; the picked item opens in a panel
  with "POCKET · STACK LIMIT 10", its name in large type, how many Lucia and Jason carry in big numbers, then Give
  (amount, who, a full-width Give button). "Give max of everything shown" sits apart at the bottom of the panel.
## v1.12
- **Weapons is now an armoury screen.** Weapons are a big list on the left (who owns it and its name); the picked
  weapon opens in a panel with a line like "JASON · 7 PARTS · 6 CHANGEABLE · VARIANTS 1/1", its name in large type,
  its parts (taller rows), Replace with, and its named variants with Unlock and Camo & finish. Adding a weapon is its
  own bar under the screen, since it isn't about the picked weapon.
- The vehicle and weapon lists no longer show a stray sideways scrollbar.
## v1.11
- **Wardrobe is now a wardrobe screen.** Outfit slots are a big list on the left; the picked outfit opens in a panel
  with its slot (and "WEARING NOW" when it is the active one) above its name in large type, its actions right under
  the name (Wear this outfit, Rename, Save / Load outfit, Swap with, Copy over, More), then the clothing in it with
  taller rows. Quick equip stays on the right with bigger result rows; "Wearing now" is larger at the top.
## v1.10
- **Vehicles is now a garage screen.** Your cars are a big list on the left (name and plate); the picked car opens in
  a panel on the right with its name in large type, a licence-plate badge, where it is kept, its space, special
  version and payload ID, then its sections: Licence plate, Turn it into another car, Parts fitted (taller rows so
  every part box is readable) and Garage. The count under the list follows the filter.
- The picked car stays picked after an edit (it used to deselect, so the panel emptied).
## v1.09
- **Focus mode: only the page.** F11, the controller's View / Share button, or "Focus mode" on the Themes page hides
  the title bar, tabs, page list, toolbar and button hints so the page fills the window. "Show menus (F11)" next to
  the page title (or the same keys) brings everything back. Changing section with L1 / R1 stays in focus mode.
  (View / Share no longer opens a save: use Ctrl+O or Open save.)
- **Easier to read.** New Text size option (Normal / Large / Extra large, default Large) on the Themes page, and
  brighter secondary text in the menu looks.
## v1.08
- **Five new style families, not just colours** (57 looks in all, Save › Themes): Phone (rounded app screens, pill
  tabs), Cartoon (light pastel, thick black outlines, pill buttons that press into a hard shadow), Poster (huge type,
  outlined blocks), Pixel (monospace, chunky square edges) and Outline (hollow neon outlines that fill when picked),
  five colours each. Each family has its own title lettering in the header and its own page titles.
- **Pages re-laid out as game-menu blocks.** On every page, rows of small buttons are now wrapping groups of big
  action tiles, and "caption + box + button" rows are full-width setting bars (caption in small capitals on the left,
  the box stretched, the buttons on the right). Section titles get an accent bar. Nothing moved between pages and every
  button does what it did.
## v1.07
- **Controller in the ZIP window.** The list is now one row per story save (its other files sit under it, greyed);
  the D-pad steps from save to save instead of onto icons and PS5 files (which dropped the pick) and only leaves the
  list past the last save. Cross opens, Square marks more saves (moving then keeps the marks), Circle cancels; the
  window shows these buttons. Lists everywhere now hand the D-pad on only when they cannot move any further.
- **Recolouring by character is easier to find and off by default for you.** It is the first option on the Themes
  page ("Recolour to match who you play as"), and in the toolbar theme menu under the same name.
## v1.06
- **27 more looks, 32 in all.** Twenty new menu colours in four groups: Neon (Retro Wave, Bubblegum, Arcade, Toxic,
  Neon Coast, Electric Blue, Aqua), Heat (Lava, Citrus, Gold, Coral, Cherry, Rose Gold), Night (Police Lights,
  Monochrome, Ice, Midnight Teal) and Nature (Lime, Swamp, Palm Night); plus two light classic themes, Beach Day and
  Concrete. The Themes page and the toolbar's theme menu are grouped the same way (the menu has one sub-menu per
  group and a shortcut to the Themes page). Every new colour works out its own header bands, selection tint and a
  readable button-text colour from its accent.
## v1.05
- **Themes page** (Save › Themes): every look as a big preview card, reachable with the controller alone (L1 / R1 to
  the Save tab, L2 / R2 to Themes, D-pad to a card, Cross / A to use it). Menu looks and classic looks are grouped;
  the one in use is marked IN USE. The accent and 3D page-turn options are here too and stay in step with the
  toolbar's theme menu.
## v1.04
- **Opening a ZIP shows what is inside it first.** Every file is listed under its save folder with what it is
  (story save, its wrapped copy, save icon, PS5 details…), and each story save shows when it was saved in game.
  Pick the save to open (Ctrl / Shift for more, or "Open all"). Only what you pick is loaded, so opening is quicker;
  saving still writes the whole ZIP and copies every other file over unchanged. The same goes for save folders and
  dropping a ZIP on the window; the Saves panel opens just the slot you click.
- **Controller: sub-tabs.** On a tab strip inside a page (Lucia / Jason, Missions / Story-flow unlocks, Checking /
  Savings…) Left and Right switch tabs; past the last tab they move on as usual.
## v1.03
- **Controller moves like a game menu now.** The D-pad and left stick go to the nearest control in that direction
  on screen (before, "down" walked along the row in the code's tab order). Left and Right always move, even out of
  dropdowns and text boxes; press the bottom button on a dropdown to open its list. Left from a page reaches the page
  list on the left; the bottom button there opens that page.
- **Controls follow the device you use.** With two pads connected (say a DualSense and an Xbox pad), whichever one
  you press takes over and the prompts show its buttons. Pads plugged in while the editor runs are picked up, and a
  click, scroll or key press switches the prompts back to keyboard & mouse. Nintendo pads are read by button
  position, so the bottom button always selects.
- Fixed: an Xbox Wireless Controller was shown with PlayStation icons (the old PS4 pad has a similar name).
## v1.02
- **Controller support.** Plug in a PlayStation, Xbox, Switch Pro or other pad and drive the editor with it:
  L1 / R1 (LB / RB) change section, L2 / R2 (LT / RT) change page, the D-pad or left stick moves between controls,
  Left / Right steps through a dropdown's choices, Cross / A presses, Circle / B backs out of popups and dialogs,
  Square / X undoes, Triangle / Y searches, Options / Menu opens Export, the right stick scrolls. The prompts at the
  bottom and the tab ends show your pad's own buttons (drawn shapes, no logos) and switch back to keys when you type.
  The pad is only read while the editor is the window in front. Ctrl+PgUp / Ctrl+PgDn change page from the keyboard.
- **Menu themes:** Vice Menu now comes in five colours (Pink, Ocean, Sunset, Mint, Noir) in the theme menu.
- **The pages themselves** now match the menu look: flat input bars with a pink focus edge, white selected tabs,
  tables with pink selected rows and roomier rows, square checkboxes, flat notices, a loud white focus on buttons.
## v1.01
- **New look: Vice Menu** (now the default). Styled after the game's own pause menus: a big italic title over sunset
  bands, section tabs across the top (Q / E move between them), the section's pages in the left list with a solid
  pink selection, flat panels with a pink top edge, and key prompts at the bottom right. Every page and button is where
  it was. The older themes are still in the theme menu and bring back the classic sidebar.
## v1.00
- **Take off items worn outside the outfit** (Outfits): some pieces stay on a character outside the outfit (shades,
  hats, a vest showing in the wrong colour). This takes them off by clearing only their worn mark, the edit Save Garage
  tested on PS5 (shades came off and stayed off after the game saved again).
## v0.99
- **Camo & finish** (Weapons): swap the camo or metal finish fitted on a gun for another one the game itself has put
  on that gun (15 guns have a choice). The game keeps exactly one camo and one finish per gun, so only that one entry
  changes; nothing is added.
## v0.98
- **Game save spots** (World › Position): load in at one of 28 places where the game itself loaded a player in
  (positions from game-written saves, listed by Save Garage), across Vice City, the Keys, Port Gellhorn and more.
  Both copies of the position are set, as with Apply position.
## v0.97
- **Lucia's story hair** (Outfits): gives Lucia one of the hairstyles the story uses that no barber sells (Chapter 2
  waves, Long braid, Curly side ponytail, Sleek high ponytail; all four tried on PS5 by Save Garage), optionally with
  her dark story hair colour. Only the hair entries of her looks change.
## v0.96
- **Remove tracker** (Vehicles): takes a car's tracker out so a mod shop services it ("won't service stolen vehicles
  with advanced trackers"). Removes the tracker part from the car's record and the tracker row under the car, nothing
  else (tested on PS5 by Save Garage users).
## v0.95
- **Fix: Raul won't call Lucia** (Missions): the Chapter 4 softlock after Heavy Lifting. Moves the one story step that
  is wrongly marked finished back to waiting; then load, switch to Lucia and walk around for 2-3 minutes. Only offered
  when the save is really stuck (fix shared on r/RockstarSupport, reported working on PS5 by two players).
## v0.94
- **Cheats before the ending** (Quick cheats): a switch that lets the cheats you have unlocked work before the story
  ends. The game keeps an unlocked cheat at the same state before and after the ending; what changes at the ending is
  the story-complete marker. The switch sets only that marker's unlocked bit (the edit Save Garage offers), and pressing
  it again turns it back off exactly as it was.
## v0.93
- **Win Hit 'n' Run VC** (Completion): wins all nine Vice City street races the way the game records it, matched to a
  game save where a player won all nine: each race's won/played rows, the VC group counters (9 / 9 unique wins), the
  Unique races won checklist line, the race results the game keeps (finished, 3rd, 2nd and 1st for each of the ten
  race records) and the eight best-finish entries. Needs the series to be open in the save (the story opens it).
## v0.92
- **Basketball hoops**: scoring a hoop now keeps the basketball page consistent, as in every game save: Shots and
  Jump shots are raised to at least the hoops scored, a best streak of 0 becomes 1, and with all 100 scored the
  Eris challenge is ticked. Real higher counts are kept.
## v0.91
- **More names**: 2,360 social posts, news headlines and accounts, plus 235 places, radio and phone texts, now show
  their on-screen text wherever the save lists them (Save Garage's text table, the game's own text).
## v0.90
- **Shared vehicles**: a code holding an aircraft or a boat goes only into a storage that already holds one (the game
  parks aircraft only in its exclusive storage; they don't spawn from a car garage). Car codes are unchanged.
## v0.89
- **Discover all shops & places** (World › Map): finishes the 28 map categories of shops and places (delis, kiosks,
  convenience stores, gas stations, bars, banks, Pay 'n' Spray, gyms, barbers, tattoo parlors...) the way the game
  ends a category when you have found every location: its progress record goes and its name joins the discovered
  list (the game's own rule, 10/10 in our sample's two snapshots).
## v0.88
- **Max all** (Character condition) also raises the skills to 99 and the special ability meter to 100 for the
  characters picked. The game keeps 99 skills (seen through many game saves) and writes 100 for the meter itself.
  Higher values are kept.
## v0.87
- **Fill up** now also tops up the Driip Vape (3), Joint (1) and both Manifesticks (5) a character carries: the most the
  game itself has written on a carried item. Items a character doesn't carry are not added.
- **Plates**: the part after the state emblem now needs 3 characters. A plate whose last position is blank is read by
  the game as no plate, and it shows the car's registered plate instead (found by Save Garage). Typing 4-6 characters
  without a space now puts the last 3 after the emblem ("ABCD" -> "A    BCD").
## v0.86
- **Stunts**: the 130th stunt jump (it is in every save; the list had 129), so *Every stunt* now completes all 130 jumps
  and 397 stunts in all. When a whole type is done, the per-county counts on the game's Progress › Stunts page (stunt
  jumps and under-the-bridge flights, five counties each) are set to their totals, so they add up as the game's do.
- **Unlock all clothing** leaves out the 193 garments the story gives you (Chapters 2-5): given early they can softlock
  the mission Bird in the Hand (found by Save Garage). They still show once the story gives them.
## v0.85
- **619 more collectibles named and grouped** on the Collectibles page: Gold doubloons (99), Meteorites (303), Ahol
  street art (112), N.S. del Ocio doubloons, Scan targets (underwater / WAiNK), Magazines, Library books and Watches.
  No collectible in the card table is left unnamed.
- Marking a gold doubloon or meteorite found also raises the collectibles counter by one each, as the game does when
  you pick one up. The pieces are not put in your pockets.
## v0.84
- **Jason's strength stops at level 4** (save level 3). A level 5 written by an editor was reported stuck in game (low
  muscle, gym bugs, no way back down), and no game save shows it. Lucia still goes to 5. Max all follows this.
- **Map reveal marks regions visited**, as the game does when you drive through them. Revealing the map alone did not
  give the map trophy; the visits are what it checks. **All but one region** (World page) keeps one region the map
  hasn't uncovered yet (Saint Attaway Islands first) for the game: drive in and the game finishes the map and awards
  the trophy itself. All 52 regions now have their names.
## v0.83
- **Criminal profile**: Max all now sets it to +4, Professional (the best profile). +4 and about -25 (Hardened) were
  read on a PS5 (Save Garage 1.50 notes); in that test Jason showed Professional but Lucia kept her profile, which the
  story seems to hold. The row's note names the profiles.
## v0.82
- **Unlock activity menus** (Unlocks page): arcade games, race series, race challenges and drone venue fees in one go.
- **Unlock all** and **Unlock everything shown** now leave alone the entries the story sets itself (every story-flow
  entry such as Streetart 1010, plus Ambrosia / other racing, Hamlet BMX stunt run, Waning Sands challenge). Setting
  one early can keep its task from starting: Streetart 1010 set early likely stops the 1010 murals task (Southside
  Storage). "Unlock selected" still sets one if you pick it.
## v0.81
- **6,014 item and 4,586 garment names from the game's own text** (its item database: e.g. "Retro Zipped
  Windbreaker (Earthy Green)", "Flexor Red Dot"), as listed by Save Garage. Wardrobe, outfits, items and weapons
  show them where the editor had no name or only a derived one. Names the editor already had are kept.
## v0.80
- **Robberies…** (Completion page): mark banks + payday loan stores, smash 'n' grabs (jewelry, pawn) or stick-ups
  (liquor, convenience) fully hit. Each location gets the flags the game writes (banks and payday stores also
  registers + safe), and the per-type counters, checklist lines (Bank jobs, Payday loan jobs, Smash 'n' grabs,
  Stick-ups), their percentages and the locations-hit total move with it. Dutch Courage is now a liquor store (14).
- Completing those four checklist rows now flags the locations instead of only raising the counter.
## v0.79
- **Grant garages**: adds the two garages the story gives, **Del Rio Boulevard Garage** (Vanessa's quest; owned in a
  game-made save, same records) and **Southside Storage** (the 1010 murals reward). A save with Southside Storage
  "unlocked" but no garage record (tester report: murals 5/5, garage stays locked) shows it as *unlocked only*;
  granting adds the property, container and parking rows. Garages now use their in-game names (Shore Court Garage,
  Mitchel Auto Center, 7th Ave Garage, Vela Rota Drive Garage, Persistence Road Garage, Wyatt Motors, Bonita Court
  Garage, Atlantic Court Garage).
- The "unlock lists differ in length" message now names the block and both counts.
## v0.78
- **Stunts** (Completion › Stunts…): see stunt jumps, base jumps and under-the-bridge/knife flights done and found.
  *Finish found stunts* completes the ones you have found (the state the game writes); *Every stunt* finds and
  completes all 396. Each stunt's found / completed / times rows, the per-type counters, the stunts total, the 100%
  percentage, the found counters and the map discovery bits all move together (rules checked on 131 game snapshots).
  The 100% checklist's Stunts row now uses this instead of changing the counter alone.
- **Super Jump**: the 62nd cheat (unlock id 0x5469bc9c, in every game save) can now be unlocked like the other 61.
- **Relationship**: the Jason & Lucia score is capped at the story's own limit (relationshipScriptCap: 69 early on,
  100 later); "Max all" for both characters raises it to that cap, level 3 at 95+, and clears the locked/disabled
  flags (Save Garage's PS5-tested override). Level never goes above 3, the most any game save holds.
## v0.77
- **Cleaner layout**: the toolbar is one row (Save and Export on the right); the page title, file details and
  "unexported changes" share one line under it, with the page name as a large title. Name a save by typing in the
  slot box (the separate name box is gone); "Write to multiple slots…" stays on Save slots.
  The window's minimum width now fits the toolbar (about 1280), so buttons never overlap.
- **Sidebar**: tighter rows so more fits; Every record moved into Character (no one-item Inventory section);
  Progress starts with Missions, Challenges, Completion.
- **Completion**: Mark all complete… first, activity buttons grouped under "Finish activities".
- Tables right-align ≈ and − amounts; the missions Bits column shows only with advanced tools.
## v0.76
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
## v0.75
- **Raw save data editor, labelled**: field names from the GTA VI community hash database (613, each checked
  against the save's own hash; uncertain ones end with "?"), and a **Means** column that reads ids as items,
  missions, labels, texts or names (1,058 of the ids in a typical save). Search also matches meanings.
- **Tables tab**: every list of records in a section (bank entries, contacts, missions, vehicles… 426 in a typical
  save) shows as a spreadsheet with named columns; click a cell, type, Set value (type kept).
## v0.74
- **Bank history amounts**: select an entry, Change amount…. Its balance, every later balance and your real account
  move by the same difference (stats kept in step), so the statement still adds up. Amounts now show as +$ (money
  in) and −$ (money out).
- **Raw save data editor** (Research tools): pick any section of the save, search, select a value and set it. The
  value keeps its type (whole number in its range, decimal, true/false, id of the same width). For anything no
  other page covers.
## v0.73
- **Fix:** buttons added since v0.68 did nothing or failed when clicked (Bank history, Phone texts, Grant garages,
  Safehouse cash, Turbo…, Import missions, Reset from chapter…): a click passed an extra value into them. All
  buttons now call their action cleanly; the UI test now clicks these buttons instead of calling them directly.
- Missions page has two sub-tabs: **Missions** and **Story-flow unlocks**.
- **Import from another save…** (Missions page): copy mission statuses and story-flow unlocks from another decrypted
  save. Default "Add missing only" fills in only missions this slot has no data for (and flow unlocks still at 0);
  nothing you already have changes. "Replace all" makes every listed mission match that save; missions it has not
  finished become not completed.
## v0.72
- Missions: **Reset mission** (was "Mark active") and **Reset from chapter…** set finished missions back to not done,
  removing their completion record and taking 0.99 per mission off the progress line.
- Money: the house safe and Jason's rainy day fund (two separate boxes in the save) share one **Safehouse cash…**
  button that asks which one to change.
- Phone texts: **Replace with** swaps a message for another message the game uses (searchable list of 1,127);
  **Delete selected** empties message slots. The save stores which message, not its words, so own text can't be typed.
## v0.71
- **Missions page** (Progress › Missions): story missions and optional tasks in chapter order with their status.
  Mark done / Mark active / Mark chapter done write what the game writes for those states: the mission tracker bits
  and active list, the completion record (story 1, optional task 2) and the story / optional-tasks progress line
  (+0.99 each) with the overall total. Built from the owner's before/after saves; marking "Island Dreams" done on the
  "before" save gives the game's own "after" values. 62 missions matched to the game's ids so far.
- **Story-flow unlocks** on the same page (18, e.g. kenton_treasure_charter, story_complete) can be set to the values
  the game uses (0, 2, 6, 15). Each mission's own flow unlocks, script flags and news articles are not set for you.
## v0.70
- **Bank history** (Money page): the checking and savings statements with names. Change an entry's label to another
  label the game uses in statements, or keep only the newest N entries (the game itself drops the oldest at 100).
  Amounts and balances are never changed here (the newest entry already follows the Money page).
- **Phone texts** (World page): every text message the slot has received, newest first, with the game's wording
## v0.69
- **Turbo, transmission, nitrous** (Vehicles page): fit any of the three to a stored garage car. Writes the part row
  under the car (slot slotid_vmod_<model>_base_<slot>) and the upgrade word in the car's record, the pair the game
  always writes together (893 car records in our saves; same items/words as Save Garage 1.41, PS5-confirmed there).
- **1,809 more in-game names** from the game's own text for ids our saves store: unlock colours, collection
  The trunk goods Weed, Purple Drank and Pills now have names and can be edited.
- **Grant garages** (Scooter Bros page): "Unlock garage" only set the unlock flag, so the garage had no parking and
  cars could not be moved there. Grant writes what a purchase leaves in the save: the property, its garage container
  and parking rows under property_storage, the owned unlock state (15; stockyard 14) and Garages Owned + 1. 12 garages
  seen in game-written saves (680 owned trees in our saves all have this shape). Granted garages are Move to garage
  targets. The $0 Real Estate ledger line is not written.
- 329 vehicle model ids (joaat-verified, model names from Save Garage's table) so upgrades work on more cars, e.g. the
  Emerus that showed "unknown model".
## v0.68
- **Repair Jason's house** (Completion page): completes the five house repair tasks (Fix the railing, Fix the leaky
  roof, Fix the steps, Fix the wall, Paint the wall) and the records the game writes with them (finished
  interactions, Paint Wall, the completion record, the news article and the completion time). Built from the
  owner's before/after pair (dec (13).zip SARC0007 -> SARC0008); a rebuilt SARC0007 matches the game's SARC0008
  block for block, and all 113 game saves on disk are either fully before or fully after. Lucia's relationship
  score is not changed.
- **Rainy day fund** (Money page): set Jason's rainy day fund (box 809F0363 in the house storage; game text
  "Rainy Day Fund"). Changes an existing cash row only, $0-1,000,000 (the game data gives no limit).
- Safehouse stash is now labelled the house safe: it belongs to the house, not to Lucia (in the owner's dec (13)
  pair Jason takes $2,478 from it, F03AF3B9 2,480 -> 2, wallet 233 -> 2,711).
## v0.67
- **Simpler UI** (owner request): "(experimental)" labels, warning banners and warning-only pop-ups are gone
  (risks stay in KNOWN_ISSUES.md; confirmations that overwrite a slot or outfit remain). Removed: Basketball hoop
  report and hoop edits, Robbery and fencing report, Validate save slots, Trophy trackers, Edit achievement flag
  (replaced by the tick-box **Achievement records** tab in Trophies…), Unlock arcade, and Big bank / capacity boxes
  (also the CLI --allow-boxes / --big-bank; saves that already hold such money still open and edit).
- An unexpected error now shows a message with details instead of closing the editor.
- **Presets removed**: the Overview presets, My presets, VICEPRESET1 codes and "All slots" are gone (owner
  decision). Outfit (VICEOUTFIT1) and car (VICECAR1) codes stay on the Wardrobe and Vehicles pages.
- **Trophies** (Completion › Trophies…): the 55 story trophies with grade, requirement and your progress. Select
  trophies to set the save progress behind them (stunts, shooting-range golds, drone races, races, meditation, card
  sets, challenges, vaults, marked bills, map regions, Bret's hunt; Personal Best = strength 4, experimental).
  Story and one-off trophies are listed with why they need playing. Only the save changes; PlayStation awards the
  trophy itself. Reference names updated from Save Garage v1.40 (872 -> 2,154 joaat-verified names).
- **Unlock all clothing** (Wardrobe › More, experimental): adds every garment the game is known to write for each
  character (Lucia 1,982, Jason 569; from game-written saves, slots cross-checked with Save Garage's catalogue,
  0 disagreements) as wardrobe rows in the game's own shape. Garments already owned are skipped.
- **Discover vehicles** (Vehicles page, experimental): adds base-model vehicles to the compendium (enough for 100%,
  or all 223 offered) and moves the 12 page counters, the vehicle totals and the percentage with them, as the game
  does (rebuilding the game's own additions reproduces its counters). Completion's vehicle row now uses it, so the
  counter no longer claims vehicles the compendium does not list.
- **Wear the vest** (Wardrobe › More, experimental): puts on the vest each character owns, so armour shows without
  a wardrobe visit. Writes the two marks the game writes for a worn vest (wardrobe flag + worn-outfit entry; 34 of
  35 game states agree) and gives a vest with no armour the game's 150.
- **Missed events** (Completion, experimental): re-offer the Chapter 3 1010 x Grotti Collab by marking its phone
  post read (one value; the post sits in slot 89 with flags 0 in all 83 game-written saves that hold it).
## v0.66
- requirements.txt now also lists cryptography and lz4 (ASAV/chives.dat encryption and compression), so pip
  and build.py install them instead of falling back to the slower built-in code.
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
## v0.65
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
## v0.64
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

## v0.63
- World & location › World resets: **Clear police heat (experimental)** resets police heat requests (block
  138C815F) to the empty one-entry shape the game writes when nothing is active (74 of 79 owner snapshots).

## v0.62
- Look: the window frame follows the theme (dark title bar on dark themes, Qt 6.8+). Undo/Redo and Language are
  compact icon buttons, so the toolbar fits on one row and every page gains vertical space. "No unexported changes"
  is a quiet line instead of an outlined bar (unexported changes still show the bright badge). Save / JSON editor is
  a segmented control.
- Tables: raw ID columns (Record ID, Payload ID, Preset ID, Stat ID, Item hash, Container ref) show only with
  Show advanced tools on; Inventory keeps its own technical-columns switch. Amounts and other numbers are
  right-aligned, headers included.
- Sidebar footer: divider, readable margins, quieter credit line.
- Console: silenced Qt 6.12's six harmless "Failed to create a precise timer ... downgrading to a coarse one" lines
  at startup (raised inside Qt's dropdown sizing). Only that notice is filtered; other Qt messages still print.

## v0.61
- Validate save slots warns when a manual slot's console copy is not exactly the size its header declares. Every
  game-written manual slot is exact; slots rebuilt outside the game with extra bytes are the ones reported corrupt.
  Workaround: put edits in the autosave (memory.dat), load it in-game, then save to a manual slot from the game.
- Export › Autosave ZIP for console (safest): exports the current slot, with its edits, as the autosave folder only.
  Load the autosave in GTA VI, then save to a manual slot from the game. Manual slots on the console are untouched.
- Warnings on the whole-ZIP and manual-slot exports: re-encryption rebuilds manual slots at the wrong size.
- Challenges: completing a challenge now also clears its progress tracker, exactly as the game does (every
  completed challenge in game-written saves has an empty tracker). Challenges completed by earlier edits are repaired
  the next time you complete them. This is why some challenges looked "not completed" to testers.
- Removed the retired checkpoint module (sessions.py, unused since v0.24) and its old checks.
- Collectibles: marking trading cards found now also updates the game's trading-card counter (numcollected /
  collectiblecards), which the game keeps equal to the cards found. Testers saw collectibles as not working because
  the count did not move.

- Maintenance: lint pass (ruff 0.17, vulture 2.16). Removed 4 unused helpers, unused imports and a stray variable;
  closed a file handle the game-data index left open. Tested on PyQt6 6.12.1 (latest) as well as 6.7: no
  deprecation warnings. A timing-sensitive UI check now waits for the page to settle.
- Updated to PyQt6 6.12 (Qt 6.12 LTS). requirements.txt now pins PyQt6>=6.12,<6.13: Qt 6.13 drops Windows 10, and
  6.12 supports Windows 10 version 1809 or later.
- `--selftest SAVE REPORT.txt`: opens SAVE in the real window, visits every page, writes a report and exits 0/1.
  Use it to check a packaged build on any PC (the windowed .exe has no console).

## v0.60
- Overview › Presets: one-click bundles applied as a single undoable edit. Fresh start (clean up, vehicle upkeep,
  death & arrest stats), Ghost protocol (gang retaliation, store alarms, cheat flags, business cooldowns), Garage day
  (vehicle upkeep, deliveries), 100% progress (challenges, collectibles, realistic stats, map, cheats, photos, radio).
  Presets never include experimental actions.
- Character condition › Heal wounds & blood (experimental).

## v0.59
- "Apply realistic completion stats" now uses values from a game-written 100% save (proven by its console copy).
  The previous values came from an editor-made save that was never shown to load. Challenge counters and the overall
  percentage are not copied: challenges are completed separately so flags and counters stay in step.
- Completion: "Unlock phone photos" unlocks the 50 phone photos the game has been seen to unlock, in the albums the
  slot already has.
- Completion: "Unlock radio" adds the hidden radio station and unlocks the 105 tracks the game has been seen to unlock.
  "Unlock arcade (experimental)" sets an arcade flag the game has not yet been seen setting.
- Podcasts: all 20 episodes are already present in every save, so there is nothing to unlock.
- World & time › World resets: expire store and crime-business cooldowns (robbery history kept), clear gang
  retaliation, clear store alarm history, and reset today's vehicle deliveries. Each moves the save to a state the
  game reaches by itself as time passes.

## v0.58
- Character condition: "Clean up Jason & Lucia" clears dirt, sweat and wet clothes/hair; "Clear death & arrest stats"
  and "Clear cheat flags" reset those counters to 0.
- World & time: choose the season (Spring, Summer, Autumn, Winter), and Skydive (+1,000 m) / HALO jump (+2,500 m)
  launches from your current position.
- Scooter Bros: "Clear repair bills & impounds" for personal vehicles.
- Every value written is one the game itself writes in real saves (Summer asks first: not yet seen in a save).

## v0.57
- Named thousands of previously-unlabelled statistics and inventory items using the GTA VI community hash database
  (names shown on the Stats and Items pages). Only names proven correct by their own hash are used, and the editor's
  own verified names always take priority. Some newly-named stackable items became editable as a result.

## v0.56
- Opens the console's own ASAV story saves. Dumps that hold only ASAV files (no decoded JSAV) now open, view only:
  the editor can read ASAV but cannot build the signed file the game checks. Copy their data into a normal slot.
- Validate save slots now compares each slot's chives.dat (the console copy) with the opened save and says whether it
  matches (unchanged since the dump) or differs (edited after the dump).
- Fixed: the release copy was missing the assets folder, so the bundled icons never shipped.

## v0.55
- Added Save (Ctrl+S) with a verified original in Vice Backups, gym membership and meditation actions, experimental Strength/Cardio/Focus edits, Validate save slots, Fill up everything, plate editing, re-encryption ZIP exports with a return check, field-name search in the JSON editor, and a native app builder.
- Tests updated for inline cell editing (Stats, Money), inline part pickers (Vehicle mods), the 7-entry Export menu, donor weapon names, stacked money in Quick cheats, and saves that already hold every ammo type.
- Fixed: on the Stats page, long "For" / "Who / where" texts could squeeze the Statistic name column to a sliver in narrower windows.
- Checks now skip ZIPs that contain only wrapped (ASAV) story data instead of failing on them.

## v0.51
- Added a reference completion-stat preset and removed oversized Stats bulk presets.

## v0.50
- Integrated compatible weapon donor records, variant names and shared flags, and fog schema validation.

## v0.49
- Added hash-verified collectible and garment names, coordinate display, and named save field labels.

## v0.47
- Added weapon and variant actions, searchable selection dialogs, exact Scooter Bros navigation, and extended item quantities.

## v0.46
- Added Completion target filling, visible picker arrows, inline vehicle and outfit selection, and Overview progress actions.

## v0.45
- Added multiple-slot copy and a 9,999,999 ammo preset.

## v0.44
- Expanded Completion editing, scoped Stats presets, achievement and goal flags, collectible handling, and categorized catalog pickers.

## v0.43
- Made active-player health and relationship values editable in Character Condition, with expected ranges shown alongside.

## v0.42
- Added blank manual-slot ZIP export, checking recovery, inline editing, progress bulk actions, vehicle storage and fitted part improvements, language packs, and bundled icons.

## v0.41
- Added the weighted 35-requirement completion checklist, a challenge completion preview, and a read-only trophy tracker view.
- Added character condition fields and a read-only named preview for raw JSON blocks.
- Added optional verified backups of the opened source before GUI export.

## v0.40
- Vehicle model swap offers every vehicle class (265 models, incl. Rhino Tank / LAZER / Buzzard / Valkyrie / boats); `vehicles.is_special` warns for non-road ones. Evidence: a tool-made Rhino Tank (plate RHINO 01) is stored in `(2).zip`.
- Ammo: item_data.AMMO now lists all 32 slotid_ammo items (8 without English text); `ammo.add_all`, GUI button, CLI `--add-all`.

## v0.17
- Added per-snapshot undo/redo, exclusive atomic export, SHA-256 source verification and deduplicated local original backups.
- Added worker-thread loading, exports, deep research and mapping registry, with busy-state UI safeguards.
- Added registry of 26 observed structures/properties and confidence levels.
- Added export validation for embedded binary CRC and counted section lengths.
- Remember window geometry; include roadmap and known issues.
- No new gameplay writes; preserve existing experimental functionality.

## v0.16 and earlier
See README.md for historical release notes and research findings.

## v0.18
- Source-bound local checkpoints for staged changes and raw JSON drafts, with a one-second debounce and close/open flush.
- Restore validates all snapshot fingerprints and block identities before applying any recovered data.
- Compare external archives in a background worker, retaining all snapshots and duplicate-key occurrences for block comparison.
- Reject truncated counted binary sections.

## v0.19
- Game-format JSON writer: six-decimal floats with original-token reuse. All blocks round-trip byte-exact, and edits change only the edited values. 16-byte padding, never shorter than the original.
- Type guard on staging: int→float coercion where the game stored floats; other scalar type changes rejected. Coordinates are stored as floats.
- Money v2: capacity-aware account totals, statistics/ledger mirror sync, optional capacity-box insertion, Max button, per-edit log.
- Export slot for re-encryption: single-folder workspace ZIP with byte-identical companions.
- Built-in JOAAT dictionary (43 names), Slot column labels, ammo_revolver and ammo_mg.
- Mapping registry: 6 new entries (money hierarchy, slot capacity names, stats IDs, ledgers).

## v0.20
- vice_cli.py: info / money / ammo / stats, guarded new-file outputs, workspace export, dry run.
- Character labels: C0000002 likely Lucia, C0000003 likely Jason (ledger model-hash correlation). Overview shows balances.
- Inventory section labels (Vehicles, Weapons & tools, Wardrobe, Characters); 3 more names (currency_container_wallet, slotid_owned_weapons_0, vehicle_storage_personal).
- Raw cash edits on account records are redirected to Money & banking.
- Experimental "Add missing ammunition type" (GUI and CLI).
- Statistics page with search and staged value edits.
- Original-backup browser with verified restore-to-new-file; backup name sidecars.
- Session lock file per source checkpoint, with takeover prompt; checkpointing pauses after a takeover.
- Forensics and inventory audit moved to the background worker.

## v0.21
- Vehicles page and `vice_cli.py vehicles`: storage/slot/model/record/plate listing; plate editing with CRC-32 recomputation.
- review.py: semantic change summary in Review changes and CLI output.
- World: copy position from another snapshot; named position bookmarks.
- Inserted rows use save-wide unique identifiers.
- Windows-safe CLI output encoding.
- Registry: vehicle record, CRC and vehicle→record reference entries.
- Clock: month field is 0-based (fix: previously displayed and written one month off); Unix timestamp copy (EC2A7CE9/98775F68) synced; real-world save time shown.
- Money: apply to all open snapshots; toolbar "Export all edited slots…" (one workspace per slot).

## v0.22
- Fill up within limits (Overview, `vice_cli.py fillup`); never inserts records.
- Statistics: time played (139, ms; total = Lucia + Jason) and event timestamps (28) labelled with readable values; time played on Overview and in `info`.
- Friendly explanations for ASAV/chives/metadata/encrypted files.
- Stricter float-token capture (six decimals only).
- CLI `--slot all` for money and fillup (full ZIP or one workspace per slot).
- Blank licence plates rejected.
- Money box breakdown and addable boxes on selection; undo/redo tooltips; descriptive block labels.
- review.compare and `vice_cli.py diff`: semantic differences between any two saves, including inventory records added/removed/changed.
- Save comparison: readable summary against an open snapshot or another file.

## v0.23
- Names from the game's own data files (the game's text tables): 70 item/slot names found as literal strings, including 46 of the 50 weapon/tool hashes (`weaponspec_...`), weapon kits, vehicle presets, three ammunition types and five tools. `names.GAME_DATA`.
- 20 inferred names (dictionary matches confirmed by save context), e.g. wardrobe slots (`slotid_wardrobe_footwear_01`), `container_locker`, `garage_impound_01`. Shown with "(inferred)". `names.INFERRED`, `names.evidence()`, `names.display()`.
- Inventory: Name and Slot columns widened; every table cell has a tooltip with its full text.
- Fix: Inventory "Container ref" header and Slot names were clipped.

## v0.24
- In-memory editing: the opened file is read once and kept in memory; exports (JSAV, ZIP, slot workspace, all slots) read the original from memory (`storage.zip_source`, accepted by `research.export_package` and `workspace.export_workspace`). Nothing is written until an export.
- Removed from the GUI: recovery checkpoints, the session lock file, original backups and the Original backups browser. (`sessions.py` and the backup helpers in `storage.py` remain as tested library code; the GUI and CLI no longer call them.)
- Unexported-edit tracking (`Window.unexported()`); Close and Open warn before discarding unexported edits.
- Fix: `KeyError: ''` after Open when a dialog appeared during completion. Background job results/errors are held until the worker thread has finished (`finish_job`). Open lists the snapshots in the same step as loading them; `update_state()` ignores an inconsistent slot.
- `update_state()` no longer reads the save file from disk (`is_zipfile`) on every edit.

## v0.25
- In-game display names: `names.GAME_TEXT` (236 entries) and `names.text()`, from the English text tables in game data and the story pack's English table (game data, nested archive 000122). The text key equals the item hash in the save.
- Inventory: new **In-game name** column; Name is left blank (not "Unknown") when an in-game name exists; column widths adjusted.
- Vehicles: `vehicles.vehicles()` rows carry `model_name`; the Vehicles page and `vice_cli.py vehicles` show it.

## v0.26
- `review.purchases(before, after)` / `purchases_text()`: added records in creation order (record identifier), grouped into events (runs of consecutive identifiers), with in-game name, identifier name, slot, parent and quantity.
- CLI `purchases` with `--labels` (pair events with a shopping list) and `--csv` (new file only).
- GUI: Save comparison › New records since an older save (name purchases)… (background job).

## v0.27
- UI redesign (`ui.py`): theme, grouped sidebar (`nav_buttons` drive the hidden logical `self.nav` list, so page numbers are unchanged), start screen with drag-and-drop (`open_path`), dashboard tiles (`fill_dashboard`), snapshot picker with friendly names (`SlotBox`: display text friendly, `currentText()` still the snapshot key), unexported-changes badge, single Export menu (QActions keep the `zip_button` / `workspace_button` / `workspace_all_button` names), plain-language labels and notices, left-aligned table headers.
- Inventory: section filter, technical columns hidden by default, character names; Ammunition: character names and the game's ammo names; Vehicles: Vehicle / Plate / Stored at / Space / Record with friendly storage names.
- Names: `property_starlet_garage`, `property_oceanbeach_garage_sb_03` (literal strings in story-pack metadata).

## v0.28
- New modules: `unlocks.py` (blocks 6DF5D2CF unlocked ids / 7F587594 known ids + state; unlock/lock keep them disjoint and stage together), `discoveries.py` (block DBF71C51 collection lists by type), `character.py` (active character in E528FE31 and EC2A7CE9), `missions.py` (read-only report of tracker block 940E954D), `catalog_data.py` (generated: 118 unlocks, 8 garages, 56 collections / 1,010 entries, 182 road-vehicle models, 228 mission titles).
- `inventory.set_quantity` / `quantity_editable` / `parent_uids`: amounts of named, non-container main-table items (not cash, not ammo), 1 to 99.
- `vehicles.swap_model` / `swap_models` / `model_name`: change a stored vehicle's model to a road vehicle from the game lists.
- UI: Overview quick editor (money, character, date and time, unlock all cheats, complete collections); Unlocks & cheats and Collections pages (nav pages 10 and 11); Inventory "Only things I can change" filter and amount editor; vehicle model swap; Missions and activities report; advanced-tools toggle (persisted).

## v0.29
- `money.Account.nonstandard`: boxes with several cash rows are read (summed) instead of raising; such accounts are read-only (`set_balance` refuses with an explanation; Fill up skips them; CLI, Money page and Overview mark them).
- `Save.build()` pads to 16 bytes after extending to the original length (fixes unaligned output for unaligned inputs).
- `world.coords` accepts copies within 5 cm (`COORD_TOLERANCE`); game-written autosaves differ by about 2 mm.

## v0.30
- `weapons.py`: `loadouts()` (weapon → attachment container → part records, with type, in-game name and valid replacements), `options()`, `set_part()` (same category only; compatible with the weapon or a global category; refuses shared slots and parts already fitted; changes only the item id).
- `weapon_parts_data.py`, generated by `research/name_search/gen_weapon_parts.py` from the decoded weapon metadata (game data): 11 labelled part categories, 760 part ids (305 with English names), compatible-part lists for 72 attachment containers. Ids, categories and names only.
- GUI: **Weapons** page (nav page 12, sidebar under Edit). CLI: `weapons` (list, `--choices`, `--set`).

## v0.31
- `vehicle_mods.py`: `mods(save, group, vehicle_uid)` (fitted kit parts with mod type, display name and options), `options()`, `option_name()`, `set_mod()` (same kit only; refuses shared slots, duplicates on one vehicle and wrong vehicle; changes only the item id).
- `vehicle_parts_data.py`, generated by `research/name_search/gen_vehicle_parts.py` from game data (RSC; read as raw 72-byte records) and the story-pack item definitions: 1,047 option lists, 4,659 part ids, 66 mod types (game text), 2 ambiguous parts excluded.
- GUI: Modifications table and Replace-with picker on the Vehicles page. CLI: `vehicles --mods` / `--mod`.

## v0.32
- `inventory_tree.py`: game-layout insertion. `walk()`, `check_walk()` (preorder row order, contiguous subtrees, tables in walk order, root is its own parent), `subtree_end()`, `insert()` / `insert_group()` (new records at the end of the parent's subtree, ids from the save-wide maximum in preorder, every table re-laid out, values stored signed/unsigned like their column; refuses mixed columns).
- `money._add_row` now delegates to `insert_group` (ammo and money boxes keep the game layout; previously the row-order entry was appended at the end). New `flag` argument (default False, as the game writes on cash, boxes and ammo).
- `weapon_add.py` + generated `weapon_add_data.py` (`research/name_search/gen_weapon_add.py`, `build_recipe.py`, `item_templates.py`): 63 addable weapons; `catalogue()`, `characters()`, `owned()`, `add()`.
- GUI: Add weapon / Add all missing on the Weapons page. CLI: `weapons --addable/--add/--add-all/--character`.

## v0.33
- `item_add.py` + generated `item_data.py` (`research/name_search/gen_item_data.py`, `research/fits.py`): stack limits for 3,298 named items (`LIMITS`), pocket (72), tool (23) and safehouse-storage (64, slot D140C7B7, containers in `STORAGE_CONTAINERS`) lists; `places()`, `held()`; `limit()`, `max_amount()`, `characters()`, `carried()`, `catalogue()`, `add()` (insert or set amount).
- `research.AMMO` extended from the game data (`item_data.AMMO`): 24 types, ammo_mg cap 200; `research.ammo_key()`; CLI `ammo --set/--add` accept English names (`0:frag_grenade=max`).
- `inventory.max_quantity()`; `set_quantity` and `quantity_editable` use the game limit (fallback 99; unlimited -> 999; non-stacking items not offered).
- `weapon_add.variants()` / `unlock_variants()` + `KITS` in `weapon_add_data.py`: 121 named variants on 46 weapons, inserted as one record under the weapon (flag False).
- GUI: Pocket & tools page (nav page 13); Variants column and unlock buttons on the Weapons page. CLI: `items`, `weapons --variants/--unlock-variants`.

## v0.34
- `theme.py`: style sheet, `BrandMark` (painted logo), `NavTree`/`NavSection`/`NavItem` (collapsible sections, pages, sub-menus; `show_page(page, sub)`), `ChipBar` + `FlowLayout`, `CommandPalette`, `glow()`. `ui.py` keeps the v0.27 sheet and helpers.
- `app.py`: navigation tree drives the hidden logical `nav` list (page numbers unchanged; `nav_buttons[page]` are the tree buttons); `nav_pick(page, sub)` routes sub-menus and chips (Unlocks category, Collections group, Pocket/Tools/Storage); breadcrumb (`crumb`), `page_names`; Ctrl+K palette; Player model page (nav page 14: `refresh_model`, `filter_models`, `apply_model`).
- `character.py`: `models()`, `model_name()`, `current_model()`, `set_model()` (experimental); `_write()` uses a fixed sign per field (script copy signed) — fixes Jason -> Lucia switches.
- `ped_data.py` (generated by `research/name_search/gen_ped_data.py` from metapeds.#mt): 261 named ped models.

## v0.35
- `themes.py`: theme engine. `THEMES` (5 designs as token sets: colours, body/heading fonts, radii, letter spacing, upper-case headings), `CHARACTER_ACCENTS`, `TEMPLATE` (style sheet with $tokens), `build_style()`, `use()` / `CURRENT` for painted widgets.
- `theme.py`: colours read from `themes.CURRENT` (`C` maps old names to tokens); `STYLE` = default theme sheet.
- `deck.py`: `DeckView` (3D ring of page snapshots over a frosted backdrop; wheel/keys/click), `PageTurn` (3D transition), `frosted()`.
- `app.py`: ◐ theme menu (themes, accent follows character, 3D page turns; persisted in QSettings), `apply_theme()` (cached; re-applied by `update_state` so the accent follows the snapshot), headings remember their title for all-caps themes, `deck_cards()` / `open_deck()` (Ctrl+Space), `navigate()` wraps `navigate_core()` with the page turn, compact header icons.

## v0.36
- `map_reveal.py` + generated `map_data.py` (`research/name_search/gen_map_data.py` from game data 000271 and 000684): `found()`, `status()`, `reveal()`. Unknown entries are kept as they are.

## v0.37
- `challenges.py`: `GROUP_NAMES` (348D4BE2 = AchievementsSP, by JOAAT), `TRACKER_KINDS`, `describe()`, `trackers()` (the 132 non-story entries with the statistic each tracker counts, named via `stat_names_data`). `complete()` now also raises trackers of ChallengesCompleted · <group> / total (Story000 scope, count kind) that held the old counter (`_sync_trackers`), as the game did.
- GUI: read-only "Achievement and goal trackers" table on the Challenges page (`track_table`).

## v0.38
- `money_data.py` (generated by `research/name_search/gen_money_data.py` from `templates.pkl` + `item_data.LIMITS`): `CASH_SLOTS` (24 cash slots and limits), `BOXES` (44 money boxes -> cash slot, limit). `money.SLOT_CAPACITY` adds every game-data slot; empty boxes get their game capacity for display.
- `money.py`: stacked boxes (several cash rows, all slots known) scan row by row (`Account.stacked`) and are editable; big bank (`set_balance(..., big=True)`, `plan(..., big)`, `Account.maximum(.., big)`): checking up to `BIG_LIMIT` 999,000,000 via 1,500,000 rows (slot 33AFF5CF) in one DB44180C box, inserted in one `insert_group` call (game layout kept). Fixed: big-bank maximum capped at the limit, not the row capacity.
- GUI: "Big bank" checkbox on the Money page (`money_big`, `_money_big`, `_money_max`). CLI: `money --big-bank`; `info` says "note" instead of "READ-ONLY" for editable stacked accounts.
- `theme.FastTable` / `RowsModel`: model-backed table (only visible rows painted) used for the Stats page (`table(..., fast=True)`; `fill()` resets the model). Showing all 23,760 statistics: 5.7 s -> 0.04 s; an edit with the full list open: 0.5 s. Style sheets now select `QTableView` (covers both table kinds).
- `app.install_hang_watchdog()`: faulthandler prints all thread stacks to the console if the event loop stalls for 20 s (no file writes; inactive under pythonw).
- Money page labels stacked accounts "(stacked rows from another tool)" instead of "read-only".
- `theme.SearchCombo`: searchable dropdown (contains-match completer, entries carry their data, optional group filter); used for vehicle models (class filter), Scooter Bros, modifications, weapon parts, add weapon (type filter), game data tables (area filter). Fixed: a filter change now updates pages listening to the dropdown.

## v0.39
- Version bump for the post-v0.38 work above (save slots, searchable dropdowns, Scooter Bros, Game data, empty wallets, encrypted-save message, Stats freeze fix, FastTable, challenge tracker sync). `make_release.py` now takes the three newest README version sections automatically.
