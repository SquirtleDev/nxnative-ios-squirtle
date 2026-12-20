"""Version 3 and version 7 Unreal paks (UE 4.21, e.g. PixARK), synthetic data only."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'dm/gfx/tools'))
import uepak


def fstr(s):
    b = s.encode() + b'\0'
    return struct.pack('<i', len(b)) + b


def entry(off, size, raw, meth, blocks, flags=0):
    b = struct.pack('<qqqi', off, size, raw, meth) + bytes(20)
    if meth:
        b += struct.pack('<i', len(blocks)) + b''.join(struct.pack('<qq', s, e) for s, e in blocks)
    return b + struct.pack('<BI', flags, 0x10000)


def pak(path, files, version):
    body, index = b'', b''
    for name, data, comp in files:
        off = len(body)
        if comp:
            z = zlib.compress(data)
            head = len(entry(0, 0, 0, 1, [(0, 0)]))
            e = entry(off, len(z), len(data), 1, [(head, head + len(z))])
            body += e + z
        else:
            e = entry(off, len(data), len(data), 0, [])
            body += e + data
        index += fstr(name) + e
    index = fstr('../../../') + struct.pack('<i', len(files)) + index
    foot = struct.pack('<IIQQ', uepak.PAK_MAGIC, version, len(body), len(index)) + bytes(20)
    if version == 7:
        foot = bytes(16) + b'\0' + foot
    elif version > 3:
        foot = b'\0' + foot
    path.write_bytes(body + index + foot)


class LegacyPakVersions(unittest.TestCase):
    def check(self, version):
        material = 'game/material.uexp'
        archive = 'game/ShaderArchive-Global-GLSL_SWITCH.ushaderbytecode'
        data = b'cooked package' * 100
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'game-Switch.pak'
            pak(path, [(material, data, True), (archive, b'archive', False)], version)
            parsed = uepak.Pak(str(path))
            with parsed.f:
                self.assertEqual(parsed.version, version)
                self.assertEqual(parsed.read(material), data)
                self.assertEqual(parsed.read(archive), b'archive')
            self.assertEqual(uepak.pak_shader_sources(str(path)), (True, True))

    def test_version_7(self):
        self.check(7)

    def test_version_3(self):
        self.check(3)


if __name__ == '__main__':
    unittest.main()
