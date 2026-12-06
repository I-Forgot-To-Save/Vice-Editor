"""Built-in JOAAT name dictionary for inventory items and slots.

Every name here was confirmed by hashing a candidate and matching a hash present in the supplied saves.
KNOWN: earlier research; GAME_DATA: literal strings in our research data; INFERRED: dictionary matches checked against save context
(or, for slotid_currency_cash_500000/1000000, by public PS5-tested research). Names are labels only;
they do not by themselves establish gameplay semantics. Extend with Inventory > Export CSV dictionaries.
"""
from jsav import joaat

KNOWN = (
    'ammo_mg',
    'currency_container_wallet',
    'slotid_owned_weapons_0',
    'vehicle_storage_personal',
    'ammo_pistol',
    'ammo_revolver',
    'ammo_rifle',
    'ammo_shotgun',
    'ammo_smg',
    'ammo_sniper',
    'bank_checking',
    'bank_savings',
    'character',
    'currency_cash',
    'garage_01',
    'garage_02',
    'player_jason',
    'player_lucia',
    'slotid_ammo',
    'slotid_character_0',
    'slotid_character_1',
    'slotid_currency',
    'slotid_currency_cash_1000000',
    'slotid_currency_cash_20000',
    'slotid_currency_cash_400000',
    'slotid_currency_cash_5000',
    'slotid_currency_cash_500000',
    'slotid_currency_cash_95000',
    'slotid_currency_cash_container',
    'slotid_document',
    'slotid_garage',
    'slotid_garage_container',
    'slotid_none',
    'slotid_pocket',
    'slotid_property',
    'slotid_safehouse',
    'slotid_tool',
    'slotid_vehicle_0',
    'slotid_vehicle_1',
    'slotid_vehicle_13',
    'slotid_wardrobe',
    'slotid_weapon_container',
    'tool_crowbar',
    'tool_screwdriver',
    'wardrobe',
    'weapon_container',
)


# Names found as literal strings in the game's own data files (v0.23; two garage properties from story-pack metadata in v0.27), then matched to hashes present
# in the supplied saves. Sources: the game's discoverable-collection lists,
# damage/damagecleanlinessdata.meta, plus two .#mt metadata files (see RESEARCH.md). Format facts only; no game data is bundled.
GAME_DATA = (
    'ammo_launched_spear',
    'ammo_marksman',
    'ammo_sporting',
    'property_oceanbeach_garage_sb_03',
    'property_starlet_garage',
    'tool_cutoff_tool',
    'tool_dyepack_jammer',
    'tool_key_cloner',
    'tool_slim_jim',
    'tool_snap_gun',
    'vehiclepreset_dominator_cmp_kolt_abandoned_hotel_preset1',
    'vehiclepreset_dominatorbuggy_pv_preset1',
    'vehiclepreset_elegy_csc_streetracer_postmod_preset1',
    'weaponkit_autorifle_assault_reward_s4s_01',
    'weaponkit_autorifle_battle_reward_guardia_01',
    'weaponkit_autorifle_carbine_reward_cmp_wpnex_02',
    'weaponkit_pistol_military_bonus_jason_01',
    'weaponkit_pistol_polymer_bonus_lucia_01',
    'weaponkit_pistol_polymer_reward_ptt_01',
    'weaponkit_pistol_polymer_reward_s4s_01',
    'weaponkit_revolver_civilian_character_donnie_01',
    'weaponkit_shotgun_auto_reward_fchapter_01',
    'weaponkit_smg_heavy_reward_kolt_01',
    'weaponkit_smg_tactical_cmp_goods_01',
    'weaponkit_sniper_hunter_mission_collehunt_01',
    'weaponkit_tacrifle_sporting_reward_kfish_01',
    'weaponspec_autorifle_assault_default',
    'weaponspec_autorifle_assault_short',
    'weaponspec_autorifle_battle_default',
    'weaponspec_autorifle_bullpup_default',
    'weaponspec_autorifle_carbine_default',
    'weaponspec_autorifle_special_default',
    'weaponspec_heavy_combatmg_default',
    'weaponspec_melee_knife_default',
    'weaponspec_pistol_civilian_default',
    'weaponspec_pistol_military_burst',
    'weaponspec_pistol_military_default',
    'weaponspec_pistol_polymer_auto',
    'weaponspec_pistol_polymer_default',
    'weaponspec_pistol_service_default',
    'weaponspec_pistol_tactical_default',
    'weaponspec_revolver_civilian_default',
    'weaponspec_revolver_compact_default',
    'weaponspec_revolver_heavy_default',
    'weaponspec_revolver_long_default',
    'weaponspec_revolver_magnum_default',
    'weaponspec_shotgun_auto_default',
    'weaponspec_shotgun_combat_default',
    'weaponspec_shotgun_double_default',
    'weaponspec_shotgun_pumpaction_default',
    'weaponspec_shotgun_pumpaction_short',
    'weaponspec_shotgun_sbs_default',
    'weaponspec_shotgun_sbs_short',
    'weaponspec_smg_assault_default',
    'weaponspec_smg_combatpdw_default',
    'weaponspec_smg_compact_default',
    'weaponspec_smg_compact_short',
    'weaponspec_smg_heavy_default',
    'weaponspec_smg_machine_default',
    'weaponspec_smg_micro_default',
    'weaponspec_smg_tactical_default',
    'weaponspec_sniper_country_default',
    'weaponspec_sniper_heavy_default',
    'weaponspec_sniper_hunter_default',
    'weaponspec_sniper_service_default',
    'weaponspec_tacrifle_carbine_default',
    'weaponspec_tacrifle_hunting_default',
    'weaponspec_tacrifle_marksman_default',
    'weaponspec_tacrifle_sporting_default',
    'weaponspec_thrown_bomb_default',
    'weaponspec_thrown_flashbang_default',
    'weaponspec_thrown_grenade_default',
)

# Inferred (v0.23): dictionary candidates (prefix + word + number) whose 32-bit hash matched a save hash AND whose
# position in the save agrees with the name (e.g. slotid_wardrobe_* only on Wardrobe records). JOAAT is 32-bit, so a
# coincidental match is possible; these are shown with "(inferred)" in the GUI.
INFERRED = (
    'container_locker',
    'currency_container_wallet_001',
    'garage_impound_01',
    'garage_impound_02',
    'slotid_banks',
    'slotid_hair_style',
    'slotid_locker',
    'slotid_registration',
    'slotid_vehicle_storage',
    'slotid_wardrobe_bag_02',
    'slotid_wardrobe_eyewear',
    'slotid_wardrobe_footwear_01',
    'slotid_wardrobe_footwear_02',
    'slotid_wardrobe_headwear_02',
    'slotid_wardrobe_headwear_03',
    'slotid_wardrobe_necklace',
    'slotid_wardrobe_phone',
    'slotid_wardrobe_piercing',
    'tool_police_scanner',
    'weaponspec_unarmed_default',
)

# In-game display names (v0.25): English text from the game's own text tables (american_final and the story pack's
# English table) whose key is exactly the item hash stored in the save. Only hashes that occur in
# the sample saves are listed. These are what the game shows (e.g. "Dominator", "Klose K17"), not internal identifiers.
GAME_TEXT = {
    0x00E292B5: 'GRX 556',
    0x016F1802: 'Candybox Milk Chocolate',
    0x01B42DD9: 'Kozlov Hind',
    0x01CE1635: 'Standard',
    0x02874CE7: 'Parachute',
    0x0574A516: '8" Heavy',
    0x06210773: 'Vitality Manifestick',
    0x0662F5F3: 'DacityCoin',
    0x0671660D: '10" Short',
    0x08BD7232: 'Saved Outfit 1',
    0x08EBCE6B: 'Dark',
    0x098AF602: 'Todd - Blue',
    0x09C25673: 'Dark',
    0x0BFAB262: 'Eris Fresh DSG',
    0x0CB1AC53: 'Kingfishers W-22',
    0x0D05319F: 'Assault Rifle Ammo',
    0x0F893530: 'Dark Chestnut Brown',
    0x0FBFDA6F: 'Small Game Rifle Ammo',
    0x0FD29421: 'Small Saltwater Lure',
    0x11B52F05: 'Adrenaline',
    0x137C39E6: 'Wyman Tow Service Card',
    0x13A8DC79: 'Fortune & Son Laird 350',
    0x173639CA: 'Kozlov Muzzle Brake',
    0x1AE3C596: '4.5" Short',
    0x1B00D542: 'Logger Beer',
    0x1B501757: 'Saved Outfit 2',
    0x1CDD313E: 'Hillinger Heathen',
    0x2144350E: 'Frag Grenade',
    0x241C85A2: 'Wortham W-10',
    0x24E8FFC5: 'Blitz Berry Smoothie',
    0x25EAE03C: 'Sticky Bomb',
    0x2734929A: 'Kolt & Associates Vatra',
    0x276D19EB: '16.5" Standard',
    0x28B9713F: 'Male',
    0x298D4E30: 'Duke 556',
    0x2BEDA44A: 'Fuel Tank Protein Bar',
    0x2C2966C9: 'Tactical',
    0x2C9435B6: 'Macizo Cigar',
    0x2CCAA71E: '16.5" Long',
    0x2D06662E: 'Zombix',
    0x2F824957: 'Fairview FF-SR',
    0x306775F6: 'Meteorite Bar',
    0x321A31CE: 'Pink-Blonde Ombré',
    0x33369E6D: '4" Standard',
    0x34AB35E4: 'Right Wing - Red',
    0x36122A02: 'Tropical',
    0x362C337E: 'Girardi ES9',
    0x3777650F: 'Black',
    0x381809F8: "'55 Stanier",
    0x38586BE1: 'Pure Manifestick',
    0x38AA25DF: 'Marked Bills',
    0x39DDC11D: 'Standard',
    0x3A7F4DE1: 'Shrewsbury Drifter',
    0x3ADA1B5B: '16.5" Standard',
    0x3ADCAB33: 'Painkillers',
    0x3B209582: 'Deever Tech DSG',
    0x3C9C3511: 'Cigarettes',
    0x3CE7154A: 'Anthony Ross - Silver',
    0x3DB03763: 'Shrewsbury SM-69',
    0x3F69A34E: '8" Standard',
    0x3F9C09B6: 'Sprunk Soda',
    0x409C5E6D: 'Tactical',
    0x40C2BFB8: 'Wortham WCR1',
    0x41559EC9: 'Flash Hider',
    0x42A2194A: 'Schlamm DW-9',
    0x449BB9D2: 'Flash Hider',
    0x4585125A: 'Cut-Off Tool',
    0x47E8B229: '19" Standard',
    0x49162828: '5" Standard',
    0x4A54C2BB: '18.5" Standard',
    0x4C8209B3: '18.5" Standard',
    0x4C98087B: 'Sniper Rifle Ammo',
    0x4E2D2C4C: '9" Standard',
    0x4FCD4837: '10.5" Standard',
    0x52B9BAA4: 'Standard',
    0x54C2FBEF: 'Dark',
    0x5595784F: 'Unarmed',
    0x559C7B9F: 'Protein Shake',
    0x5694B416: 'Wortham W-22',
    0x5875B5DC: 'Klose K17',
    0x58A6DAA2: 'Klose K17 MCD',
    0x58B67D62: '2" Standard',
    0x590FF684: 'Bocadillos Chips',
    0x599A84FE: 'Duval Signature ES9',
    0x5A9A00A4: 'Workout Wear',
    0x5C01FDA8: 'Blake Balls - Silver',
    0x5DD5E66D: 'Kozlov KZ-59',
    0x5EA6E528: 'BZI Vatra',
    0x62315124: 'Kozlov KVGA-12',
    0x63701876: 'Duke 1922',
    0x63900E61: 'Duke Mustang .357',
    0x64356159: 'Revolver Ammo',
    0x644E96CB: '7" Standard',
    0x65750FB3: 'Nightwear',
    0x68F95D4F: 'Flash Hider',
    0x69BC5388: 'Rainé Water',
    0x6AA1343F: 'Machine Gun Ammo',
    0x6B992EEE: 'Hunting Knife',
    0x6C7D23B8: 'SMG Ammo',
    0x6EE185AC: 'Mason & Keen Longshot',
    0x70092165: 'Hillinger Flash Hider',
    0x70CB9AF5: '18.5" Standard',
    0x71014384: 'Standard',
    0x71DD7121: 'Dynamix Fitness membership',
    0x7332AB2E: 'Underwear',
    0x73C0E6BD: 'Fortune & Son Gorse 425',
    0x73E9E610: 'Full Auto',
    0x743D4F54: 'Pistol Ammo',
    0x74D97430: 'eCola Soda',
    0x7521F812: 'Restore Bodywork',
    0x76C78D85: 'Flash Hider',
    0x77080F3E: 'Wortham W-14',
    0x785B097B: 'Speargun Ammo',
    0x78A77DF0: '26" Standard',
    0x78F78BAD: 'AdB PD-90',
    0x796A1F2A: 'Hawk & Little Morgan',
    0x79E5735B: 'Final Chapter KVGA-12',
    0x7ADE4A3F: 'Medium Saltwater Lure',
    0x7BCB8955: 'Tactical Rifle Ammo',
    0x7C407083: 'Cash',
    0x7D1A8FB8: '13" Short',
    0x7D4A0AD6: 'Bryson Powers - Standard',
    0x7E417C7C: 'Restore Tires',
    0x7F0AF9FE: 'Prybar',
    0x7F5C15BE: '12.5" Short',
    0x80718941: 'Key Cloner',
    0x817F229B: 'Zhang Wu Type 9',
    0x818F19BC: 'Caminos Signature K17',
    0x82ACE2D4: 'Flash Grenade',
    0x83675BCE: 'Hairy Chest',
    0x84E508BA: 'Swimwear',
    0x8642D967: 'Dye Pack Jammer',
    0x86C4F67D: 'Coke Baggie',
    0x88099F20: 'Victor Maravilla - Standard',
    0x887FFEF8: 'Harley - Standard',
    0x893F984B: 'Dominator',
    0x8C1C772F: "'67 Dominator Buggy",
    0x8C28C2EC: 'Demario Richardson - Gold',
    0x8C703474: 'Stash Bag',
    0x90083D3B: 'Shotgun Ammo',
    0x917CB083: '22" Standard',
    0x91A7607C: '6" Standard',
    0x91BD3041: 'Penumbra',
    0x9377E92E: 'Girardi Compensator',
    0x94D17B46: '5" Standard',
    0x97E22C2F: 'PTT Youngin$ K17',
    0x98C9086D: 'Pet Snacks x10',
    0x998F165B: 'Deever Tech Tactical',
    0x9AAA64AC: 'Flash Grenade',
    0x9ADAC390: '26" Standard',
    0x9B083A9C: '11" Standard',
    0x9B13BCEB: 'Restore Wheels',
    0x9B4BD939: '6" Standard',
    0x9B877501: 'Vom Feuer VF5',
    0x9FCAD864: 'Schlamm DRX',
    0xA0F6D6A7: 'Scorpio Nipper .38',
    0xA140AD7E: '28" Standard',
    0xA15E194B: 'Relay Box',
    0xA1DE5A95: 'Joint',
    0xA4C51AAE: 'Girardi Super400',
    0xA4DC89F1: 'Neon Pop',
    0xA563F4ED: 'Thread Cap',
    0xA8B4C17A: 'Lavazas Beer',
    0xA96D4140: 'Scorpio Akulus',
    0xAAED2F06: '16" Standard',
    0xACBF3E81: 'Hillinger M306',
    0xAE1B4DDC: 'Kyle Lewicki - Teal',
    0xAEEEB143: '24" Standard',
    0xB0942FB7: 'Hawk & Little .38',
    0xB1A3C751: 'Slim Jim',
    0xB371B958: 'Vom Feuer VF-G1',
    0xB3ABEFDD: 'Cheek Riser',
    0xB46F4EFE: 'Girardi ES18',
    0xB4F613BD: 'Long',
    0xB6332257: 'Blitz Green Smoothie',
    0xB7AF74ED: '16" Standard',
    0xB9B8643E: 'Girardi Foregrip',
    0xC0BDD838: 'AdB Flash Hider',
    0xC24E18BF: 'Frag Grenade',
    0xC2AF49A0: "Flaming O's Chili Chips",
    0xC470AE9D: '18" Standard',
    0xC7B2D735: 'Screwdriver',
    0xC81450E7: 'Bespoke',
    0xC8DB537A: 'San4San K17',
    0xCBBC1170: 'Police Scanner',
    0xCCCA787D: 'Fishing Rod',
    0xCDBA5E7A: 'Pistol',
    0xD083DFC2: 'Wortham Flash Hider',
    0xD1882243: 'AdB M350',
    0xD20C3144: 'AdB FRA',
    0xD2B0E851: 'Natural',
    0xD2E3FFEC: 'Standard Choke',
    0xD2F842E1: '7.5" Long',
    0xD43AD209: 'Restore Interior',
    0xD5F56270: "'70 Ganado",
    0xD6587A06: "Donnie's H&L .38",
    0xDB385B42: '4.5" Standard',
    0xDBECA8C0: 'Driip Vape',
    0xDC2DCD96: 'General Surgeon - Pink',
    0xDC6F5E9A: '14" Short',
    0xDE512F86: 'Classic Urban Camo',
    0xDECF76CB: 'Wasteland Off-Road Voucher',
    0xE060BE6E: 'Hillinger Flash Hider',
    0xE2D331AF: 'Guardia Brothers FRA',
    0xE45A9C68: '14" Sawed',
    0xE4679774: 'Quads Chips',
    0xE4E24E72: 'San4San KZ-59',
    0xE60D02F5: 'Cocaine',
    0xE685E32F: 'Hawk & Little Mediator',
    0xEA18E520: 'Flash Hider',
    0xEB2F2D22: 'Coffee',
    0xEBA4BBDE: 'Flashlight',
    0xEC3EDF2A: '16" Standard',
    0xED3600D8: 'Standard',
    0xEDDA1BF8: 'Vom Feuer VF5C',
    0xEE916660: 'Snap Gun',
    0xF1141769: 'Sprunk Fuel Soda',
    0xF238661C: 'Fortune & Son Moreland 850',
    0xF2ABAE5D: 'Killtelligence SM-69',
    0xF31883A7: 'Female',
    0xF4BAC2A0: '6" Pistol',
    0xF6A49C8C: 'Shrewsbury Hobo',
    0xF6D8FC32: 'Restore Exhaust',
    0xF6F083A9: 'Fairview FF-50',
    0xF7680B7A: 'Apple',
    0xF84B15C2: 'Sticky Bomb',
    0xF856EFDB: "'90 Elegy",
    0xF976A238: 'Restore Engine',
    0xFA88DB8A: '10" Standard',
    0xFAEF2A6A: 'Marked Bills',
    0xFB46C2FD: 'Throb Protein Bar',
    0xFB5EE0D6: 'Flash Hider',
    0xFBC312FD: 'Vapid Dominator Buggy',
    0xFC687176: 'Aimie - Pink',
    0xFDFF976A: 'Small Freshwater Lure',
    0xFF4DF941: '20" Standard',
}

from weapon_donor_data import CSV_WEAPON_NAMES, VARIANT_NAMES

for identifier, label in {**CSV_WEAPON_NAMES, **VARIANT_NAMES}.items():
    GAME_TEXT.setdefault(identifier, label)

NAMES = {joaat(n): n for n in KNOWN + GAME_DATA + INFERRED}
# v0.57: fill gaps on the stats and items pages with the GTA VI community hash DB (NotHGM/gta6-hash-database).
# Identifiers are proven by joaat(name)==hash; the editor's own curated names take priority (setdefault).
from hashdb_names_data import IDENTIFIERS as _HDB_IDENT, ENGLISH as _HDB_EN
from hashdb_structure_data import SAVE_SLOTS
for _h, _n in _HDB_IDENT.items():
    NAMES.setdefault(_h, _n)
for _h, _t in _HDB_EN.items():
    GAME_TEXT.setdefault(_h, _t)
# v0.65: names seen in Save Garage / Neon Tide, joaat-verified (devtools/build_ref_names.py). Lowest priority.
from ref_names_data import IDENTIFIERS as _REF_IDENT
for _h, _n in _REF_IDENT.items():
    NAMES.setdefault(_h, _n)
# v0.69: joaat-verified vehicle spec item names (devtools/build_vehicle_spec_names.py). Lowest priority.
from vehicle_spec_names_data import IDENTIFIERS as _VSPEC
for _h, _n in _VSPEC.items():
    NAMES.setdefault(_h, _n)
# v0.69: game-text labels for ids stored in game-written saves (devtools/build_text_labels.py). Lowest priority.
from text_labels_data import ENGLISH as _TXT
for _h, _t in _TXT.items():
    GAME_TEXT.setdefault(_h, _t)
# v0.81: the game's own item / garment / vehicle names (item database text), as listed by Save Garage
# (devtools/build_game_item_names.py). Display only; lowest priority.
from game_item_names_data import ITEMS as _GI, GARMENTS as _GG, VEHICLES as _GV
for _d in (_GI, _GG, _GV):
    for _h, _t in _d.items():
        GAME_TEXT.setdefault(_h, _t)
# v0.91: on-screen text for ids in saves (places, phone texts; social posts, news headlines, accounts) as listed by
# Save Garage textlabels.py (devtools/build_sg_text_labels.py). Display only; lowest priority.
from sg_text_labels_data import TEXT as _SGT, SUFFIX_TEXT as _SGS
for _d in (_SGT, _SGS):
    for _h, _t in _d.items():
        GAME_TEXT.setdefault(_h, _t)
EVIDENCE = {**{joaat(n): 'inferred' for n in INFERRED}, **{joaat(n): 'game data' for n in GAME_DATA}, **{joaat(n): 'built-in' for n in KNOWN}}


def evidence(h):
    """'built-in', 'game data', 'inferred' or None for an unknown hash."""
    return EVIDENCE.get(h & 0xffffffff)


def display(h, default='Unknown'):
    """Name for display; inferred names carry an '(inferred)' marker. Never use for comparisons."""
    n = NAMES.get(h & 0xffffffff)
    if not n: return default
    return n + ' (inferred)' if evidence(h) == 'inferred' else n


def name(h, default=None):
    return NAMES.get(h & 0xffffffff, default)


def label(h):
    """'0xHASH name' when known, else the bare hexadecimal hash."""
    h &= 0xffffffff
    n = NAMES.get(h) or SAVE_SLOTS.get(h)
    if not n: return f'{h:08X}'
    return f'{h:08X} {n}' + (' (inferred)' if evidence(h) == 'inferred' else '')


# Inventory sub-tables, identified by the slot/parent names of their rows (both snapshots):
# vehicles sit in slotid_vehicle_N under garage_01 / vehicle_storage_personal; weapons under
# weapon_container (slotid_owned_weapons_0) plus tools (slotid_tool); clothing under wardrobe.
SECTION_NAMES = {
    '$0xfc8f2620': 'Items',
    '$0x6ebbccb1': 'Vehicles',
    '$0xc500ddf4': 'Weapons & tools',
    '$0x9098d12e': 'Wardrobe',
    '$0x1085013f': 'Characters',
}


def section(key):
    return SECTION_NAMES.get(key, key)


def text(h, default=None):
    """In-game display name from the game's English text tables, or default."""
    return GAME_TEXT.get(h & 0xffffffff, default)
