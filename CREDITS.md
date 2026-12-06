# Credits

Vice Save Editor is written by iforgottosave. It contains no code from other editors. Some names and format facts
were checked against these public projects; every name the editor uses is verified against the hash in the save.

- **GTA VI hash database** (NotHGM/gta6-hash-database) – names for stats, items and save fields.
- **Save Garage** (NotHGM/save-garage, GPL-3.0) – identifier names; documented rules for inventory rows and the cheat
  unlock state (credited there to EizoVoid's GTA-VI-61-CheatCodes-Unlocker, tested on a PS5). v0.67: the trophy list,
  vehicle compendium pages and names, the garment catalogue, the worn-vest rule and the missed-event post (method by
  eversi1ver and a GTA forum post); each was re-checked against game-written saves before use.
  v0.81: the game's own item, garment and vehicle names (its item database text) as listed in Save Garage's
  engine/gamenames.py and engine/garmentnames.py ('game' and 'tested' rows only), via devtools/build_game_item_names.py.
  v0.91: on-screen text for social posts, news headlines, accounts and places (textlabels.py).
- **Neon Tide** (NeonTideVI/neon-tide, GPL-3.0) – garment codes (clothing names) and the list of special-vehicle
  presets, which it credits to the SixStarMods vehicle list.
- **Earth Onions – GarlicSaves and GarlicTransfer** – the PS5 save decryption / re-encryption service and the transfer
  tool used to move saves to and from the console. Without them there would be no saves to edit.
- **alfizari** (GTA VI save tool, GTA-6-Save-decrypt) – the ASAV / JSAV decryption and encryption: cipher key,
  counter, integrity-tag states and header checksum seed. The editor's ASAV reader and writer (asav.py) use them.

Grand Theft Auto VI is a trademark of Take-Two Interactive. This is an unofficial fan tool, not endorsed by Rockstar
Games or Take-Two.
