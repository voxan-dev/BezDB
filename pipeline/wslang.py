"""Read WildStar language files (en-US.bin, de-DE.bin, fr-FR.bin) into {text id: text}.

Header (0x60 bytes): magic 'LTEX', version, then u64 fields; at 0x40: entry count, entry
offset, string store length (in UTF-16 units), string store offset. Both offsets count from the
end of the header. Each entry is (text id u32, offset into the store in UTF-16 units u32);
strings are NUL-terminated UTF-16LE.

The entry offset differs between languages (0x40 in en-US, 0x30 in de-DE), so a fixed index
position only works for English.
"""
import struct

HEADER = 0x60


def read(path):
    data = open(path, 'rb').read()
    if data[:4] != b'XETL':
        raise ValueError(f'{path}: not a language file')
    count, entry_off, _store_len, store_off = struct.unpack_from('<4Q', data, 0x40)
    base = HEADER + store_off
    out = {}
    for i in range(count):
        tid, off = struct.unpack_from('<II', data, HEADER + entry_off + i * 8)
        start = base + off * 2
        end = start
        while data[end:end + 2] != b'\0\0':
            end += 2
        if end > start:
            out[tid] = data[start:end].decode('utf-16-le', 'replace')
    return out
