"""RenHDrum's library (detailed haptics for DualSense, Switch Pro, Xbox and Flydigi Apex 5 pads), fetched from the
project's own GitHub release or copied from a local build: renhdrum.dll on Windows, librenhdrum.so on Linux.
runtime/input.c loads it from the game's folder when renhdrum = auto (runtime/third_party/renhdrum/).

RenHDrum is MIT OR Apache-2.0, so unlike installer/fsr4.py and installer/dlss.py there is no license to accept: the
source is pinned (COMMIT) and so is each file's size and SHA-256, and the two license texts, the NOTICE and the license
of the Opus codec inside the library go next to it, as the licenses ask of copies. The download and hash check are installer/fsr4.py's; a failure is a
warning and setup goes on without the library. A newer build is taken by changing COMMIT, RELEASE and the hashes: the pin
is what lets setup check each file. --renhdrum off (the window's checkbox) fetches nothing and leaves files already there alone.

The vendored bridge is the one of victoria4dx/RenHDrum (branch flydigi-apex5), which adds the Flydigi Apex 5, and so are
the libraries: .github/workflows/renhdrum-libs.yml builds them from COMMIT, and they are attached to this fork's own
release RELEASE names. --renhdrum-source PATH (or DKB_RENHDRUM_SOURCE) takes a local build instead of the download
(local_files, copy).
"""
import hashlib
import os
import platform
import sys
from pathlib import Path

from .fsr4 import FetchError, _get, _sha256

TAG = 'v0.8.1'   # RenHDrum's version
COMMIT = '18a043b0890edc1d4c26f24eb57ad4dd9e74e9e4'   # of victoria4dx/RenHDrum
RELEASE = 'https://github.com/victoria4dx/dkb-pc-recomp-3d/releases/download/v0.7.3.1/'
RAW = 'https://raw.githubusercontent.com/victoria4dx/RenHDrum/' + COMMIT + '/'
# (url, name in the install folder, size, SHA-256)
LICENSES = (
    (RAW + 'LICENSE-MIT', 'RenHDrum-LICENSE-MIT', 1067,
     'c5da914f2cab69c1719b4729f9a8af6db1dda3a721589846d3f06ec0703e9baf'),
    (RAW + 'LICENSE-APACHE', 'RenHDrum-LICENSE-APACHE', 11340,
     '484dc440af8a5875f0da8a64b127a155a9eca0c9006437e7d2bf811a84ab36af'),
    (RAW + 'NOTICE', 'RenHDrum-NOTICE', 6472,
     'e3521631c415edd1670b5f4f4a7df9447f8300e1ed3d98a49255fcfd718cd996'),
    (RAW + 'vendor/opus/COPYING', 'RenHDrum-LICENSE-OPUS', 1945,
     '01e1167d54a096d123cf6dfbbeb19587278845c6481d2d66d545669846079551'),
)
WINDOWS_FILES = ((RELEASE + 'renhdrum.dll', 'renhdrum.dll', 1052672,
                  '356940886f11ce17d88dd105b517acd669edd622d15928933ce0bb66358db70f'),) + LICENSES
LINUX_FILES = ((RELEASE + 'librenhdrum-linux-x64.so', 'librenhdrum.so', 1058344,
                '38cfbdc8dccc92ad4a0799d5de0644cd1ec9cd901212a07ecf7ce2f967fa106c'),) + LICENSES
LINUX_ARM64_FILES = ((RELEASE + 'librenhdrum-linux-arm64.so', 'librenhdrum.so', 946824,
                      '343bd3efe4adb4faefac8d8c37128231f87fe744aa19c52be368fa11bb151686'),) + LICENSES
FILES = (WINDOWS_FILES if not sys.platform.startswith('linux') else
         LINUX_ARM64_FILES if platform.machine().lower() in ('aarch64', 'arm64') else LINUX_FILES)
LIBRARY = FILES[0][1]

__all__ = ['FetchError', 'TAG', 'COMMIT', 'FILES', 'WINDOWS_FILES', 'LINUX_FILES', 'LINUX_ARM64_FILES', 'LIBRARY',
           'total_bytes', 'installed', 'fetch', 'local_files', 'copy']


def total_bytes():
    return sum(size for _, _, size, _ in FILES)


def installed(folder):
    """True when the library and the license files are in folder with their pinned size and SHA-256."""
    try:
        return all((Path(folder) / name).stat().st_size == size and _sha256(Path(folder) / name) == sha
                   for _, name, size, sha in FILES)
    except OSError:
        return False


def fetch(folder, progress=None):
    """Fetches the library and the license files of TAG into folder, each checked before it takes its name. A file
    already there with the pinned hash is kept. progress(done_bytes) reports the bytes fetched so far."""
    folder = Path(folder)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise FetchError(str(folder), str(e)) from e
    done = 0
    for url, name, size, sha in FILES:
        out = folder / name
        try:
            keep = out.stat().st_size == size and _sha256(out) == sha
        except OSError:
            keep = False
        if not keep:
            _get(url, size, sha, out, progress, done)
        done += size
        if progress:
            progress(done)


def local_files(source):
    """A local build as (file, name in the install folder, size, SHA-256) entries, the library first. source is the
    library or the folder that holds it (cargo's target/release too); LICENSE-MIT, LICENSE-APACHE and NOTICE come along
    when they are beside it. There is no pin to check a local build against, so only what it is gets checked: a library
    of this system with RenHDrum's version function. The game checks the version itself (rh_load). Raises FetchError."""
    source = Path(source)
    lib = source / LIBRARY if source.is_dir() else source
    try:
        data = lib.read_bytes()
        if not data.startswith(b'\x7fELF' if LIBRARY.endswith('.so') else b'MZ') or b'renhdrum_version' not in data:
            raise FetchError(str(lib), f'not a {LIBRARY} of RenHDrum')
        files = [(lib, LIBRARY, len(data), hashlib.sha256(data).hexdigest())]
        for _, name, _, _ in LICENSES:
            beside = lib.with_name(name.removeprefix('RenHDrum-'))
            if beside.is_file():
                files.append((beside, name, beside.stat().st_size, _sha256(beside)))
    except OSError as e:
        raise FetchError(str(lib), e.strerror or str(e)) from e
    return files


def copy(files, folder):
    """Copies local_files' entries into folder, each under a temporary name until it is complete and has the hash
    local_files took. A file already there with that hash is kept."""
    folder = Path(folder)
    for path, name, size, sha in files:
        out, part = folder / name, folder / (name + '.part')
        try:
            if out.is_file() and _sha256(out) == sha:
                continue
            folder.mkdir(parents=True, exist_ok=True)
            data = Path(path).read_bytes()
            if len(data) != size or hashlib.sha256(data).hexdigest() != sha:
                raise FetchError(str(path), 'changed while setup copied it')
            part.write_bytes(data)
            os.replace(part, out)
        except OSError as e:   # the old file in use (dkb.exe running) or a folder not writable
            part.unlink(missing_ok=True)
            raise FetchError(name, e.strerror or str(e)) from e
