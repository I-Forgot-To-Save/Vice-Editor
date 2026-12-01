"""Central index of observed save structures; deliberately conservative confidence levels."""
import json
from pathlib import Path
from jsav import load

REGISTRY = [
    ('D3F59A5E','B4BFEAB1','Inventory record identifier','integer array',1,'Stable owner/record pairs across samples; inventory.py, mapping.py','Read only'),
    ('D3F59A5E','C5730137','Parent lookup index','integer array',1,'Resolves against D558E4DA; mapping.py','Read only'),
    ('D3F59A5E','BE8E255C','Item hash','integer array',1,'JOAAT currency and ammo matches; inventory.py','Read only'),
    ('D3F59A5E','E3FEAD7A','Quantity candidate','integer array',2,'Currency and ammo matches; accounts.py, research.py','Experimental existing records only'),
    ('D3F59A5E','D558E4DA','Parent lookup table','integer array',1,'Parent references resolve in both snapshots; deep_mapping.py','Read only'),
    ('D3F59A5E','ABB1E011','Encoded table/row index','integer array',1,'(row << 4) | table code; mapping.py','Read only'),
    ('D3F59A5E','767F4A33','Auxiliary key/value arrays','object',1,'Parallel array lengths and uniqueness; deep_mapping.py','Read only'),
    ('D3F59A5E','62EDB0EF','Sorted hash list','object',1,'Sorted unique hashes; deep_mapping.py','Read only'),
    ('E528FE31','4E97DF33','Active character candidate','integer',2,'Matches player_jason/player_lucia and secondary copy; mapping.py','Read only'),
    ('EC2A7CE9','72F469E2','Secondary character candidate','integer',2,'Matches primary character value; mapping.py','Read only'),
    ('E528FE31','0C928991','Position candidate','object',2,'Matching vector in both copies; world.py','Experimental synchronized only'),
    ('EC2A7CE9','2118C848','Secondary position candidate','object',2,'Matching vector in both copies; world.py','Experimental synchronized only'),
    ('765FB4E3',None,'Calendar candidate','object',2,'Valid datetime and matching secondary copy; world.py','Experimental synchronized only'),
    ('5399D3F4',None,'Calendar and indexed world records','object',1,'Matching calendar and indexed tables; world_index.py','Calendar experimental; other data read only'),
    ('0635CBD9',None,'Composite-key tables','object',1,'Dictionary-index resolution; structural_research.py','Read only'),
    ('0635CBD9','50983A95','First hash dictionary','integer array',1,'Composite key index bounds; structural_research.py','Read only'),
    ('0635CBD9','592F1D24','Second hash dictionary','integer array',1,'Composite key index bounds; structural_research.py','Read only'),
    ('0635CBD9','E93457EA','Third hash dictionary','integer array',1,'Composite key index bounds; structural_research.py','Read only'),
    ('7E56D644','5405A4F4','Embedded payload CRC-32','integer',1,'CRC matches payloads; binary_research.py','Read only / export guard'),
    ('7E56D644','08CCB621','Embedded binary payload','byte array',1,'Section and checksum validation; binary_research.py','Read only'),
    ('940E954D',None,'Packed bitfield records','object',1,'Bit widths and padding; progression.py','Read only'),
    ('C5C89169',None,'Typed keyed variables','object',1,'Stable variable IDs; world_index.py','Read only'),
    ('9653B39D',None,'Duplicate-key JSON block','object',1,'Ordered duplicate keys; discovery.py','Read only'),
    ('56E4CF96',None,'Orientation vector candidates','object',1,'Unit-length orthogonal vectors; structural_research.py','Read only'),
    ('557E6AEF',None,'Indexed hash catalog','object',1,'Grouped references and index bounds; structural_research.py','Read only'),
    ('D78473BF',None,'Fixed state table','object',1,'Positional record comparisons; structural_research.py','Read only'),
    # v0.19 additions (confidence 2: cross-sample correlation, no controlled before/after save yet)
    ('D3F59A5E','12AE4287','Slot hash (slotid_*); money slot names encode box capacity','integer array',2,'slotid_currency_cash_5000/20000/95000/400000 resolve and match full quantities; money.py','Used for capacity bounds'),
    ('D3F59A5E',None,'Money box hierarchy account > box > currency_cash','object',2,'Both snapshots; game-created 400k savings box in autosave; public PS5 test of 500k/1M boxes; money.py','Experimental capacity-box insertion (opt-in)'),
    ('0635CBD9','92F37A48','Statistic IDs (262 checking, 265 cash, 274 cash+checking, 275 savings)','integer array',2,'274 == 262 + 265 per character in both snapshots; money.py','Synced on money edits'),
    ('0635CBD9','46BE9D78','Statistic character number (1/2 = inventory owner C0000002/C0000003)','integer array',2,'Wallet values match per character; money.py','Read only'),
    ('6296C122','1E1E8A08','Checking ledger (shared balance chain across characters)','object array',2,'Consecutive balances continue across owners; newest balance equals inventory total; money.py','Newest entry synced'),
    ('D3F59A5E','6EBBCCB1','Vehicle table (slotid_vehicle_N under garage_01 / vehicle_storage_personal)','object',2,'Slot and parent names resolved in both snapshots; names.py','Read only'),
    ('D3F59A5E','C500DDF4','Weapons and tools table (weapon_container / slotid_owned_weapons_0; slotid_tool)','object',2,'Slot and parent names resolved; names.py','Read only'),
    ('D3F59A5E','9098D12E','Wardrobe table (children of wardrobe)','object',2,'Parent name resolved; names.py','Read only'),
    ('D3F59A5E','1085013F','Character roots (slotid_character_0/1)','object',2,'Parents of ammunition rows; ammo.py','Used as parent for added ammunition'),
    ('7E56D644','08CCB621','Vehicle customisation record; section 7 = 8-character licence plate','byte array',2,'All payloads hold plate-format text in section 7; vehicles.py','Plate edits with CRC-32 recomputation'),
    ('7E56D644','5405A4F4','CRC-32 of the vehicle customisation record','integer',2,'zlib CRC-32 matches every payload; binary_research.py','Recomputed on plate edits'),
    ('D3F59A5E','D65B1F97','Vehicle row -> customisation record id (7E56D644/1B60404D)','integer array',2,'References resolve to payload ids; vehicles.py','Read only'),
    ('EC2A7CE9','98775F68','In-game clock as Unix timestamp (third clock copy)','integer',2,'Equals calendar fields with 0-based month in both snapshots; world.py','Synced on clock edits'),
    ('EC2A7CE9','EBEB1C7F','Real-world save time (Unix seconds)','integer',2,'2026-11-24/25 values one day apart in the two snapshots; world.py','Read only'),
    ('765FB4E3','BB64A995','Clock month, 0-based (0 = January)','integer',2,'Timestamp copy proves month = field + 1; world.py','Edited with 0-based conversion'),
    ('0635CBD9','450CE2F0','Stat 139: time played in ms per character (0 = total = 1 + 2 exactly)','integer',2,'Exact sum in both snapshots; total grows 4.6 h between saves; stats.py','Read only label'),
    ('6296C122','6D0BD92F','Ledger owner: C0000002 likely Lucia, C0000003 likely Jason','integer',2,'Owner rows carry the matching model hash in F0E40798; newest checking row owner = active character in both snapshots; money.py','Label only'),
    ('6296C122','F4A14422','Savings ledger','object array',2,'Newest balance equals savings total; money.py','Newest entry synced'),
    ('D3F59A5E','BE8E255C','Weapon attachment part id (record under the weapon attachment container)','integer',2,'Every attachment record in both snapshots has a part definition in game data; slot <-> part category one-to-one over 324 slots; weapons.py','Swap within category (v0.30)'),
    ('D3F59A5E','BE8E255C','Vehicle modification part id (main-table record under a vehicle)','integer',2,'All 110 kit parts in both snapshots belong to exactly one option list in game data; no vehicle holds a part twice or two parts in one slot; vehicle_mods.py','Swap within option list (v0.31)'),
    ('D3F59A5E','ABB1E011','Row order: preorder walk of the record tree; each table stored in walk order; root is its own parent','int array',2,'All 42 game-written groups in both snapshots; inventory_tree.check_walk','Insertion places records at the end of the parent subtree (v0.32)'),
    ('D3F59A5E','62EDB0EF','Per character: sorted weapon definitions in the owned-weapons slot','string array',2,'Grew 17 -> 44 as weapons were bought; every new weapon model joined it; weapon_add.py','Updated when adding weapons (v0.32)'),
    ('D3F59A5E','63B44F39','Record flag: True on records the game creates as default contents (attachment containers and default parts)','boolean',2,'627 of 641 template-default records True; weapons, cash, boxes, ammo, vehicle mods False','Written as the game does on insertion (v0.32)'),
]

FIELDS=('block','property','label','type','confidence','evidence','editing')

def registry():
    return [dict(zip(FIELDS,row)) for row in REGISTRY]

def observed(save):
    from jsav import walk
    out=[]
    for r in registry():
        h=int(r['block'],16); present=h in save.entries
        if present and r['property']:
            key='$0x'+r['property'].lower()
            present=any(key in path for path,_ in walk(save.block(h)))
        out.append({**r,'present':present})
    return out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive');p.add_argument('output');args=p.parse_args()
    result={name:observed(save) for name,save in load(args.archive).items()}
    with Path(args.output).open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
