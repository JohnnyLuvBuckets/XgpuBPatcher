# XGPU-B Transplant Cerbios Patcher

Patches a **stock Cerbios 3.1.0 Hybrid Beta** image so an original Xbox with a **transplanted 1.6 GPU (XGPU-B)** boots and runs stably on a 1.0 – 1.4 motherboard.

Stock Cerbios picks its memory and video setup from the board revision. A 1.0–1.4 board with an XGPU-B gets the wrong setup, which shows up as memory errors, FRAGs, wrong colours and freezes. This tool rewrites a handful of entries in Cerbios's startup table so the transplanted GPU gets the setup it needs.

> **Using an HDMI board?** Set **Clock Phase** to **0** in X-HD-Config, or you'll see random white and red spots on the screen. See [After flashing](#after-flashing).

**This tool does not include Cerbios.** You supply your own copy of the stock image and the patch is applied on your PC. Cerbios belongs to the Cerbios team; please don't redistribute patched images.

---

## Supported configurations

| RAM configuration | Cerbios build you need | Status |
|---|---|---|
| 64 MB stock (OEM chips, 4 positions) | Standard: `Cerbios_Hybrid_V3.1.0_Beta.bin` | Tested on a v1.4 Focus board: 0 FRAGs in 10 cold boots, 0 errors in memory, GPU and hard-drive stress tests |
| 128 MB OEM Samsung chips (all 8 positions) | Standard: `Cerbios_Hybrid_V3.1.0_Beta.bin` | Uses donor 1.6 calibration values verified on transplant boards |

**Board revisions:**
- **1.0 / 1.1 (Conexant) with OEM RAM:** takes the 1.6 boot path only when the GPU reports revision D3 (XGPU-B), forces the calibration values, uses 1.0/1.1 pad values and leaves the encoder setup alone. Verified with 64 MB and with 128 MB. For 128 MB it uses 0x1214 = AAAAAAAA and 0x122C = 88888888: 0 frags in 10 cold boots after unplugging the power. With 0x122C = AAAAAAAA the first boot or two after unplugging fragged, and 0x1214 = 68686868 fragged 7 of 10.
- **1.2 / 1.3 (Conexant) with OEM RAM:** the same GPU check, plus Cerbios's own Conexant encoder setup after the 1.6 path (without it a 1.2/1.3 frags), the 1.4 64 MB calibration with memory-type byte C3 = 0x42, and stock pad values. The same image for 64 MB and 128 MB (the 128 MB donor values gave no picture on this board). Tested with both: boots to the dashboard and runs stable.
- **1.4 (Focus encoder):** force16path + Focus init. The Focus encoder init only runs if a Focus encoder is detected.

**Not supported (Cerbios):** Prehistoricman RAM modules (128 MB or 256 MB) and the 256MB Cerbios build. Only stock OEM RAM, in 4 or all 8 positions. The PrometheOS section below does support 256 MB Prehistoricman modules on 1.4 boards.

---

## How to use

### Option A: Windows app
1. Download `XgpuBPatcher.exe` from the [Releases](../../releases) page, or build it yourself (see below).
2. Click **Browse...** and pick your stock Cerbios image. It must be the standard build; the app tells you if it isn't.
3. Choose your board revision and RAM configuration.
4. Click **Patch and save...**. Your original file is never modified.
5. Compare the MD5 shown with the table below.

Windows may show "Windows protected your PC" because the app isn't code-signed. Click **More info → Run anyway**, or build it from source.

### Option B: Python scripts (no .exe)
Requires Python 3, nothing else.

```
python patch_64MB_stock.py          Cerbios_Hybrid_V3.1.0_Beta.bin      (1.4, 64 MB)
python patch_128MB_OEM.py           Cerbios_Hybrid_V3.1.0_Beta.bin      (1.4, 128 MB OEM)
python patch_64MB_v1.0-1.1.py       Cerbios_Hybrid_V3.1.0_Beta.bin      (1.0 / 1.1, 64 MB)
python patch_128MB_OEM_v1.0-1.1.py  Cerbios_Hybrid_V3.1.0_Beta.bin      (1.0 / 1.1, 128 MB OEM)
python patch_64MB_v1.2-1.3.py       Cerbios_Hybrid_V3.1.0_Beta.bin      (1.2 / 1.3, 64 MB)
python patch_128MB_OEM_v1.2-1.3.py  Cerbios_Hybrid_V3.1.0_Beta.bin      (1.2 / 1.3, 128 MB OEM)
python patch_xblast_v1.0-1.1.py     XBlastOS_0.65_RAMTESTER.bin         (XBlast RAM tester, 1.0 / 1.1)
python patch_xblast_v1.2-1.3.py     XBlastOS_0.65_RAMTESTER.bin         (XBlast RAM tester, 1.2 / 1.3)
python patch_xblast_v1.4.py         XBlastOS_0.65_RAMTESTER.bin         (XBlast RAM tester, 1.4)
python patch_prometheos.py          <PrometheOS .uf2 or .bin> <board> <ram>   (PrometheOS, see below)
```

You can also drag the .bin onto the script, or double-click the script and paste the path. The patched file is saved next to the original.

### Build the .exe yourself
No install needed. Windows already includes the compiler.
1. Put `XgpuBPatcher.cs` and `build.bat` in the same folder.
2. Double-click `build.bat`.

Or run this from a command prompt in that folder:
```
%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:winexe /out:XgpuBPatcher.exe XgpuBPatcher.cs
```

---

## XBlast RAM tester (optional)

To test the RAM on a transplant board (for example after fitting all 8 OEM chips), the app's section 5 (or `patch_xblast_v1.0-1.1.py` / `patch_xblast_v1.2-1.3.py` / `patch_xblast_v1.4.py`) patches Prehistoricman's **XBlastOS 0.65 RAMTESTER** image for the same board and RAM. It accepts his stock image or any build with the same start-up table.

| Board | Status |
|---|---|
| 1.2 / 1.3, 128 MB OEM (8 chips) | Tested: boots, extended RAM test clean |
| 1.2 / 1.3, 64 MB | Same settings, not yet tested |
| 1.4, 128 MB OEM (8 chips) | Tested: boots |
| 1.4, 64 MB | Same table, not yet tested |
| 1.0 / 1.1, 128 MB OEM (8 chips) | Tested on RamTests v2: boots (same patch as 1.2 / 1.3) |
| 1.0 / 1.1, 64 MB | Same settings, not yet tested |

On 1.0 / 1.1 and 1.2 / 1.3 it sets the RAM chips' mode register to 0x132 (the RAMTESTER's 0x232 is for Prehistoricman's modules, whose interposers swap two address lines), 0x1210 = 0, 0x1214 = 68686868 and 0x122C = AAAAAAAA. On 1.4 it replaces the whole start-up table (0x0080-0x0FEF) with the one from the build that passed on a 1.4 transplant board (forces the 1.6 path, initialises the Focus encoder, sets up the OEM chips) and sets the mode register to 0x132. Use **RamTests v2** for the extended RAM test: for it the patch also turns off v2's own write of 0x1210 = 0x110, which frags a 1.4 board. Expected MD5: RamTests v2 `cb380571b305333487d28b7cf7dc62e0`, stock RAMTESTER `6af2f5f95dfa48a1a7cf2afad44edcf3`. Flash it to a spare bank and press **eject** to start XBlast OS; the RAM tests are under **Tools**.

---

## Expected MD5s

If you start from the official stock images, your patched file should match exactly:

| Configuration | MD5 of patched image |
|---|---|
| 1.4, 64 MB stock | `fa8679098dc6bee64d0ec8593e751849` |
| 1.4, 128 MB OEM (8 chips) | `52dd22d43678a38287bc829849f5cb4a` |
| 1.0 / 1.1, 64 MB stock | `ea4ea429315539a46e93055252996484` |
| 1.0 / 1.1, 128 MB OEM (8 chips) | `9421195ac5807310fdf6c25ab92a61fd` |
| 1.2 / 1.3, 64 MB stock | `d4adb5c23cf16d9e69810ef566cf631f` |
| 1.2 / 1.3, 128 MB OEM (8 chips) | `d4adb5c23cf16d9e69810ef566cf631f` (same as 64 MB) |

## Safety checks

The app and scripts refuse to patch when:
- the file isn't a 256 KB stock Cerbios 3.1.0 Hybrid Beta image
- the Cerbios build doesn't match the selected RAM configuration
- the image has already been patched
- any byte to be changed isn't what the stock image contains

---

## After flashing

- **Enable 480p and 720p** in your dashboard's video settings. On transplant boards, 480i can drop the picture for a few seconds at a time. It's a known open issue that has been reported to the Cerbios team.
- **HDMI boards (X-HD Redux firmware): set Clock Phase to 0.** Run X-HD-Config and change **Clock Phase** to **0**. If you leave it unchanged, you'll get random white and red spots on the screen, mostly over detailed images such as game covers and textures. They look like a RAM fault, but RAM tests pass and changing RAM timings or clocks won't fix them. The firmware picks the clock phase for the board's own encoder (Conexant or Focus), but the transplanted XGPU-B needs the 1.6 board's value. The setting is saved on the HDMI board, so you only need to change it once.
- Always flash with a way to recover, such as a spare modchip bank or a programmer.

---

## What it changes

All patches are in Cerbios's startup (x-code) table. Both builds have the same table in this range, so the offsets apply to both.

| Offset | Change |
|---|---|
| 0x185 | Always take the 1.6 boot path (force16path) |
| 0x84E | End of the 1.6 path runs the Focus encoder init |
| 0x9B6 | No Focus encoder found → continue to common code |
| 0x9FE | After Focus init → continue to common code |
| 0x3BC | Memory-type byte (EEPROM C3) fixed at 0x42 |
| 0x587 | GPU reg 0x10B8 fixed (DDDD0000) |
| 0x5C6 | GPU reg 0x122C fixed (64646464 for 64 MB, AAAAAAAA for 128 MB) |
| 0x5EA | GPU reg 0x1214 fixed (88888888 for 64 MB, 68686868 for 128 MB) |

The 1214 / 122C / 10B8 values replace the calibration Cerbios would normally read from EEPROM bytes C0–C2. That calibration is tuned for the original board's GPU, not the transplanted one.

---

## Hardware guides

Board modifications needed after the GPU swap:
- [XGPU-B Swap Guide: 1.0 / 1.1 Xbox](guides/XGPU-B_Swap_Guide_1.0-1.1.pdf)
- [XGPU-B Swap Guide: 1.2 / 1.3 Xbox](guides/XGPU-B_Swap_Guide_1.2-1.3.pdf)
- [XGPU-B Swap Guide: 1.4 Xbox](guides/XGPU-B_Swap_Guide_1.4.pdf)

Board photos in the guides are based on the motherboard scans at retro.jnltech.net.

---

## Code signing policy

Windows releases of `XgpuBPatcher.exe` are built automatically by [GitHub Actions](.github/workflows/build.yml) from this repository's source.

**Status:** an application for free code signing through the SignPath Foundation open-source program is pending. Until it's approved, release builds are unsigned. Once approved, releases will carry this notice: *Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).*

**Team roles**
- Committers and reviewers: [JohnnyLuvBuckets](https://github.com/JohnnyLuvBuckets)
- Approvers: [JohnnyLuvBuckets](https://github.com/JohnnyLuvBuckets)

**Privacy policy:** this program does not transfer any information to other networked systems. It only reads the Cerbios image you select and writes the patched copy you save.

---

## Credits

- **The Cerbios team**, for Cerbios
- **Prehistoricman**, for the RAM-tester XBlast OS
- **Shawn Shakir**, for discovering that XGPU-B boards need the 1.6 boot path and building the first working Cerbios for them
- **Claude (Anthropic)**, for writing the patch code, the Windows app and the Python scripts, and co-writing the documentation
- **redoverlord**, for first attempting the XGPU-B transplant and showing it was worth pursuing

## Disclaimer

Provided as-is, with no warranty. Flashing a BIOS can leave a console unbootable if something goes wrong. Use at your own risk.


---

## PrometheOS (optional)

PrometheOS carries its own copy of Cerbios. The app's section 6 (or `patch_prometheos.py`) finds that copy inside your PrometheOS image and applies the same transplant fixes as the Cerbios patch for the board and RAM you pick. It finds the block by its layout, not by a fixed file offset, and checks every entry before writing. If anything doesn't match, nothing is saved. **This tool does not include PrometheOS:** you supply your own image.

**Accepted images:** PrometheOS 1.6.0 for Modxo (`.uf2` or `.bin`, any board: Pico, Pico 2, RP2040 Zero/Tiny, XIAO, YD, WeAct), for Xenium/OpenXenium, Aladdin, SmartXX, Xecuter and Xchanger (`.bin`), and the OpenXenium V25 image. A `.uf2` comes back as a `.uf2`; a `.bin` comes back as a `.bin`.

```
python patch_prometheos.py "Official Pico2 Prometheos V1.6.0.uf2" 1.4 256
python patch_prometheos.py "Xenium Prometheos V1.6.0.bin" 1.0-1.1 128
```
board: `1.0-1.1`, `1.2-1.3` or `1.4`.  ram: `64`, `128` or `256` (256 is 1.4 only).

What it changes inside PrometheOS's Cerbios:
- the board and RAM fixes from the matching Cerbios patch above
- all four RAM clock entries set to 133 MHz (0x330801, CPU 1400 MHz)
- 256 MB only: the Focus path goes straight to the 256 MB code, and the 256 MB calibration table is always used

| Board / RAM | Status |
|---|---|
| 1.4, 256 MB (8 Prehistoricman 256 Mbit modules) | Tested: PrometheOS 1.6.0 on a Pico 2 Modxo boots and runs at 133 MHz with these exact changes (that test image also had the eject check and boot delay). The OpenXenium V25 output is byte-identical to a hand-built image (MD5 `55ca2ba2c50f3b5f10ad5e16f88c0f19` from stock V25 `ec18d0885bb3ca2cd6178cffcfdb518a`); tested on an OpenXenium: boots |
| 1.0 / 1.1, 1.2 / 1.3, 1.4 with 64 MB or 128 MB OEM | Same fixes as the tested Cerbios builds; not yet tested inside PrometheOS |

**RP2040 Zero / Tiny boards:** supported (use `RP2040 Zero & Tiny Prometheos V1.6.0.uf2`), but boot behaviour is unpredictable on these boards, especially China clones: random FRAGs and reboot loops have been seen with every BIOS, XBlast included, on a board where the same images boot reliably from a Pico 2. If you see that, try a Pico 2 (RP2350) Modxo before blaming the patch.

Not included: the eject check and boot delay that were added by hand to some test images. Flash the result in place of your PrometheOS image, then enable 480p and 720p in the video settings.
