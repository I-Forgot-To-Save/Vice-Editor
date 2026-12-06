"""JSAV v3 reader/writer. Preserves all bytes outside edited JSON blocks and index offsets."""
import io, json, struct, zipfile, re, math
from pathlib import Path
from storage import folder_zip

def finite_float(value):
    result=float(value)
    if not math.isfinite(result): raise ValueError('Non-finite JSON number')
    return result

class ObjectPairs(list):
    """Ordered JSON object pairs, including repeated keys."""

class DuplicateKeyError(ValueError):
    """A JSON object contains the same key more than once."""

class RawBlockEdit(bytes):
    """Staged bytes with a copied schema retained across subsequent edits and undo."""
    def __new__(cls,data,schema=None):
        edit=super().__new__(cls,data)
        edit.schema=schema
        return edit

def ordered_decode(raw):
    return json.loads(raw,object_pairs_hook=ObjectPairs,parse_float=finite_float,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))

def decode(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d: raise DuplicateKeyError('Duplicate JSON key: '+k)
            d[k]=v
        return d
    return json.loads(raw, object_pairs_hook=unique, parse_float=finite_float, parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))

def _envelope_spans(raw,end):
    """Byte spans of every block in the JSAV envelope plus (code count, script count). Raises ValueError unless the
    text after the index is exactly {"CodeSaveBlocks":[...],"ScriptSaveBlocks":[...]} (whitespace and NUL padding
    allowed). Latin-1 keeps character offsets equal to byte offsets; JSON structure is ASCII, so UTF-8 text inside
    strings cannot move a boundary."""
    text=raw.decode('latin-1');dec=json.JSONDecoder();n=len(text);i=end
    def skip(j):
        while j<n and text[j] in ' \t\r\n\0':j+=1
        return j
    def expect(j,ch):
        j=skip(j)
        if j>=n or text[j]!=ch:raise ValueError('Unexpected JSAV envelope')
        return j+1
    spans=[];counts=[]
    i=expect(i,'{')
    for index,key in enumerate(('CodeSaveBlocks','ScriptSaveBlocks')):
        if index:i=expect(i,',')
        i=skip(i)
        try:name,i=dec.raw_decode(text,i)
        except ValueError:raise ValueError('Unexpected JSAV envelope') from None
        if name!=key:raise ValueError('Unexpected JSAV envelope')
        i=expect(i,':');i=expect(i,'[');i=skip(i);count=0
        if i<n and text[i]==']':i+=1
        else:
            while True:
                i=skip(i)
                try:value,stop=dec.raw_decode(text,i)
                except ValueError:raise ValueError('Unexpected JSAV envelope') from None
                if not isinstance(value,dict):raise ValueError('Unexpected JSAV envelope')
                spans.append((i,stop));count+=1;i=skip(stop)
                if i<n and text[i]==',':
                    i+=1;continue
                i=expect(i,']');break
        counts.append(count)
    i=expect(i,'}')
    if skip(i)!=n:raise ValueError('Unexpected JSAV envelope')
    return spans,tuple(counts)


def typed_equal(a,b):
    """Compare JSON values without conflating booleans, integers and floats."""
    if type(a) is not type(b): return False
    if isinstance(a,dict): return a.keys()==b.keys() and all(typed_equal(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)): return len(a)==len(b) and all(typed_equal(x,y) for x,y in zip(a,b))
    if isinstance(a,float) and a==b==0: return math.copysign(1,a)==math.copysign(1,b)
    return a==b

FLOAT_TOKEN=re.compile(rb'(?<![\w.])-?\d+\.\d{6}(?![\w.])')  # game floats always have six decimals

def float_tokens(raw):
    """Map float values to the exact text the game used, e.g. FLT_MAX rendering."""
    tokens={}
    for t in FLOAT_TOKEN.findall(raw):
        try:value=float(t)
        except ValueError:continue
        if math.isfinite(value):tokens.setdefault((value,math.copysign(1,value)),t.decode('ascii'))
    return tokens

def encode(obj,tokens=None):
    """Serialize like the game: compact JSON, floats as fixed six-decimal text.
    Unchanged float values reuse their original token so unedited blocks round-trip byte-exact."""
    tokens=tokens or {}
    out=[]
    def write(v):
        if v is True:out.append('true')
        elif v is False:out.append('false')
        elif v is None:out.append('null')
        elif type(v) is int:out.append(str(v))
        elif type(v) is float:
            if not math.isfinite(v):raise ValueError('Non-finite JSON number')
            out.append(tokens.get((v,math.copysign(1,v))) or '%.6f'%v)
        elif isinstance(v,str):out.append(json.dumps(v,ensure_ascii=True))
        elif isinstance(v,dict):
            out.append('{')
            for n,(k,x) in enumerate(v.items()):
                if n:out.append(',')
                if not isinstance(k,str):raise ValueError('JSON object keys must be strings')
                out.append(json.dumps(k,ensure_ascii=True));out.append(':');write(x)
            out.append('}')
        elif isinstance(v,(list,tuple)):
            out.append('[')
            for n,x in enumerate(v):
                if n:out.append(',')
                write(x)
            out.append(']')
        else:raise ValueError(f'Unsupported JSON value: {type(v).__name__}')
    write(obj)
    return ''.join(out).encode('ascii')

def joaat(s):
    h=0
    for c in s.lower().encode():
        h=(h+c)&0xffffffff; h=(h+(h<<10))&0xffffffff; h^=h>>6
    h=(h+(h<<3))&0xffffffff; h^=h>>11
    return (h+(h<<15))&0xffffffff

def scalar_kind(v):
    if v is None:return 'null'
    if type(v) in (bool,int,float,str):return type(v).__name__
    return None

def conform(new,orig,path=()):
    """Keep JSON value types aligned with the game's original block.
    Integers typed where the game stored floats become floats (the game writes them as 1.000000);
    any other scalar type change at an existing path is rejected."""
    if isinstance(new,dict) and isinstance(orig,dict):
        # v0.61: the game replaces a typed object by its empty variant {"$type": "0x..."} (text type, no other keys),
        # e.g. the tracker of a challenge it completes. That whole-object swap is allowed; nothing else changes type.
        if set(new)=={'$type'} and type(new['$type']) is str and '$type' in orig:
            return new
        return {k:(conform(v,orig[k],path+(k,)) if k in orig else v) for k,v in new.items()}
    if isinstance(new,list) and isinstance(orig,list):
        kinds={scalar_kind(x) for x in orig}
        if orig and len(kinds)==1 and None not in kinds:
            return [conform(x,orig[0],path+(i,)) for i,x in enumerate(new)]
        if len(new)==len(orig):return [conform(x,y,path+(i,)) for i,(x,y) in enumerate(zip(new,orig))]
        return new
    a,b=scalar_kind(new),scalar_kind(orig)
    if type(new) is type(orig):return new
    if b=='float' and a=='int':return float(new)
    raise ValueError(f"Type change at {'/'.join(map(str,path)) or 'root'}: game stored {b or type(orig).__name__}, edit has {a or type(new).__name__}")

class Save:
    source_format='jsav'   # 'asav' when decoded from a verified console ASAV file
    container=None         # original ASAV or SLAYER1 bytes for wrapped snapshots

    def __init__(self, raw):
        if len(raw)<16: raise ValueError("Truncated JSAV header")
        self.raw=bytes(raw); self.edits={}; self._original_readonly=set(); self._block_key_status={}
        magic,version,self.code,self.script=struct.unpack_from('<4sIII',raw)
        if magic!=b'JSAV' or version!=3: raise ValueError('Expected decrypted JSAV v3')
        count=self.code+self.script; end=16+20*count
        if not 0<count<=10000 or end>len(raw): raise ValueError('Invalid index')
        self.entries={}; previous=end; indexed=[]
        for i in range(count):
            h,a,b,o,n=struct.unpack_from('<IIIII',raw,16+i*20)
            if h in self.entries or o<previous or n==0 or o+n>len(raw): raise ValueError('Invalid block range')
            try: obj=decode(raw[o:o+n])
            except DuplicateKeyError:
                self._original_readonly.add(h); obj=json.loads(raw[o:o+n])
            root='$0x7a47cb05' if i<self.code else '$0x24d043f2'
            if not isinstance(obj,dict) or not isinstance(obj.get(root),dict) or f'$0x{h:08x}' not in obj[root]: raise ValueError('Block hash mismatch')
            self.entries[h]=(i,o,n); previous=o+n
            indexed.append((o,o+n))
        # Verify the JSON envelope: it must be exactly {"CodeSaveBlocks":[...],"ScriptSaveBlocks":[...]} and every
        # index entry must cover exactly the bytes of the matching array element. v0.65: a byte-span check replaces
        # the old decode-twice-and-compare (identical bytes are a stronger guarantee; opening is much faster).
        spans,counts=_envelope_spans(raw,end)
        if counts!=(self.code,self.script):raise ValueError('Envelope block count mismatch')
        if spans!=indexed:raise ValueError('Envelope/index content mismatch')
    def unstaged_copy(self):
        """Make a fresh working copy that still belongs to this source container."""
        result = Save(self.raw)
        result.source_format = self.source_format
        result.container = self.container
        return result

    def block(self,h):
        return json.loads(self.block_bytes(h))
    def _has_duplicate_keys(self,h):
        if h not in self.edits:
            return h in self._original_readonly
        data=self.edits[h]
        cached=self._block_key_status.get(h)
        if cached is not None and cached[0] is data:
            return cached[1]
        try:
            decode(data)
        except DuplicateKeyError:
            duplicate=True
        else:
            duplicate=False
        self._block_key_status[h]=(data,duplicate)
        return duplicate
    @property
    def readonly(self):
        return (self._original_readonly - self.edits.keys()) | {
            h for h in self.edits if self._has_duplicate_keys(h)
        }
    def stage(self,h,obj):
        if self._has_duplicate_keys(h): raise ValueError("Duplicate-key block is read-only; raw bytes are preserved")
        i,o,n=self.entries[h]; root='$0x7a47cb05' if i<self.code else '$0x24d043f2'
        if not isinstance(obj,dict) or not isinstance(obj.get(root),dict) or f'$0x{h:08x}' not in obj[root]: raise ValueError('Cannot change block identity')
        local_tokens={}
        def retain_float(token):
            value=finite_float(token)
            local_tokens.setdefault((value,math.copysign(1,value)),token)
            return value
        current_bytes=self.block_bytes(h)
        current=json.loads(current_bytes,parse_float=retain_float)
        original=current
        if h in self.edits:
            original=None if h in self._original_readonly else decode(self.raw[o:o+n])
        if isinstance(current_bytes,RawBlockEdit):
            schema_bytes=current_bytes.schema
            schema=current if schema_bytes is None else decode(schema_bytes)
        else:
            schema_bytes=None
            schema=original
        obj=conform(obj,schema)
        if typed_equal(obj,current):
            return
        if original is not None and typed_equal(obj,original):
            self.edits.pop(h,None)
        else:
            data=encode(obj,{**self.tokens,**local_tokens})
            if isinstance(current_bytes,RawBlockEdit):
                data=RawBlockEdit(data,current_bytes if schema_bytes is None else schema_bytes)
            self.edits[h]=data
            self._block_key_status[h]=(data,False)
    def stage_raw(self,h,data):
        '''v0.38 (save slots): stage another snapshot's game-written bytes for block h unchanged. Identity is checked;
        value types are not (whole-snapshot copies legitimately differ, e.g. a tracker type that changed in play).'''
        i,o,n=self.entries[h]; root='$0x7a47cb05' if i<self.code else '$0x24d043f2'
        try:
            obj=decode(data)
            duplicate=False
        except DuplicateKeyError:
            ordered_decode(data)
            obj=json.loads(data)
            duplicate=True
        except ValueError as exc:
            raise ValueError(f'Block {h:08X}: not valid JSON ({exc})') from exc
        if not isinstance(obj,dict) or not isinstance(obj.get(root),dict) or f'$0x{h:08x}' not in obj[root]: raise ValueError('Cannot change block identity')
        if bytes(data)==self.raw[o:o+n]: self.edits.pop(h,None)
        else:
            stored=RawBlockEdit(data)
            self.edits[h]=stored
            self._block_key_status[h]=(stored,duplicate)
    def block_bytes(self,h):
        '''Current bytes of block h (staged edit if any, else the original).'''
        i,o,n=self.entries[h]; return self.edits.get(h,self.raw[o:o+n])
    @property
    def tokens(self):
        if not hasattr(self,'_tokens'):self._tokens=float_tokens(self.raw)
        return self._tokens
    def build(self):
        if not self.edits:return self.raw
        end=16+20*len(self.entries); out=bytearray(self.raw[:end]); cursor=end
        for h,(i,o,n) in self.entries.items():
            out.extend(self.raw[cursor:o]); newoffset=len(out); data=self.edits.get(h,self.raw[o:o+n]);out.extend(data)
            struct.pack_into('<II',out,16+i*20+12,newoffset,len(data));cursor=o+n
        # Game files end with the JSON envelope, zero-padded to 16 bytes. Keep at least
        # the original length so a shrunken payload never truncates wrapper expectations.
        out.extend(self.raw[cursor:].rstrip(b'\0'))
        out.extend(b'\0'*((-len(out))%16))
        if len(out)<len(self.raw):out.extend(b'\0'*(len(self.raw)-len(out)))
        out.extend(b'\0'*((-len(out))%16))   # game files are 16-byte aligned even if the input was not
        result=bytes(out); check=Save(result)
        for h in self.entries:
            _,o,n=self.entries[h]; _,co,cn=check.entries[h]
            if check.raw[co:co+cn]!=self.edits.get(h,self.raw[o:o+n]):raise ValueError('Read-back mismatch')
        return result

def explain(head):
    """Friendly reason a file is not an editable JSAV, from its first bytes."""
    if head[:4]==b'ASAV':return 'This is an ASAV wrapper (Player, profile settings or a chives container), not a story save. Open SARC000x or memory.dat, or the whole decrypted ZIP.'
    if head[:7]==b'SLAYER1':return 'This is chives.dat, the original wrapped container. Open SARC000x or memory.dat in the same folder, or the whole decrypted ZIP.'
    if head[:4]==b'JSAV':return 'JSAV version not supported (expected version 3).'
    if head[:2]==b'PK':return 'This ZIP has no decrypted GTA VI save inside. Vice Save Editor only opens DECRYPTED saves: decrypt the save first, then open the decrypted ZIP (folders such as sdimg_SAVEDATASARC0000/ with a SARC0000 file inside).'
    if head[:8]==b'\x89PNG\r\n\x1a\n' or head[:4]==b'\0PSF':return 'This is save metadata (icon or param.sfo). Open SARC000x or memory.dat.'
    return 'Not a decrypted GTA VI save. PS5 saves must be decrypted first; open the decrypted ZIP or its SARC000x / memory.dat file.'

ENCRYPTED_MSG=('This save is still ENCRYPTED (PS5 save images such as sdimg_SAVEDATASARC0000 or sce_sdmemory). '
               'Vice Save Editor only opens DECRYPTED saves. Decrypt it first with the tool or service you use, then open '
               'the decrypted ZIP: it has folders such as sdimg_SAVEDATASARC0000/ containing a SARC0000 file, and '
               'sdimg_sce_sdmemory/ containing memory.dat.')


def looks_encrypted(name, size):
    '''v0.38: a PS5 save image (encrypted): named sdimg_*/sce_sdmemory, a whole number of MiB, not a JSAV.'''
    base=name.replace(chr(92),'/').rstrip('/').split('/')[-1].lower()
    return (base.startswith('sdimg_') or base.startswith('sce_sdmemory')) and size>=1024*1024 and size%(1024*1024)==0


def wrapped_story(name):
    basename=name.replace(chr(92),'/').rsplit('/',1)[-1]
    return re.fullmatch(r'SARC[0-9]{4}|memory\.dat',basename,re.IGNORECASE) is not None


def wrapped_story_error(name):
    return (f'{name} contains wrapped GTA VI story data. The editor needs the game-level '
            'JSAV v3 payload. Export or decode the story save to JSAV, then open that '
            'file or the ZIP containing it. A PS5 container export can still contain ASAV.')


MAX_JSAV_BYTES=64*1024*1024


def capture_source(path):
    """Capture the source for the GUI, checking the loose-file size before reading it."""
    path=Path(path)
    if path.is_dir():
        return folder_zip(path)
    if path.stat().st_size>MAX_JSAV_BYTES and not zipfile.is_zipfile(path):
        raise ValueError('JSAV exceeds 64 MiB safety limit')
    return path.read_bytes()


class WrappedStoryError(ValueError):
    """The source contains wrapped story slots and no editable payload."""


def unpack_story_wrapper(data):
    """Read a SLAYER1 companion and return its story filename and exact ASAV bytes."""
    if not data.startswith(b'SLAYER1\0') or len(data) < 24:
        raise ValueError('Invalid SLAYER1 wrapper.')
    version, name_length = struct.unpack_from('<II', data, 8)
    offset = 24 + name_length
    if version != 1 or not 1 <= name_length <= 1024 or offset > len(data):
        raise ValueError('Invalid SLAYER1 header.')
    name = data[16:16 + name_length].decode('ascii')
    size, = struct.unpack_from('<Q', data, offset - 8)
    payload = data[offset:]
    if (not wrapped_story(name) or '/' in name or chr(92) in name
            or size != len(payload) or not payload.startswith(b'ASAV')):
        raise ValueError('Invalid SLAYER1 story payload.')
    return name, payload


def replace_story_wrapper(data, payload):
    """Replace a SLAYER1 payload while preserving its original name and header."""
    name, original = unpack_story_wrapper(data)
    size_offset = len(data) - len(original) - 8
    updated = data[:size_offset] + struct.pack('<Q', len(payload)) + payload
    if unpack_story_wrapper(updated) != (name, payload):
        raise ValueError('Rebuilt SLAYER1 wrapper failed verification.')
    return updated


def load_matching_decoded_zip(wrapped_data, donor_path, source_name=None):
    """Match raw ASAV or SLAYER1 inputs to the exact wrappers in a decoded ZIP."""
    donor_path = Path(donor_path)
    donor_data = capture_source(donor_path)
    members = []
    saves = load(donor_path, donor_data, members)
    originals = []
    source_stream = io.BytesIO(wrapped_data)
    archive_input = zipfile.is_zipfile(source_stream)
    if archive_input:
        with zipfile.ZipFile(source_stream) as source:
            for info in source.infolist():
                name = info.filename
                basename = name.rsplit('/', 1)[-1]
                if not (wrapped_story(basename) or basename.casefold() == 'chives.dat'):
                    continue
                with source.open(info) as entry:
                    magic = entry.read(8)
                if magic.startswith(b'ASAV') and wrapped_story(basename):
                    originals.append((name, source.read(info)))
                elif magic == b'SLAYER1\0' and basename.casefold() == 'chives.dat':
                    slot, raw = unpack_story_wrapper(source.read(info))
                    folder, separator, _ = name.rpartition('/')
                    originals.append((folder + separator + slot, raw))
    elif wrapped_data.startswith(b'SLAYER1\0'):
        originals.append(unpack_story_wrapper(wrapped_data))
    elif source_name and wrapped_story(source_name) and wrapped_data.startswith(b'ASAV'):
        originals.append((source_name, wrapped_data))

    if not originals:
        raise ValueError('No wrapped story slots to match.')
    if not zipfile.is_zipfile(io.BytesIO(donor_data)):
        raise ValueError('Select a decoded ZIP containing the original story wrappers.')
    with zipfile.ZipFile(io.BytesIO(donor_data)) as donor:
        names = set(donor.namelist())
        for name, original in originals:
            candidates = [slot for slot in saves if (
                slot == name if archive_input else slot.rsplit('/', 1)[-1].casefold() == name.casefold()
            )]
            for slot in candidates:
                folder, separator, basename = slot.rpartition('/')
                companion = folder + separator + 'chives.dat'
                if companion in names:
                    retained_name, retained = unpack_story_wrapper(donor.read(companion))
                    if retained_name.casefold() == basename.casefold() and retained == original:
                        break
            else:
                raise ValueError(f'The decoded ZIP has no matching retained wrapper for {name}.')
    return donor_data, saves, members


def _decode_asav(data):
    '''A Save decoded from a verified game-level ASAV, or None if unsupported or invalid.'''
    import asav
    try:
        if asav.header(data)['flags'] != (asav.ENCRYPTED | asav.INTEGRITY) or asav.verify(data):
            return None
        save=Save(asav.decode(data))
    except ValueError:
        return None
    save.source_format='asav';save.container=bytes(data)
    return save


def source_bytes(save):
    '''The bytes the source holds for this snapshot (the ASAV for decoded snapshots).'''
    return save.container if save.container is not None else save.raw


def zip_contents(path, data=None):
    """v1.04: what is inside a ZIP (or a folder), without parsing any save: [(member, kind, size, (y, m, d, H, M, S))].
    kind: 'story' (an editable story save), 'wrapped' (an ASAV / SLAYER1 story copy) or 'other'."""
    p = Path(path)
    if data is None and p.is_dir(): data = folder_zip(p)
    out = []
    with zipfile.ZipFile(p if data is None else io.BytesIO(data)) as z:
        for i in z.infolist():
            if i.is_dir(): continue
            with z.open(i) as f: sig = f.read(8)
            if sig[:4] == b'JSAV': kind = 'story'
            elif sig[:4] == b'ASAV' and wrapped_story(i.filename): kind = 'story'
            elif sig == b'SLAYER1\0': kind = 'wrapped'
            else: kind = 'other'
            out.append((i.filename, kind, i.file_size, i.date_time))
    return out


def load(path, data=None, members=None, only=None):
    """Parse a source, optionally collecting its member names and classifications.
    only (v1.04): a set of ZIP members to open; other story saves are listed but not parsed (saving keeps them as is)."""
    p=Path(path)
    if data is None and p.is_dir():
        data=folder_zip(p)
    source=p if data is None else io.BytesIO(data)
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            infos=z.infolist()
            if len({i.filename for i in infos})!=len(infos): raise ValueError('Duplicate ZIP member names')
            saves={};encrypted=False;wrapped=None
            for i in infos:
                if i.is_dir(): continue
                with z.open(i) as f: signature=f.read(8)
                magic=signature[:4]
                if magic!=b'JSAV':
                    if magic==b'ASAV' and wrapped_story(i.filename) and only is not None and i.filename not in only:
                        if members is not None:members.append((i.filename,'Story save (not opened)'))
                        continue
                    if magic==b'ASAV' and wrapped_story(i.filename):
                        decoded=_decode_asav(z.read(i))
                        if decoded is not None:
                            saves[i.filename]=decoded
                            if members is not None:members.append((i.filename,'Editable ASAV story save'))
                            continue
                        wrapped=wrapped or i.filename
                        kind='Wrapped ASAV story save'
                    elif signature == b'SLAYER1\0' and i.filename.rsplit('/', 1)[-1].casefold() == 'chives.dat':
                        wrapped=wrapped or i.filename
                        kind='Wrapped SLAYER1 story save'
                    elif looks_encrypted(i.filename,i.file_size):
                        encrypted=True
                        kind='Likely encrypted PS5 image'
                    else:
                        kind='Companion or other file'
                    if members is not None:members.append((i.filename,kind))
                    continue
                if only is not None and i.filename not in only:
                    if members is not None:members.append((i.filename,'Story save (not opened)'))
                    continue
                if i.file_size>MAX_JSAV_BYTES: raise ValueError('JSAV exceeds 64 MiB safety limit')
                saves[i.filename]=Save(z.read(i))
                if members is not None:members.append((i.filename,'Editable JSAV v3'))
            if not saves and only:raise ValueError('None of the chosen saves is in this ZIP any more.')
            if not saves:
                if wrapped is not None:raise WrappedStoryError(wrapped_story_error(wrapped))
                raise ValueError(ENCRYPTED_MSG if encrypted else explain(b'PK'))
            return saves
    if (p.stat().st_size if data is None else len(data))>MAX_JSAV_BYTES:
        raise ValueError("JSAV exceeds 64 MiB safety limit")
    if data is None:data=p.read_bytes()
    if data.startswith(b'ASAV') and wrapped_story(p.name):
        decoded=_decode_asav(data)
        if decoded is None:raise WrappedStoryError(wrapped_story_error(p.name))
        if members is not None:members.append((p.name,'Editable ASAV story save'))
        return {p.name:decoded}
    if data.startswith(b'SLAYER1\0'):
        name, payload = unpack_story_wrapper(data)
        decoded = _decode_asav(payload)
        if decoded is None:
            raise WrappedStoryError(wrapped_story_error(p.name))
        decoded.source_format = 'slayer1'
        decoded.container = data
        if members is not None: members.append((p.name, f'Editable SLAYER1 story save ({name})'))
        return {p.name: decoded}
    if data[:4]!=b'JSAV' and looks_encrypted(p.name,len(data)):raise ValueError(ENCRYPTED_MSG)
    if data[:4]!=b'JSAV' or len(data)<8 or data[4:8]!=b'\x03\0\0\0':raise ValueError(explain(data[:16]))
    save=Save(data)
    if members is not None:members.append((p.name,'Editable JSAV v3'))
    return {p.name:save}

def walk(obj,path=()):
    if isinstance(obj,dict):
        for k,v in obj.items(): yield from walk(v,path+(k,))
    elif isinstance(obj,list):
        for i,v in enumerate(obj):yield from walk(v,path+(i,))
    else:yield path,obj

def differences(a,b,path=()):
    if type(a)!=type(b):yield path,a,b
    elif isinstance(a,dict):
        for k in dict.fromkeys([*a,*b]):
            if k not in a or k not in b:yield path+(k,),a.get(k,'<missing>'),b.get(k,'<missing>')
            else:yield from differences(a[k],b[k],path+(k,))
    elif isinstance(a,list):
        for i in range(max(len(a),len(b))):
            if i>=len(a) or i>=len(b):yield path+(i,),a[i] if i<len(a) else '<missing>',b[i] if i<len(b) else '<missing>'
            else:yield from differences(a[i],b[i],path+(i,))
    elif not typed_equal(a,b):yield path,a,b
