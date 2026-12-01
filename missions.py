"""Missions and activities tracker (v0.28, read-only research).

Block 940E954D (formerly labelled "Packed flags") tracks missions and activities. Its ids are keys of the game's
English text, so most have titles ("Brother to Brother", "Save for the Future", "Oval Trial"). Observed between the
two sample snapshots (about a day of play): list 78807d00 grew 179 -> 233 and list 84a65919 24 -> 52 with newly
played missions, and records e7c7e525 (id + bit field 56df0684) grew 296 -> 349 with bits such as 0x40, 0xC0, 0x1C0
and 0x900 changing as missions progressed. Which bit means "completed" is not yet known, and completing a mission
without its scripted results is the surest way to break a story save, so this module only reads.
"""
BLOCK = 0x940E954D
_ROOT = ('$0x7a47cb05', '$0x940e954d')


def _u(x):
    return (int(x, 16) if isinstance(x, str) else x) & 0xffffffff


def tracker(save):
    """{id: {'listed': bool, 'list4': bool, 'bits': int|None}} for every id in the tracker."""
    b = save.block(BLOCK)
    for k in _ROOT: b = b[k]
    l1 = {_u(e['$data']) for e in b.get('$0x78807d00', [])}
    l4 = {_u(e['$data']) for e in b.get('$0x84a65919', [])}
    bits = {_u(e['$0xacec22be']['$data']): e.get('$0x56df0684') for e in b.get('$0xe7c7e525', [])}
    return {h: {'listed': h in l1, 'list4': h in l4, 'bits': bits.get(h)} for h in l1 | l4 | set(bits)}


def report(save, text=None):
    """Readable lines, titled entries first. `text` maps hash -> English title (defaults to catalog_data.MISSION_TITLES)."""
    if text is None:
        from catalog_data import MISSION_TITLES as text
    t = tracker(save)
    rows = sorted(t.items(), key=lambda kv: (kv[0] not in text, text.get(kv[0], ''), kv[0]))
    out = [f'{len(t)} tracked missions/activities ({sum(h in text for h in t)} with a title in this build of the editor). '
           'Read-only: the meaning of the bits is not established.',
           f"{'id':8}  {'list':4}  {'l4':2}  {'bits':>8}  title"]
    for h, v in rows:
        bits = '' if v['bits'] is None else f"0x{v['bits']:X}"
        out.append(f"{h:08X}  {'yes' if v['listed'] else '':4}  {'y' if v['list4'] else '':2}  {bits:>8}  {text.get(h, '')}")
    return out


def script_state_report(save, reference=None):
    """Inventory JSAV script blocks and show observed changes against a reference."""
    from catalog_data import MISSION_TITLES
    from hashdb_structure_data import SAVE_SECTIONS

    def script_ids(snapshot):
        return {h for h, (index, _, _) in snapshot.entries.items() if index >= snapshot.code}

    current = script_ids(save)
    other = script_ids(reference) if reference is not None else set()
    lines = ['Saved script state', f'{len(current)} script blocks in the selected slot.', '']
    for identifier in sorted(current | other, key=lambda h: (h not in SAVE_SECTIONS, SAVE_SECTIONS.get(h, ''), h)):
        name = SAVE_SECTIONS.get(identifier, 'Unknown script block')
        if identifier not in current:
            status = 'reference only'
        else:
            size = len(save.block_bytes(identifier))
            status = f'{size:,} bytes'
            if reference is not None:
                if identifier not in other:
                    status += ' · selected slot only'
                else:
                    status += ' · identical' if save.block_bytes(identifier) == reference.block_bytes(identifier) else ' · changed'
        lines.append(f'{identifier:08X}  {name}  ·  {status}')

    if reference is None:
        return lines
    lines.extend(('', 'Mission and activity tracker changes (reference → selected)'))
    if BLOCK not in save.entries or BLOCK not in reference.entries:
        return lines + ['Tracker unavailable in one or both slots.']
    before, after = tracker(reference), tracker(save)

    def format_state(value):
        if value is None:
            return 'absent'
        bits = 'unavailable' if value['bits'] is None else f"0x{value['bits']:X}"
        return f"flags {bits}, listed {value['listed']}, discovery order {value['list4']}"

    changed = [h for h in before.keys() | after.keys() if before.get(h) != after.get(h)]
    lines.append(f'{len(changed)} records differ.')
    for identifier in sorted(changed, key=lambda h: (MISSION_TITLES.get(h, '').casefold(), h)):
        title = MISSION_TITLES.get(identifier, 'Unknown activity')
        lines.append(f'{identifier:08X}  {title}  ·  {format_state(before.get(identifier))} → {format_state(after.get(identifier))}')
    return lines
