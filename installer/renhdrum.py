"""RenHDrum's library (detailed haptics for DualSense, Switch Pro, Xbox and Flydigi Apex 5 pads), fetched from the
project's own GitHub release or copied from a local build: renhdrum.dll on Windows, librenhdrum.so on Linux.
runtime/input.c loads it from the game's folder when renhdrum = auto (runtime/third_party/renhdrum/).

RenHDrum is MIT OR Apache-2.0, so unlike installer/fsr4.py and installer/dlss.py there is no license to accept: the
release is pinned (TAG) and so is each file's size and SHA-256, and the two license texts and the NOTICE of that tag go
next to the library, as the licenses ask of copies. The download and hash check are installer/fsr4.py's; a failure is a
warning and setup goes on without the library. A newer release is taken by bumping TAG and the hashes: the pin is what
lets setup check each file. --renhdrum off (the window's checkbox) fetches nothing and leaves files already there alone.

The vendored bridge is the one of victoria4dx/RenHDrum (branch flydigi-apex5), which adds the Flydigi Apex 5. That fork
has no release yet, so the pin is upstream's: with it the Apex 5 plays the grips, and its force triggers need a library
built from the fork. --renhdrum-source PATH (or DKB_RENHDRUM_SOURCE) takes such a build instead of the download
(local_files, copy). When the fork publishes a release, point RELEASE, RAW and TAG at it and take its hashes.
"""
import hashlib
import os
import sys
from pathlib import Path

from .fsr4 import FetchError, _get, _sha256

TAG = 'v0.8.1'
RELEASE = 'https://github.com/trzz1214/RenHDrum/releases/download/' + TAG + '/'
RAW = 'https://raw.githubusercontent.com/trzz1214/RenHDrum/' + TAG + '/'
# (url, name in the install folder, size, SHA-256)
LICENSES = (
    (RAW + 'LICENSE-MIT', 'RenHDrum-LICENSE-MIT', 1067,
     'c5da914f2cab69c1719b4729f9a8af6db1dda3a721589846d3f06ec0703e9baf'),
    (RAW + 'LICENSE-APACHE', 'RenHDrum-LICENSE-APACHE', 11340,
     '484dc440af8a5875f0da8a64b127a155a9eca0c9006437e7d2bf811a84ab36af'),
    (RAW + 'NOTICE', 'RenHDrum-NOTICE', 6179,
     '60aaaf441287912ef8633f63ebaa5a582ac41085ef14daea0057eba0c7bacc6e'),
)
WINDOWS_FILES = ((RELEASE + 'renhdrum.dll', 'renhdrum.dll', 1051136,
                  '269831dd5933475269638d65bce6dae48fdc38bc37a04d6e877ca209f5d5a11c'),) + LICENSES
LINUX_FILES = ((RELEASE + 'librenhdrum-linux-x64.so', 'librenhdrum.so', 1056288,
                '3c3e5432388762dd56e06a2a5d50fb19b374b201008c6c345d2e18f2a464be39'),) + LICENSES
FILES = LINUX_FILES if sys.platform.startswith('linux') else WINDOWS_FILES
LIBRARY = FILES[0][1]

__all__ = ['FetchError', 'TAG', 'FILES', 'WINDOWS_FILES', 'LINUX_FILES', 'LIBRARY', 'total_bytes', 'installed', 'fetch',
           'local_files', 'copy']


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
