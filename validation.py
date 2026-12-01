"""Validate known cross-block invariants before a user-facing export."""
from inventory import BLOCK
from mapping import audit
from deep_mapping import index
import json
from jsav import typed_equal
from world import LOC,CLOCK_BLOCKS,STAMP_BLOCK,coords,clock,timestamp_field
from mapping import active_character

def _array_groups(o, path=''):
    """Yield (path, {key: len}) for every object holding 2+ typed arrays ({'$content':..., '$data': [...]})."""
    if isinstance(o, dict):
        arr={k: len(v['$data']) for k, v in o.items() if isinstance(v, dict) and isinstance(v.get('$data'), list)}
        if len(arr)>=2: yield path, arr
        for k, v in o.items(): yield from _array_groups(v, path+'/'+k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from _array_groups(v, path+'/'+str(i))


def check_parallel_arrays(save):
    """v0.65: arrays that sit side by side with equal lengths in the original (ids + states, inventory columns...)
    must still be equal after an edit. Every console-written save keeps them equal; Save Garage documents the same
    rule, and an unequal cheat list was found in a corrupt console copy. Raises ValueError naming the block."""
    for h in save.edits:
        if h not in save.entries: continue
        _, offset, length=save.entries[h]
        before=dict(_array_groups(json.loads(save.raw[offset:offset+length])))
        for path, lens in _array_groups(save.block(h)):
            if path in before and len(set(before[path].values()))==1 and len(set(lens.values()))!=1:
                raise ValueError(f'Block {h:08X}: side-by-side arrays no longer match in length at {path[-60:]} '
                                 f'({sorted(set(lens.values()))}); refusing to export')


def validate_export(save):
    changed=set(save.edits)
    check_parallel_arrays(save)
    if BLOCK in changed:
        audit(save)
        _, summaries=index(save)
        for group in summaries:
            if group['auxiliary_pairs']!=group['auxiliary_values'] or group['auxiliary_pairs']!=group['auxiliary_unique_keys']:
                raise ValueError('Invalid auxiliary inventory table')
            if not group['hash_list_sorted']:raise ValueError('Invalid inventory hash list ordering')
    if changed.intersection(LOC):
        coords(save)
        active_character(save)
    stamp_changed=False
    if STAMP_BLOCK in changed:
        _,offset,length=save.entries[STAMP_BLOCK]
        missing=object()
        original=timestamp_field(json.loads(save.raw[offset:offset+length]),missing)
        edited=timestamp_field(save.block(STAMP_BLOCK),missing)
        stamp_changed=not typed_equal(original,edited)
        if stamp_changed and type(edited) is not int:
            raise ValueError('Invalid clock timestamp copy')
    if stamp_changed or changed.intersection(CLOCK_BLOCKS):
        clock(save)
    if 0x7e56d644 in changed:
        from binary_research import inspect
        for payload in inspect(save).values():
            if any(section.get('size_matches') is False for section in payload['sections'].values()):
                raise ValueError('Embedded counted section has invalid length')
    return save.build()


def rebuild_loose_save(save, name):
    """Validate and rebuild a loose save in the format it was opened in."""
    data = validate_export(save)
    if save.source_format == 'jsav':
        return data
    from asav import encode_story
    if save.source_format == 'asav':
        return encode_story(data, save.container, name)
    if save.source_format == 'slayer1':
        from jsav import replace_story_wrapper, unpack_story_wrapper
        slot, template = unpack_story_wrapper(save.container)
        return replace_story_wrapper(save.container, encode_story(data, template, slot))
    raise ValueError(f'Unsupported source format: {save.source_format}')


def write_new_file(path, data):
    """Publish a complete output without overwriting existing files."""
    from storage import atomic_output
    with atomic_output(path) as tmp:
        with tmp.open('wb') as f:
            if f.write(data)!=len(data):raise OSError('Incomplete write')
