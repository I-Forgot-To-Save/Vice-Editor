"""v0.58: one-click upkeep actions. Every value written is one the game itself writes in the owner's saves.

Fields were located with the GTA VI community hash DB's save key names (research/hashdb_dl/save/json_keys.tsv)
and checked across game-written saves:
  765FB4E3 (world clock block)  d0186cd3 WeatherTypeSeason = joaat('spring' | 'autumn' | 'winter' | 'summer')
                                a3808255 moneyCheated (0 in every save)
  39F9D084 (personal vehicles)  19c179a3 RepairCost (0, 180, 345 seen)  a3d2e6fe IsImpounded (False seen)
  stats                         Deaths, Busted, DiedOrBustedWantedLevel, timescheated (0 in fresh saves)
"""
import math

import stats
import world
from jsav import joaat

SEASONS = {name: joaat(name.lower()) for name in ('Spring', 'Summer', 'Autumn', 'Winter')}
SEEN_SEASONS = {'Spring', 'Autumn', 'Winter'}   # Summer is the fourth member of the scheme; not seen in a save yet

_WORLD = 0x765FB4E3
_WORLD_PATH = ('$0x7a47cb05', '$0x765fb4e3')
_SEASON = '$0xd0186cd3'
_MONEY_CHEATED = '$0xa3808255'

_VEHICLES = 0x39F9D084
_VEHICLES_PATH = ('$0x24d043f2', '$0x39f9d084', '$0x45a134ec', '$0x0e889caa')
_REPAIR_COST = '$0x19c179a3'
_IMPOUNDED = '$0xa3d2e6fe'

# Lifetime counters reset to 0 (the value a fresh save holds). Arcade-game scopes are their own minigame scores.
_CLEAR_STATS = {'Deaths', 'Busted', 'DiedOrBustedWantedLevel'}
_CHEAT_STATS = {'timescheated'}

LAUNCHES = {'Skydive': 1000.0, 'HALO jump': 2500.0}   # metres above the current position


def _node(obj, path):
    for key in path:
        obj = obj[key]
    return obj


def season(save):
    """'Spring' | 'Summer' | 'Autumn' | 'Winter', or 'Unknown 0x…'."""
    value = _node(save.block(_WORLD), _WORLD_PATH)[_SEASON] & 0xffffffff
    return next((name for name, h in SEASONS.items() if h == value), f'Unknown 0x{value:08X}')


def set_season(save, name):
    if name not in SEASONS:
        raise ValueError('Choose Spring, Summer, Autumn or Winter')
    obj = save.block(_WORLD); node = _node(obj, _WORLD_PATH)
    old = node[_SEASON]
    if type(old) is not int:
        raise ValueError('Unexpected season field type')
    node[_SEASON] = SEASONS[name]
    # v0.64: keep WeatherTypeCycle paired with the season the way the game writes it (79/79 owner snapshots:
    # each season only ever appears with its own cycle values). Summer has no game example: cycle left alone.
    cycles = SEASON_CYCLES.get(name)
    if cycles and type(node.get(_CYCLE)) is int and node[_CYCLE] not in cycles:
        node[_CYCLE] = cycles[0]
    save.stage(_WORLD, obj)
    return int(old != SEASONS[name])


_CYCLE = '$0x48981adb'   # WeatherTypeCycle
SEASON_CYCLES = {'Spring': (1872588170, 18676678), 'Autumn': (2968735244,), 'Winter': (3612088291,)}


def weather_cycle_ok(save):
    """False when the season/weather-cycle pair is one the game never writes (e.g. an older editor season change)."""
    node = _node(save.block(_WORLD), _WORLD_PATH)
    cycles = SEASON_CYCLES.get(season(save))
    return cycles is None or node.get(_CYCLE) in cycles


def launch(save, metres):
    """Move the load-in point straight up by `metres` (the game drops you from there)."""
    if type(metres) not in (int, float) or not math.isfinite(metres) or not 0 < metres <= 2500:
        raise ValueError('Height must be between 1 and 2,500 metres')
    x, y, z = world.coords(save)
    world.set_coords(save, (x, y, z + metres))
    return z + metres


def vehicle_upkeep(save):
    """Clear repair bills and release impounded personal vehicles. Returns (bills cleared, vehicles released)."""
    if _VEHICLES not in save.entries:
        return 0, 0
    obj = save.block(_VEHICLES)
    records = _node(obj, _VEHICLES_PATH)
    if type(records) is not list:
        raise ValueError('Unexpected personal vehicle layout')
    bills = released = 0
    for record in records:
        cost, impounded = record.get(_REPAIR_COST), record.get(_IMPOUNDED)
        if type(cost) is not int or type(impounded) is not bool:
            raise ValueError('Unexpected personal vehicle record')
        if cost:
            record[_REPAIR_COST] = 0; bills += 1
        if impounded:
            record[_IMPOUNDED] = False; released += 1
    if bills or released:
        save.stage(_VEHICLES, obj)
    return bills, released


def _clear_stat_rows(save, names):
    rows = [r for r in stats.all_rows(save)
            if r['stat'] in names and not r['scope'].lower().startswith('arcade')
            and type(r['value']) in (int, float) and not isinstance(r['value'], bool) and r['value'] != 0]
    if not rows:
        return 0
    obj = save.block(stats.STATS_BLOCK)
    for r in rows:
        stats._set_typed(obj, r['table'], r['index'], type(r['value'])(0), r['value'])
    save.stage(stats.STATS_BLOCK, obj)
    return len(rows)


def clear_death_arrest(save):
    """Reset death, arrest and died-or-busted-at-wanted-level counters to 0. Returns rows changed."""
    return _clear_stat_rows(save, _CLEAR_STATS)


def clear_cheat_flags(save):
    """Reset the money-cheated flag and the times-cheated counter. Returns values changed."""
    changed = 0
    obj = save.block(_WORLD); node = _node(obj, _WORLD_PATH)
    if node.get(_MONEY_CHEATED):
        if type(node[_MONEY_CHEATED]) is not int:
            raise ValueError('Unexpected cheat flag type')
        node[_MONEY_CHEATED] = 0
        save.stage(_WORLD, obj); changed += 1
    return changed + _clear_stat_rows(save, _CHEAT_STATS)


# v0.59: phone gallery (B9D00096 ScriptCellphoneGallery, GalleryAlbumSaveData). Each album stores a PhotosBitset.
# PHOTO_ALBUMS holds, per album, every photo bit the game itself set across the owner's 49 game-written snapshots
# (50 photos). Unlocking ORs those bits in; albums a save does not have yet are left absent.
_GALLERY = 0xB9D00096
_GALLERY_PATH = ('$0x24d043f2', '$0xb9d00096', '$0x45a134ec', '$0x699c308d')
_ALBUM_NAME = '$0xc4aa2ba0'
_PHOTOS = '$0x6b11159f'
PHOTO_ALBUMS = {0x8EF7B0FA: 110591, 0x5EB43F31: 15, 0xA52C0DD7: 127, 0x757C39FE: 524287,
                0x1B3412DB: 262148, 0xF130DDD7: 7}


def _albums(obj):
    albums = _node(obj, _GALLERY_PATH)
    if type(albums) is not list:
        raise ValueError('Unexpected phone gallery layout')
    for album in albums:
        if type(album.get(_PHOTOS)) is not int or not isinstance(album.get(_ALBUM_NAME), dict):
            raise ValueError('Unexpected phone album record')
    return albums


def photos(save):
    """{album id: (photos unlocked, photos known)} for the albums this save has."""
    if _GALLERY not in save.entries:
        return {}
    out = {}
    for album in _albums(save.block(_GALLERY)):
        key = int(album[_ALBUM_NAME]['$data'], 16)
        known = PHOTO_ALBUMS.get(key, 0)
        out[key] = (bin(album[_PHOTOS] & known).count('1') if known else bin(album[_PHOTOS]).count('1'),
                    bin(known).count('1'))
    return out


def unlock_photos(save):
    """Unlock every known photo in the albums this save has. Returns the number of photos added."""
    if _GALLERY not in save.entries:
        return 0
    obj = save.block(_GALLERY)
    added = 0
    for album in _albums(obj):
        known = PHOTO_ALBUMS.get(int(album[_ALBUM_NAME]['$data'], 16))
        if not known:
            continue
        new = album[_PHOTOS] | known
        added += bin(new ^ album[_PHOTOS]).count('1')
        album[_PHOTOS] = new
    if added:
        save.stage(_GALLERY, obj)
    return added


# v0.59: radio (1ED95B5E). UnlockedRadioStationSaveData always holds one entry: the 0x00000000 placeholder, or the
# hidden station the game adds later. Track entries carry an Unlocked flag; only tracks the game itself has unlocked
# in some save are flipped (unlock_data.UNLOCKABLE_TRACKS); tracks never seen unlocked are left alone.
from unlock_data import HIDDEN_STATION, UNLOCKABLE_TRACKS

_RADIO = 0x1ED95B5E
_RADIO_PATH = ('$0x24d043f2', '$0x1ed95b5e', '$0x45a134ec')
_STATIONS, _TRACKS = '$0x9628c93b', '$0xbc15b440'
_STATION_ID, _TRACK_ID, _UNLOCKED = '$0x3a1b32bb', '$0x30712217', '$0xfc48fc80'


def _hex_id(ref):
    if not isinstance(ref, dict) or type(ref.get('$data')) is not str:
        raise ValueError('Unexpected radio id')
    return int(ref['$data'], 16)


def unlock_radio(save):
    """Unlock the hidden station and every track the game has been seen to unlock. Returns values changed."""
    if _RADIO not in save.entries:
        return 0
    obj = save.block(_RADIO); node = _node(obj, _RADIO_PATH)
    stations, tracks = node.get(_STATIONS), node.get(_TRACKS)
    if type(stations) is not list or type(tracks) is not list:
        raise ValueError('Unexpected radio layout')
    changed = 0
    ids = [_hex_id(x.get(_STATION_ID)) for x in stations]
    if HIDDEN_STATION not in ids and ids == [0]:          # the only layout seen; anything else is left alone
        stations[0][_STATION_ID]['$data'] = f'0x{HIDDEN_STATION:08x}'
        changed += 1
    for track in tracks:
        if track.get(_UNLOCKED) is False and \
                (_hex_id(track.get(_STATION_ID)), _hex_id(track.get(_TRACK_ID))) in UNLOCKABLE_TRACKS:
            track[_UNLOCKED] = True
            changed += 1
    if changed:
        save.stage(_RADIO, obj)
    return changed


# v0.59 EXPERIMENTAL: arcade (8F773ABC ScriptArcadeGames). IsUnlocked was False in all 65 game-written snapshots, so
# the game has never been seen writing True here. The flag keeps its type; treat the result as untested.
_ARCADE = 0x8F773ABC
_ARCADE_PATH = ('$0x24d043f2', '$0x8f773abc', '$0x45a134ec', '$0xd6b0d3fd')
_IS_UNLOCKED = '$0x232757ed'


def unlock_arcade(save):
    if _ARCADE not in save.entries:
        return 0
    obj = save.block(_ARCADE); entries = _node(obj, _ARCADE_PATH)
    if type(entries) is not list or any(type(e.get(_IS_UNLOCKED)) is not bool for e in entries):
        raise ValueError('Unexpected arcade layout')
    changed = 0
    for e in entries:
        if not e[_IS_UNLOCKED]:
            e[_IS_UNLOCKED] = True; changed += 1
    if changed:
        save.stage(_ARCADE, obj)
    return changed


# v0.59: world resets. Every action moves the save to a state the game itself produces as time passes.
# DEE848CA Data (stores and crime businesses): Cooldown / Recovery / Restock timestamps in in-game time. A store that
# was robbed keeps its RobbedTimestamp and Status after the cooldown lapses (970 records in game-written saves), so
# expiring = setting any timer still in the future to the save's own in-game "now". Robbery history is kept.
_BUSINESS = 0xDEE848CA
_BUSINESS_PATH = ('$0x7a47cb05', '$0xdee848ca')
_RECORDS, _GANGS = '$0xb411fa7e', '$0x3ee0477d'
_TIMERS = ('$0x975bce26', '$0x61616409', '$0x7145cc56')          # CooldownTimestamp, RecoveryTimestamp, RestockTimestamp
_ESCALATION = ('$0xd483411d', '$0xb3d8cbee', '$0xac9c1132')      # EscalationTimestamp, Targets, Source (0 = none)
_SUMMONER = 0x4BD07ECA
_SUMMONER_PATH = ('$0x24d043f2', '$0x4bd07eca', '$0x45a134ec', '$0x50f0ae80')
_SUMMONS_TODAY = '$0xcd9ef893'                                   # PremiumCurrentDayUses (0 seen; resets each day)
_ALARMS = 0x3A4CBF5D
_ALARM_LIST = '$0x0a98b653'                                       # AlarmTriggerData ([] in 1,351 of 1,359 records)


def _business(save):
    obj = save.block(_BUSINESS); node = _node(obj, _BUSINESS_PATH)
    if type(node.get(_RECORDS)) is not list or type(node.get(_GANGS)) is not list:
        raise ValueError('Unexpected business layout')
    return obj, node


def expire_business_timers(save):
    """Fast-forward store and crime-business cooldown, recovery and restock timers to now. Returns timers changed."""
    if _BUSINESS not in save.entries:
        return 0
    now = world.game_timestamp(save)
    if type(now) is not int or now <= 0:
        raise ValueError('The in-game clock is unavailable in this snapshot')
    obj, node = _business(save)
    changed = 0
    for record in node[_RECORDS]:
        for key in _TIMERS:
            value = record.get(key)
            if type(value) is not int:
                raise ValueError('Unexpected business timer type')
            if value > now:
                record[key] = now; changed += 1
    if changed:
        save.stage(_BUSINESS, obj)
    return changed


def clear_gang_retaliation(save):
    """Clear pending gang escalation (retaliation). Returns gangs changed; whether a gang is known is kept."""
    if _BUSINESS not in save.entries:
        return 0
    obj, node = _business(save)
    changed = 0
    for gang in node[_GANGS]:
        if any(type(gang.get(k)) is not int for k in _ESCALATION):
            raise ValueError('Unexpected gang record')
        if any(gang[k] for k in _ESCALATION):
            for k in _ESCALATION:
                gang[k] = 0
            changed += 1
    if changed:
        save.stage(_BUSINESS, obj)
    return changed


def clear_store_alarms(save):
    """Empty triggered-alarm histories. Returns lists cleared."""
    if _ALARMS not in save.entries:
        return 0
    obj = save.block(_ALARMS)
    cleared = []
    def walk(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if k == _ALARM_LIST:
                    if type(x) is not list:
                        raise ValueError('Unexpected alarm layout')
                    if x:
                        x.clear(); cleared.append(1)
                else:
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(obj)
    if cleared:
        save.stage(_ALARMS, obj)
    return len(cleared)


def reset_vehicle_summons(save):
    """Reset today's personal-vehicle delivery count. Returns 1 when changed."""
    if _SUMMONER not in save.entries:
        return 0
    obj = save.block(_SUMMONER); node = _node(obj, _SUMMONER_PATH)
    if type(node.get(_SUMMONS_TODAY)) is not int:
        raise ValueError('Unexpected vehicle summoner layout')
    if not node[_SUMMONS_TODAY]:
        return 0
    node[_SUMMONS_TODAY] = 0
    save.stage(_SUMMONER, obj)
    return 1


# v0.63: police heat requests (block 138C815F, HeatRequestSaveData d24a83ea + shape list 9e9b78e2). With no heat
# the game writes ONE all-zero entry in each list (74/79 owner snapshots); 5 snapshots hold live entries.
# Clearing restores exactly that game-written idle shape. EXPERIMENTAL: meaning of the entries is not proven.
_HEAT = 0x138C815F
_HEAT_IDLE = {'$0xd24a83ea': [{'$0x6098a50e': {'$data': '0x00000000'}, '$0x82d61771': {'$data': '0x00000000'}}],
              '$0x9e9b78e2': [{'$0xcdcc399f': {'$data': '0x00000000'}, '$0xcb4d2fd6': {'$data': '0x00000000'},
                               '$0x67829226': {'$data': '0x00000000'}}]}


def clear_heat(save):
    """Reset police heat requests to the game's idle shape. Returns 1 if changed, 0 if already idle/absent."""
    import copy
    if _HEAT not in save.entries:
        return 0
    obj = save.block(_HEAT)
    root = obj['$0x24d043f2']['$0x138c815f']['$0x45a134ec']
    if set(root) != set(_HEAT_IDLE):
        raise ValueError('Unexpected heat layout')
    if all(root[k] == v for k, v in _HEAT_IDLE.items()):
        return 0
    for k, v in _HEAT_IDLE.items():
        root[k] = copy.deepcopy(v)
    save.stage(_HEAT, obj)
    return 1
