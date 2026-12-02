'''Forgiving parser for typed amounts: "$20,000", "20 000", "20k", "1.5m", "2b", "20000.00".'''
import re

_SUFFIX = {'': 1, 'k': 1_000, 'm': 1_000_000, 'b': 1_000_000_000}
_PATTERN = re.compile(r'^([+-]?)(\d+(?:\.\d*)?|\.\d+)\s*([kmb]?)$')


def parse_amount(text, example='20000'):
    '''Return a whole number from what the user typed; ValueError with a plain message otherwise.'''
    s = str(text).strip().lower().replace('−', '-')
    for ch in ('$', ',', ' ', '_', ' ', "'"):
        s = s.replace(ch, '')
    if not s:
        raise ValueError(f'Type an amount first, e.g. {example}')
    m = _PATTERN.match(s)
    if not m:
        raise ValueError(f'"{str(text).strip()}" is not a whole number. Type e.g. {example}, 20k or 1.5m')
    sign, digits, suffix = m.groups()
    whole, _, frac = digits.partition('.')
    scale = _SUFFIX[suffix]
    frac = frac.rstrip('0')
    if len(frac) > len(str(scale)) - 1:
        raise ValueError(f'"{str(text).strip()}" has cents or a fraction; type a whole number, e.g. {example}')
    value = int(whole or '0') * scale + (int(frac) * scale // 10 ** len(frac) if frac else 0)
    return -value if sign == '-' else value
