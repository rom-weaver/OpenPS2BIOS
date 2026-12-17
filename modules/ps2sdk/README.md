# PS2SDK memory card, controller, multitap and sound modules

The ROM packs these IOP modules from [PS2SDK](https://github.com/ps2dev/ps2sdk), so that games
can load the memory card, controller, multitap and sound drivers from `rom0:` as they do with a
retail BIOS. They
are PS2SDK's own builds, licensed under the Academic Free License 2.0 ([LICENSE](LICENSE)).

| ROM names | File | PS2SDK build |
| --- | --- | --- |
| `SIO2MAN`, `XSIO2MAN` | `sio2man.irx` | `iop/sio/sio2man`; one build serves both names |
| `MCMAN` | `mcman-old.irx` | `iop/memorycard/mcman-1300` |
| `XMCMAN` | `mcman.irx` | `iop/memorycard/mcman` |
| `MCSERV` | `mcserv-old.irx` | `iop/memorycard/mcserv-1300` |
| `XMCSERV` | `mcserv.irx` | `iop/memorycard/mcserv` |
| `PADMAN` | `padman-old.irx` | `iop/input/padman-1300` |
| `XPADMAN` | `padman.irx` | `iop/input/padman` |
| `MTAPMAN` | `mtapman-1400.irx` | `iop/sio/mtapman-1400` |
| `XMTAPMAN` | `mtapman.irx` | `iop/sio/mtapman` |
| `LIBSD` | `libsd.irx` | `iop/sound/libsd` |

[SHA256SUMS](SHA256SUMS) lists their digests. `tools/update-ps2sdk-modules.sh` copies them again
from the `ps2dev/ps2dev` image it names, or from another image set in `PS2DEV_IMAGE`. It needs
Docker.

`SDRDRV` is not included: PS2SDK's build imports `libsd` functions 30 to 33, which its `LIBSD`
does not export, so it cannot load.
