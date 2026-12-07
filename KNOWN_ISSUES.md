# Known issues and limitations

The editor no longer labels edits "experimental" or warns before them (owner decision, v0.67). None of
its edits are console-verified; the risks of each are listed here. Undo works for every edit, and the original
save is never changed.

## Current save and transfer checks

- Raw save data editor (v0.74) applies no game rules: it only keeps each value's type. Changing values that other
  values depend on (counts, list lengths, checksums inside records) can make a save the game rejects.
- Bank history amounts (v0.74) change the account balance too; not console-tested.
- Checking above ~$1M (v0.76) is stored as extra $1,500,000 cash rows (up to ~1,432). The game kept 666 such
  rows in an owner save; more rows than that are not console-tested.
- Bank history Add entry (v0.76) numbers the entry one past the newest; where the game keeps its own next-entry
  counter is unknown, so a later game transaction might reuse that number. Not console-tested.
- Missions (v0.71) writes the parts every mission completion shares (tracker, completion record, progress). Each
  mission's own changes (its story-flow unlocks, script flags, news, world changes) are not written, so a mission
  marked done may not unlock what playing it would. Marking a finished mission active again has no game example.
  Not console-tested.
- Phone texts replace / delete (v0.72) have no before/after game example: a replaced message keeps the old one's
  flags (read state, sender) and its place in the conversation; deleted slots look like the table's empty slots. Bank history relabel / trim (v0.70) are not console-tested.
- Turbo, transmission, nitrous (v0.69): only stored garage cars whose model the editor knows (others are explained in
  the dialog). Save Garage reports the same three working on PS5; not tested by us.
- Grant garages (v0.69) writes the records a purchase leaves but not the $0 Real Estate ledger line; not
  console-tested. Safehouses, impound lots, edition garages and 5 garages seen only in a modded save are not offered.
- Repair Jason's house (v0.68) writes exactly what the game wrote in the owner's before/after pair, but the
  repaired house has not been loaded on console from an edited save yet. Lucia's relationship bonus from the
  repairs is not added.
- Rainy day fund (v0.68): the game data gives this box no cash limit; the editor caps it at $1,000,000. A large
  amount has not been loaded on console.
- Trophies (v0.67) set only the save progress behind a trophy; whether and when the game awards the PlayStation
  trophy from it is not console-verified. Personal Best (strength 4) is experimental.
- Unlock all clothing (v0.67) is experimental: each row matches what the game writes, but a full wardrobe has not
  been loaded and re-saved on console by us. Save Garage reports a similar full set showing in game (PS5, 30 Nov).
- Discover vehicles (v0.67) is experimental. Page membership comes from Save Garage's research and matched 131 of
  132 page counters in our saves; edition/pack vehicles and 3 vehicles with uncertain names are never added.
- Wear the vest (v0.67) needs a vest in the wardrobe (a vest kept only in a locker is refused).
- Missed events (v0.67): reported to work on a Chapter 3 save; whether later chapters re-open it is unknown.
- Repair body (v1.48): writes the body value the game-written saves hold (4 x strength + weight). Save Garage's same
  repair is not PS5-tested yet; whether the body then changes with the gym and eating again is still to be seen.
- Call in with the phone (v1.48): adds a new garage car with a road model and the aircraft's record, the shape Save
  Garage tested on a PS5; its preset (none) and serial come from the road car, not the aircraft. Untested with ours.
- Saved Outfits take masks off when worn (Save Garage PS5, 6 Dec 2026); masks stay on when an outfit is worn from a car
  trunk in the game. Don't
  open the garage door where it is parked (it can clip and explode); a wheelchair called this way crashed a game.
- Plates (v1.48): many car records hold a fixed plate part; the game shows that part's plate over any plate written.
  Setting a plate (and Insert vehicle) takes it out, as Save Garage tested on a PS5 Pro. We know 768 such parts from
  the game data; Save Garage counts 923, so a plate can still revert on a car holding one we don't know yet.
- Vice reads JSAV v3 and supported game-level ASAV. It can rebuild an edited slot’s game-level wrapper and synchronize its `chives.dat`. A decoded JSAV slot needs an original ASAV template for ASAV export.
- Save slots and Import summary show companion identity and header checks. Verify re-encryption return compares the separately decoded return with the export.
- When re-encrypting with a save service, the New Account ID must equal the Previous Account ID it shows; a different ID makes every file fail to load, including untouched settings.
- PS5 container encryption and in-game loading require a console round trip. Earlier returns padded manual ASAV files past their declared length, and those slots failed to load. Validate the returned archive and check the intended slot in game.

## Historical notes

- v0.65 cheat unlocks: older versions added cheat ids to the unlock list without a matching state, leaving two lists
  that must be the same length unequal; the only console copy like that was corrupt. v0.65 sets the unlocked state bit
  in place instead, refuses to edit saves already damaged this way, and refuses any export that unequalizes
  side-by-side lists. The fixed method still needs a console test with this editor.
- v0.65 experimental: Push past max (health / armour 1,000, pocket items 999), vehicle spaces, vehicle share codes and
  Insert from code, Wear this outfit. Another editor reports that cars it added could not be modded or refuelled.
- v0.65 clothing names are built from the game's internal garment codes (style and colour are numbers, not in-game
  colour names); body and base-layer pieces without a code show as "Unnamed piece".
- v0.63: Clear police heat is experimental: it writes the idle shape the game uses, but what each heat entry means
  (wanted level vs. area heat) is not proven, and it is untested on a console.
- v0.61 IMPORTANT: manual save slots (SARC0000-SARC0014) come back "corrupt" after re-encryption, even with no edits at
  all. Every manual slot the game writes is exactly the size its header declares; slots rebuilt by the re-encryption
  service keep the old file size and are zero-filled, and the game rejects them. The autosave (memory.dat) is padded
  by the game itself, so it survives. Until the service fixes this: make your edits in the autosave, load the
  autosave in-game, then save to a manual slot from the game (Export > Autosave ZIP for console does the export).
  Re-encrypting a whole ZIP rebuilds every slot, so it can corrupt all manual slots on the console.
  Verify re-encryption return warns about wrongly sized slots.
- v0.61 collectibles: the trading-card counter is now kept in step with the cards marked found. The general
  collectibles counter also counts pickups stored elsewhere, so it is left unchanged.
- v0.61 challenges: completing a challenge now clears its progress tracker the way the game does, which fixes
  challenges that looked unfinished after earlier edits (complete them again to repair).
- Heal wounds & blood sets values the game has not yet been seen
  writing.
- v0.35 Deck and page turns are painted from page snapshots: they show each page as it was last laid out. Fonts per theme (Bahnschrift, Georgia, Cascadia Mono) come with Windows 10/11; elsewhere Qt substitutes a similar font.
- v0.33 weapon variants are unlocked, not selected: pick the look in game. 9 of the 130 named variants are not offered (their weapon template has no single variant slot).
- v0.33 pocket items and tools are inserted the way the game does (9 of 9 reproduced), but untested on a console. Some pocket items are story items (letters, cards, awards); giving them early may confuse missions. Limit -1 (unlimited) is capped at 999 by the editor.
- v0.32 weapon adding inserts new records (rule 3: opt-in, experimental). It reproduces the game's records for plain weapons but has not been loaded on a console; reward-kit versions (e.g. San4San weapons) are not offered. Weapons arrive unequipped and without ammunition. The owned-weapons list may have a limit the game enforces that is unknown. Saves changed by other tools that mix signed and unsigned ids are refused.
- v0.31 vehicle modifications are structure-checked only. Options are the other entries of the game list that holds the fitted part (from the binary vehicle metadata, read by record layout, not by a decoder); individual options have no names, and "n of N" is the game file order, which may differ from the in-game menu. Changing a car's model (v0.28) leaves its old modifications in place.
- v0.30 weapon parts are structure-checked only. Choices are parts the weapon definition lists as compatible (or any finish/wood tone), not parts you have unlocked; the game may ignore or reset them. Part type labels are inferred from the part names. Parts without an in-game name are offered too since v0.65, labelled from their internal name (e.g. "Barrel regular 01 (no in-game name)"). One sample weapon has two parts in one slot; such slots stay read-only.
- v0.28 editors (unlocks, collections, character switch, car swap, item amounts) are structure-checked only. Unlocking story-flow entries or completing collections may surprise the game's scripts; keep the original save. Item amounts: since v0.33 the game's own stack limits apply (99 only where the game data has none).
- Missions cannot be completed or reset: the tracker (940E954D) is mapped but the meaning of its state bits is unknown, and the story-flow graph (D9851844) has no names. The Missions and activities report is read-only.
- Player model: any of the game's ped personalities can be written (very experimental); the game checks for Lucia or Jason in many places, so another model may reset, misbehave or fail to load.
- The v0.27 interface was checked with offscreen renders and the real-Qt test; it has not been tried at other DPI settings or very small windows. The sidebar icons are Unicode symbols and depend on the Segoe UI Symbol font (present on Windows 10/11).
- Purchase events (v0.26) are runs of consecutive record identifiers. Two actions done back to back can merge into one event, and one action can touch both characters (e.g. a weapon kit granted to Lucia and Jason). Pair events with your list by reading them, not blindly.
- In-game names (v0.25) are the game's English display text for the exact hash; they say what an item is called, not what editing it does. Clothing has no display text; v0.65 names garments from their internal codes.
- Names: game-data names identify items, not their gameplay effect. "(inferred)" names rest on a 32-bit hash match plus context and could be coincidences. Some vehicle models and body pieces remain unnamed.
- Vice can rebuild supported game-level ASAV and Chives wrappers locally. PS5 container encryption and resigning are separate, and console loading has not been verified.
- All gameplay modifications remain experimental; structural read-back cannot establish game semantics.
- New Game Plus and mission completion are not supported. Bank increases above the game's limits, item and weapon injection, vehicle insertion and progression unlocks are experimental.
- Undo/redo covers staged changes only; inline forms must be staged before leaving. Discarded drafts and in-memory history are not persisted between sessions.
- v0.24: edits live only in memory until exported. A crash or power loss loses unexported work (there are no recovery checkpoints any more). Export often.
- v0.24: two windows can open the same save; each keeps its own copy in memory (no lock).
- Before v0.24, original backups were created before exports; they do not include staged work. Backups are retained locally until manually removed, and may contain sensitive save metadata. No recovery browser or automatic retention policy yet.
- Some research operations remain synchronous. Background operations are not cancellable in the current preview.
- POSIX output publication requires hard-link support. Windows uses exclusive rename, not tested here. Filesystem errors fail closed; use a compatible local disk.
- Raw JSON modifications may pass structural validation but break unknown gameplay dependencies. Duplicate-key blocks remain read-only.
- Registry is an initial set of documented properties, not a complete map of the game.

### v0.18 recovery
- Checkpoints contain local decrypted staged content and drafts. Do not share the sessions directory. Opening without recovering starts a new editing session; subsequent checkpointing may replace/remove the previous checkpoint.
- Undo history is not persisted; recovered staged blocks are grouped into one undo transaction (subject to history size budget).
- Checkpoint writes and restore validation are synchronous. A crash before the one-second debounce expires can lose the most recent changes. Multiple instances editing the same source can overwrite the same checkpoint.
- Inline unstaged money/ammo/world forms are not checkpointed; stage these before leaving. No full backup-manager GUI yet.
- GUI runtime remains untested in this environment; console acceptance remains unverified.

### v0.19
- Capacity-box insertion is opt-in and unverified by this editor on a console. Public PS5 reports cover checking ≤ 1,985,000 / savings ≤ 2,000,000 on a chapter 2 save. Other chapters, game updates or the second checking tier (empty box 0x00FC0216 in the autosave, capacity unknown) may differ.
- The 15,000 capacity of checking box 0x26457C8E (slot 0x006854CF) is inferred from a full sample, not resolved from its slot name.
- Mirror sync updates only values that equal the old balance. A stale per-character stat (the other character's last-seen checking balance) is deliberately left alone. The log shows what changed.
- Character 1/2 ↔ Jason/Lucia is still not established.
- Workspace export targets the decrypted folder layout produced by current PS5 decrypt services. It has been checked structurally only.
- Checkpoints written by v0.18 restore normally; restored blocks are re-serialised in the v0.19 game format.

### v0.20
- Lucia/Jason labels rest on correlation in two snapshots, so they are marked "likely".
- A stale lock left by a crashed session triggers the same takeover prompt as a live second window.
- Added ammunition types are not tested in game. ammo_mg has no observed cap, so its maximum is the largest quantity seen in the open save. (v0.33: the game data gives 200.)
- Raw statistics edits can contradict values the game recomputes.
- Backups made before v0.20 have no recorded original name.

### v0.21
- Plates (v1.45): the save holds each plate once (every block searched). The game keeps a new plate only on a car parked
  in a garage spot whose record holds just the plate and a real plate (Save Garage, PS5); other cars are refused with a reason.
- Two records in the samples share the plate "BOB  RU", which may be a default or template plate.
- One stored vehicle has no customisation record, so it has no plate to edit.
- Saves whose clock was edited with v0.18–v0.20 have a month one higher than intended, and their timestamp copy disagrees. v0.21 flags the disagreement when it reads the clock. Setting the clock again in v0.21 repairs it, because a clock edit rewrites all three copies.

### v0.37
- Achievement and goal entries in block 3000010D have no titles: the platform achievement names are not in our research data, and the two other groups (E7C89BFD, D6D53427) have no name in any harvested string. They are shown with their id and tracked statistic, read only.
- Some tracker references stay unnamed (e.g. base 2315AF12 with item Bicycle, E37DF98C). Trackers are not mirrors of their statistics in general (distances and streaks are counted in windows), so they are never synced except the ChallengesCompleted ones.
- Before v0.37, completing challenges left the achievement trackers of ChallengesCompleted at the old count. Completing any further challenge in v0.37 does not repair trackers that were already behind (they only move when they hold the old count).
- Money stays read-only on saves with tool-made cash layouts (e.g. 666 rows in one box), although the owner's 2026-11-26 save shows the game loads and resaves that layout. A repair / big-bank mode is queued.
- Map: 86BAC1F1 is a real but gated area (v0.38: Reveal leaves it for the game). 39800FAC, seen in tool-edited full maps, is a zone from a different game list (gameshapes 002411, 124 zones) and is not added.

### v0.38
- A stacked account cannot go below $1 per row (e.g. 666 rows -> minimum $666); rows are never deleted.
- Stat 262 ("checking, last seen") in the game-resaved save stayed near 1.2M while checking was 998M, so the game does not enforce it; the editor still updates it only when it equals the old balance.
- Fixed in v0.38: the editor froze ("Not Responding", ~150 s) after an edit on the Stats page, because big tables were refilled cell by cell with column auto-sizing. Large lists (all 23,760 statistics) still take a few seconds to refill; a model/view table would remove that.
- v0.40 vehicle swap to tanks, aircraft, boats and service vehicles changes only the model id of a stored car. Whether the game spawns a non-road vehicle from a garage or Scooter Bros is unknown (a tool-made Rhino Tank sits in a garage in `(2).zip`, origin and in-game result unknown). Modifications fitted for the old car stay on the record.
- v0.40 ammo: 7 of the 32 ammo types have no known name ("Ammo item XXXXXXXX"); some have a cap of 1 and may be mission items.
- v0.40 outfits: clothing ids come from a catalogue shared with every NPC; pieces made for other bodies may be ignored, look broken or be removed by the game. Piece types are taken from the game's kit data and match the game for ~97% of pieces seen. The worn clothing (CABBE057) is not edited: an edit to the outfit being worn shows once it is re-selected in the wardrobe, if at all.

### v0.78
- Stunts › Every stunt: no game save holds a whole stunt type done, so a full set is unproven. Map discovery bits are
  set in the stunt records the save already has; a stunt type you have never started has no record and keeps its
  found counter. The stunt-jump record has 130 bits for 129 known stunt rows, so "found" can read 130.
- Under-the-bridge and knife flights cannot be told apart in the save; newly done ones count as under-the-bridge
  until its 202 are full.
- Relationship max clears relationshipLocked/Disabled; Save Garage reports it holds until the final mission is replayed.
- Southside Storage (v0.79): its records come from another player's game-written saves (listed by Save Garage),
  not from ours; same shape as every other garage. Granting it does not complete the 1010 murals task itself.
- Robberies (v0.80): vaults (VAULTS HIT) and fast food joints are not written; Smash 'n' grabs reads 35 of 34
  after Everything (jewelry 20 + pawn 15; which one the game leaves out is unknown). Convenience counters move by
  what was newly flagged (the game's count runs 1-2 above our 71 known stores).
- Story-flow unlocks (v0.82): setting an unlock_flow_ entry by hand ahead of the story can keep that task from
  starting (likely seen with Streetart 1010 and the 1010 murals). Bulk unlocks skip them.
- Criminal profile (v0.83): +4 read as Professional for Jason on a PS5; Lucia kept Irredeemable in that test (the
  story seems to hold hers).
- Map visits (v0.84): marking regions visited is from game saves and a PS5 report (Save Garage); whether the game
  awards the map trophy on load or only on entering the region left is not confirmed for our edit.
- Collectibles (v0.85): doubloons/meteorites marked found are not added to the pockets (no game stack that large
  seen); the Ahol map category is not completed; meteorite BB37D528 (listed twice) is left as it is.

## Cheats before the ending (v0.94)
- Not yet confirmed on a console with our build. It sets bit 2 of the story-complete marker (Save Garage's edit). If the
  cheats still don't appear, the next thing to try is the full value the game writes at the ending (15).
- The marker is shared, so menus meant for after the story may also show.
- Using a cheat turns off trophies and saving for that play session (the game's own rule).

## Raul's call fix and tracker removal (v0.95, v0.96)
- Raul's call fix: reported working on PS5 by two players; no stuck save of ours to try it on.
- Tracker removal: tested on PS5 by Save Garage users; not yet with our build.

## Interface (v1.01 - v1.20)

- Controller support needs the optional `pygame` package (in requirements.txt); without it the editor runs with
  mouse and keyboard only. Pad navigation was tested with simulated button presses only; other
  pads use generic button names.
- Focus mode (F11 / View) hides the menus until you press F11 / View again or click **Show menus**; it is remembered
  between runs (v1.28).
- Styles use fonts that come with Windows 10/11 (Impact, Segoe UI, Bahnschrift, Cascadia Mono); elsewhere Qt picks a
  similar font, and the bigger headings may wrap differently.
- Collections, Stats, Challenges, Completion, Scooter Bros, Save slots and World & location keep the older layout
  (list plus buttons) rather than the list-and-panel screens.
