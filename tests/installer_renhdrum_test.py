"""installer/renhdrum.py: RenHDrum's download, against a local HTTP server with stand-in files (no network, no real DLL),
and its local source.

The pinned table (FILES) is replaced by stand-ins pointing at the local server. Checked: fetch() puts the DLL and the
license files in place and installed() then holds; a file whose bytes differ is refused and leaves no file and no .part
behind; the real table is one RenHDrum release with a size and a SHA-256 on every file, the DLL and the licenses of
MIT OR Apache-2.0 among them. A local build is taken from its folder or its file, with the license files beside it, and
anything that is no RenHDrum library is refused.
"""
import hashlib
import http.server
import re
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from installer import renhdrum  # noqa: E402

BLOBS = {'dll': b'MZ renhdrum' + bytes(range(256)) * 20, 'mit': b'Stand-in MIT.\n' * 5, 'apache': b'Stand-in Apache.\n' * 9}
NAMES = {'dll': 'renhdrum.dll', 'mit': 'RenHDrum-LICENSE-MIT', 'apache': 'RenHDrum-LICENSE-APACHE'}


class Handler(http.server.BaseHTTPRequestHandler):
    served = {}

    def do_GET(self):
        data = Handler.served.get(self.path.lstrip('/'))
        if data is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class RenhdrumTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}/'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        Handler.served = dict(BLOBS)
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        files = tuple((self.base + key, NAMES[key], len(data), hashlib.sha256(data).hexdigest())
                      for key, data in BLOBS.items())
        self.pins = mock.patch.object(renhdrum, 'FILES', files)
        self.pins.start()
        self.addCleanup(self.pins.stop)

    def test_fetch_and_keep(self):
        self.assertFalse(renhdrum.installed(self.dir))
        seen = []
        renhdrum.fetch(self.dir, seen.append)
        self.assertTrue(renhdrum.installed(self.dir))
        self.assertEqual(seen[-1], renhdrum.total_bytes())
        Handler.served = {}   # present with the pinned hash: kept, so no request is needed
        renhdrum.fetch(self.dir)

    def test_wrong_bytes_refused(self):
        Handler.served['dll'] = BLOBS['dll'][:-1] + b'!'
        with self.assertRaises(renhdrum.FetchError) as caught:
            renhdrum.fetch(self.dir)
        self.assertEqual(caught.exception.args[0], 'renhdrum.dll')
        self.assertFalse((self.dir / 'renhdrum.dll').exists())
        self.assertFalse((self.dir / 'renhdrum.dll.part').exists())

    def test_pinned_release(self):
        self.pins.stop()
        licenses = ['RenHDrum-LICENSE-MIT', 'RenHDrum-LICENSE-APACHE', 'RenHDrum-NOTICE', 'RenHDrum-LICENSE-OPUS']
        self.assertEqual([name for _, name, _, _ in renhdrum.WINDOWS_FILES], ['renhdrum.dll', *licenses])
        for files in (renhdrum.LINUX_FILES, renhdrum.LINUX_ARM64_FILES):
            self.assertEqual([name for _, name, _, _ in files], ['librenhdrum.so', *licenses])
        commit = ROOT / 'runtime/third_party/renhdrum/UPSTREAM_COMMIT'   # the library and the bridge are of one commit
        self.assertEqual(commit.read_text(encoding='utf-8').strip(), renhdrum.COMMIT)
        header = ROOT / 'runtime/third_party/renhdrum/renhdrum.h'
        version = re.search(r'^#define RENHDRUM_VERSION (0x[0-9a-fA-F]+)$', header.read_text(encoding='utf-8'), re.MULTILINE)
        self.assertIsNotNone(version)
        major, minor, patch = map(int, renhdrum.TAG.removeprefix('v').split('.'))
        # the library may be any patch release of the vendored header's version (docs/dkb-testing.md)
        self.assertEqual(int(version[1], 16) >> 8, major << 8 | minor)
        for url, _, size, sha in renhdrum.WINDOWS_FILES + renhdrum.LINUX_FILES + renhdrum.LINUX_ARM64_FILES:
            self.assertTrue(url.startswith('https://'))
            self.assertTrue(url.startswith((renhdrum.RELEASE, renhdrum.RAW)))
            self.assertGreater(size, 0)
            self.assertEqual(len(sha), 64)
        self.pins.start()

    def test_local_build(self):
        lib = (b'\x7fELF' if renhdrum.LIBRARY.endswith('.so') else b'MZ') + b' stand-in renhdrum_version'
        build, out = self.dir / 'build', self.dir / 'out'
        build.mkdir()
        (build / renhdrum.LIBRARY).write_bytes(lib)
        (build / 'NOTICE').write_bytes(b'Stand-in notice.')
        for source in (build, build / renhdrum.LIBRARY, str(build)):
            files = renhdrum.local_files(source)
            self.assertEqual([(path.name, name) for path, name, _, _ in files],
                             [(renhdrum.LIBRARY, renhdrum.LIBRARY), ('NOTICE', 'RenHDrum-NOTICE')])
            self.assertEqual(files[0][2:], (len(lib), hashlib.sha256(lib).hexdigest()))
        renhdrum.copy(files, out)
        self.assertEqual(sorted(p.name for p in out.iterdir()), sorted([renhdrum.LIBRARY, 'RenHDrum-NOTICE']))
        self.assertEqual((out / renhdrum.LIBRARY).read_bytes(), lib)
        (build / renhdrum.LIBRARY).write_bytes(lib + b' rebuilt')   # after local_files hashed it: not taken, no .part left
        (out / renhdrum.LIBRARY).unlink()
        with self.assertRaises(renhdrum.FetchError):
            renhdrum.copy(files, out)
        self.assertEqual([p.name for p in out.iterdir()], ['RenHDrum-NOTICE'])

    def test_local_build_refused(self):
        for data in (None, b'MZ some other library', b'renhdrum_version in a text file'):
            if data is not None:
                (self.dir / renhdrum.LIBRARY).write_bytes(data)
            with self.assertRaises(renhdrum.FetchError) as caught:
                renhdrum.local_files(self.dir)
            self.assertIn(renhdrum.LIBRARY, caught.exception.args[0])

    def test_library_for_this_host(self):
        self.pins.stop()
        try:
            if sys.platform.startswith('linux'):
                self.assertEqual(renhdrum.FILES[0][1], 'librenhdrum.so')
            elif sys.platform == 'win32':
                self.assertEqual(renhdrum.FILES[0][1], 'renhdrum.dll')
            else:
                self.skipTest('setup fetches RenHDrum on Windows and Linux only')
        finally:
            self.pins.start()


if __name__ == '__main__':
    unittest.main()
