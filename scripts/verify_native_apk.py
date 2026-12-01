#!/usr/bin/env python3
"""Fail-closed structural gate for full Android native APKs (not a runtime test)."""
import argparse
import json
import struct
import sys
import zipfile

PAGE = 16384
MACHINES = {'arm64-v8a': 183, 'x86_64': 62}
REQUIRED = {'libc++_shared.so', 'libwolfie_llm.so'}


def elf_load_segments(data, machine):
    if len(data) < 64 or data[:6] != b'\x7fELF\x02\x01' or data[6] != 1:
        raise ValueError('not little-endian ELF64')
    kind, actual = struct.unpack_from('<HH', data, 16)
    if kind != 3 or actual != machine:
        raise ValueError(f'not expected ET_DYN/machine {machine}: {kind}/{actual}')
    phoff = struct.unpack_from('<Q', data, 32)[0]
    entsize, count = struct.unpack_from('<HH', data, 54)
    if entsize != 56 or not count or phoff < 64 or phoff + entsize * count > len(data):
        raise ValueError('invalid program header table')
    segments = []
    for i in range(count):
        typ, flags, offset, addr, _, filesz, memsz, align = struct.unpack_from('<IIQQQQQQ', data, phoff + i * entsize)
        if typ != 1:  # PT_LOAD
            continue
        if filesz > memsz or offset + filesz > len(data):
            raise ValueError('invalid PT_LOAD range')
        segments.append({'align': align, 'offset': offset, 'vaddr': addr,
                         'valid': align >= PAGE and align & (align - 1) == 0
                         and offset % PAGE == addr % PAGE and offset % align == addr % align})
    if not segments:
        raise ValueError('no PT_LOAD segments')
    return segments


def verify(path, expected_abis=None):
    expected_abis = set(MACHINES) if expected_abis is None else set(expected_abis)
    if not expected_abis or not expected_abis <= set(MACHINES):
        raise ValueError('invalid expected ABI set')
    errors, libraries, seen = [], [], set()
    with zipfile.ZipFile(path) as z, open(path, 'rb') as apk:
        for entry in z.infolist():
            name = entry.filename
            if not name.startswith('lib/') or not name.endswith('.so'):
                continue
            parts = name.split('/')
            if len(parts) != 3 or parts[1] not in expected_abis or not parts[2]:
                errors.append(f'{name}: unexpected ABI/path')
                continue
            if name in seen:
                errors.append(f'{name}: duplicate library')
                continue
            seen.add(name)
            row = {'name': name}
            try:
                apk.seek(entry.header_offset)
                header = apk.read(30)
                if len(header) != 30 or header[:4] != b'PK\x03\x04':
                    raise ValueError('bad local ZIP header')
                nlen, xlen = struct.unpack_from('<HH', header, 26)
                offset = entry.header_offset + 30 + nlen + xlen
                row['zip_data_offset'] = offset
                row['zip_16k'] = entry.compress_type == zipfile.ZIP_STORED and offset % PAGE == 0
                if not row['zip_16k']:
                    errors.append(f'{name}: compressed or not 16 KiB ZIP aligned')
                if entry.file_size > 256 * 1024 * 1024:
                    raise ValueError('library exceeds inspection limit')
                row['load_segments'] = elf_load_segments(z.read(entry), MACHINES[parts[1]])
                if not all(s['valid'] for s in row['load_segments']):
                    errors.append(f'{name}: invalid 16 KiB PT_LOAD alignment')
            except (ValueError, OSError, zipfile.BadZipFile, struct.error) as exc:
                errors.append(f'{name}: {exc}')
            libraries.append(row)
    for abi in expected_abis:
        for name in REQUIRED:
            if f'lib/{abi}/{name}' not in seen:
                errors.append(f'missing lib/{abi}/{name}')
    return {'apk': str(path), 'pass': not errors, 'libraries': libraries, 'errors': errors,
            'scope': 'ELF and ZIP structural gate only; not Android installation or inference'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--abi', action='append', choices=sorted(MACHINES), help='Explicit required ABI; default requires both original ABIs')
    parser.add_argument('apks', nargs='+')
    args = parser.parse_args()
    ok = True
    for path in args.apks:
        try:
            result = verify(path, args.abi)
        except (OSError, ValueError, zipfile.BadZipFile, struct.error) as exc:
            result = {'apk': path, 'pass': False, 'errors': [str(exc)]}
        print(json.dumps(result, ensure_ascii=False))
        ok &= result['pass']
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
