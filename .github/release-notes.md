DKB Recomp 3D is a fork of [DKB Recomp](https://github.com/Lucas-blip-png/dkb-pc-recomp), the native PC version of *Donkey Kong Bananza* (Switch 2). It is DKB Recomp 0.7.3 with **stereoscopic 3D** and **detailed haptics for the Flydigi Apex 5** added. It is an unofficial build: please report problems with it [here](https://github.com/victoria4dx/dkb-pc-recomp-3d), not to the original project.

**The packages hold no game data.** The setup builds the game on your own PC from your own dump. Stereoscopic 3D needs the 3.2.0 update.

## What this fork adds

### Stereoscopic 3D

Turn it on in **F1 > Display > Stereoscopic 3D**. It is off by default, and every setting works without a restart.

- **Two real camera views**, one per eye, with lights, shadows and reflections matched to each eye.
- **Side by side and over-under**, each at half or full size, for 3D TVs, projectors and headset viewers.
- **LeiaSR** for glasses-free displays such as Acer SpatialLabs and Samsung Odyssey 3D. It uses the runtime that comes with the display's own software, so have that installed.
- **Automatic convergence** follows the scene and starts afresh at camera cuts. A fixed setting is there too.
- **3D strength and depth limit** go from 0 to 300, and 50 is the default. If you see ghosting, lower the depth limit first.

3D costs about twice the GPU time of 2D (1.8 to 2.0 times in four scenes on an RTX 5090). While it is on, DLSS, FSR 3.1, FSR 4, XeSS, frame generation and Reflex 2 Frame Warp pause, because they would mix the two eyes. All settings are explained in [docs/stereo-3d.md](https://github.com/victoria4dx/dkb-pc-recomp-3d/blob/bananza/docs/stereo-3d.md).

### Flydigi Apex 5 haptics

The setup downloads [RenHDrum](https://github.com/trzz1214/RenHDrum) with [Apex 5 support](https://github.com/victoria4dx/RenHDrum/tree/flydigi-apex5). The game's HD vibration plays on the pad's two grip motors, and on Windows its force triggers respond as well, over the cable or the 2.4 GHz receiver. DualSense, Switch Pro and Xbox pads work as in the original.

Turn it on with **F1 > Controls > Detailed haptics (RenHDrum)**, then restart the game.

### Everything in DKB Recomp 0.7.3

Quick updates, separate dead zones for each stick, frame rate limits up to 240 and more: see the [original release notes](https://github.com/Lucas-blip-png/dkb-pc-recomp/releases/tag/v0.7.3).

## Install on Windows

1. Download `DKB-Launcher.exe` below and put it in a folder of its own.
2. Start it and choose your game dump (`.nup`, `.nx` or extracted folders).
3. Wait while it builds the game, then press Play.

The launcher looks for updates in this fork, so it keeps the 3D version. `DKB-Setup-<version>-windows.zip` is the same setup without the launcher's updates.

**Already using the original DKB Recomp?** Use this launcher in a new folder. The original launcher would replace this version with one without 3D. Your saves are in the `profile` folder of the game's install folder: copy that folder over to keep them.

## Linux (preview, not tested)

`DKB-Setup-…-x86_64.AppImage` (or `-aarch64.AppImage` for 64-bit ARM) contains everything the setup needs: make it executable and run it. The code compiles on Linux, but nobody has played this 3D version there yet, and LeiaSR on Linux has never run. It would need the LeiaSR runtime 1.39 or later.

There is no macOS package: stereoscopic 3D has never been tried there, so use the original project's.

## Tested

- Windows 11 with an RTX 5090: side by side in five areas of the game, and LeiaSR on a Samsung Odyssey 3D G90XF. LeiaSR was last tried on that display one version earlier (based on 0.7.2); the 3D code is the same.
- **Not tested:** playing on Linux, AMD and Intel graphics cards, HDR output together with 3D, and the Apex 5 haptics inside this game.

## Files

| File | What it is |
|---|---|
| `DKB-Launcher.exe` | Start here on Windows |
| `DKB-Setup-…-windows.zip` | The setup and its tools, which the launcher downloads |
| `dkb-release.txt` | Version and checksums for the launcher |
| `renhdrum.dll`, `librenhdrum-linux-*.so` | RenHDrum with Apex 5 support, which the setup downloads |
| `DKB-Setup-…-x86_64.AppImage`, `-aarch64.AppImage`, `-linux-x86_64.tar.gz` | Linux previews |

## Credits

[DKB Recomp](https://github.com/Lucas-blip-png/dkb-pc-recomp) by Lucas and its contributors, and [RenHDrum](https://github.com/trzz1214/RenHDrum) by Three-Dola. All other sources and licenses are in [THIRD_PARTY_NOTICES.md](https://github.com/victoria4dx/dkb-pc-recomp-3d/blob/bananza/THIRD_PARTY_NOTICES.md).
