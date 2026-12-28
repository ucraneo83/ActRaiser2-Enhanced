# Drop your ActRaiser 2 (USA) ROM here

This project ships **no game data**. To build and play, put a ROM you legally own in this folder:

```
roms/ActRaiser 2 (USA).sfc
```

- Region: **USA** (Model SNS-A8-USA). The headline Enhanced work targets the US release.
- Accepted: an unheadered `.sfc`/`.smc` (a 512-byte copier header is dropped automatically).
- Nothing in this `roms/` folder is committed or distributed — it is git-ignored.

Once the ROM is here, the build verifies its header (retail USA = **HiROM, no coprocessor,
no SRAM**, CRC-32 `4901f718`, No-Intro verified) and recompiles it to a native executable. See [../docs/BRINGUP.md](../docs/BRINGUP.md).

> ROMs and game data never leave this machine and never go to GitHub (project rule).
