"""File-only helpers for the Stage07 Cycles queue. No Blender process is started."""
from pathlib import Path
import hashlib
import json
import struct
import zlib

PERIODS = ('01_Dawn', '02_Sunrise', '03_Noon', '04_Sunset', '05_Night')
LAYERS = ('Full', 'Foreground', 'Land', 'Coast', 'Ocean', 'Sky', 'Composite')
PILOT = {3: (192, 1), 2: (14,), 5: (146,)}
WORK_SHA = 'e2ac27e1fb5e77565bf7d222022edbc4875e617a0d6d2bad263ba2369da1f92c'


def sha(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def check_exr(path, layer):
    # This queue writes only single-part ZIP (16 rows), RGBA half scanlines.
    data = path.read_bytes()
    if data[:8] not in (bytes.fromhex('762f310102000000'), bytes.fromhex('762f310102040000')):
        raise ValueError(f'Unexpected OpenEXR file {path}')
    pos, fields = 8, {}
    while data[pos]:
        end = data.index(0, pos)
        key = data[pos:end]
        pos = data.index(0, end+1)+1
        length, = struct.unpack_from('<I', data, pos)
        pos += 4
        fields[key] = data[pos:pos + length]
        pos += length
    pos += 1
    w, h = (1920, 1080) if layer == 'Full' else (2000, 1112)
    if (fields[b'compression'] != b'\x03' or
            struct.unpack('<4i', fields[b'dataWindow']) != (0, 0, w-1, h-1)):
        raise ValueError('Unexpected compression or image size')
    channels = fields[b'channels']
    if len(channels) != 73 or {channels[i:i+2] for i in range(0,72,18)} != {b'R\0',b'G\0',b'B\0',b'A\0'} or any(
            struct.unpack_from('<i', channels, i+2)[0] != 1 for i in range(0,72,18)):
        raise ValueError('Expected four half channels')
    chunks = (h + 15) // 16
    for i, off in enumerate(struct.unpack_from(f'<{chunks}Q', data, pos)):
        row, n = struct.unpack_from('<iI', data, off)
        expected = w * 8 * min(16, h - i * 16)
        blob = data[off+8:off+8+n]
        if row != i*16 or len(blob) != n or n > expected or (n < expected and len(zlib.decompress(blob)) != expected):
            raise ValueError(f'Damaged block {i} in {path}')
    return hashlib.sha256(data).hexdigest()


def filename(period, frame, layer):
    if period not in range(1,6) or frame not in range(1,193) or layer not in LAYERS:
        raise ValueError('Period, frame or layer outside scope')
    return f'{PERIODS[period-1]}_1080p_{layer}_{frame:04}.exr'


def receipt(folder, name, inputs):
    """Accept only a complete layer with its own checksum and matching upstream plates."""
    for path in sorted(folder.glob(f'v*/{name}'), reverse=True):
        try:
            stamp = json.loads(path.with_suffix('.json').read_text(encoding='utf8'))
            if (stamp['inputs'] == inputs and path.stat().st_size == stamp['size']
                    and sha(path) == stamp['sha256']):
                return path, stamp['sha256']
        except (ValueError, KeyError, OSError, TypeError):
            continue
    return None


def fresh(folder, name):
    for v in range(1,10000):
        path = folder/f'v{v:04}'/name
        if not path.exists() and not path.with_suffix('.json').exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            return path
    raise FileExistsError(name)


def commit(path, layer, inputs):
    digest = check_exr(path, layer)
    with path.with_suffix('.json').open('x', encoding='utf8') as out:
        json.dump(dict(size=path.stat().st_size, sha256=digest, inputs=inputs), out)
    return digest
