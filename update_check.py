"""Update check (v1.34): tells you a newer version exists; never downloads or installs anything.

Off until UPDATE_URL is set (the owner decides where the public latest.json lives) AND the user turns it on in
Themes > Options. The file is tiny JSON: {"version": "1.40", "notes": "what changed", "page": "https://..."}.
Only that one GET is made, with a generic user agent, no save data and no identifiers.
"""
import json
import re

UPDATE_URL = ''          # e.g. https://example.com/vice/latest.json; empty = the check is not available


def parse_version(v):
    return tuple(int(x) for x in re.findall(r'\d+', str(v))[:3]) or (0,)


def newer(latest, current):
    return parse_version(latest) > parse_version(current)


def fetch(url=None, timeout=6):
    """Return the latest.json dict. Raises ValueError for a bad answer, OSError for no connection."""
    url = url or UPDATE_URL
    if not url: raise ValueError('The update check is not set up in this build.')
    if not url.lower().startswith('https://'): raise ValueError('The update address must be https.')
    import urllib.request   # imported here: it costs ~70 ms at start-up
    req = urllib.request.Request(url, headers={'User-Agent': 'ViceSaveEditor-update-check', 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read(64 * 1024).decode('utf-8'))
    if not isinstance(data, dict) or 'version' not in data: raise ValueError('The update file has no version.')
    page = str(data.get('page') or '')
    if page and not page.lower().startswith('https://'): data['page'] = ''
    return data


def message(data, current):
    v = str(data['version'])
    if not newer(v, current): return False, f'You have the newest version (v{current}).'
    notes = str(data.get('notes') or '').strip()
    return True, f'Version {v} is out (you have v{current}).' + (f' {notes[:200]}' if notes else '')
