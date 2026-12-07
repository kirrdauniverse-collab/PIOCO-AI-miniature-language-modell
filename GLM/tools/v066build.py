#!/usr/bin/env python3
"""v066build.py - the v066 cassette: RTLOAD01 shell + RTBOOT1M + the
14 blocks carrying the REBUILT engine (z88dk 2.5, app16.c source-fixed).

Why a rebuild: the shipped v0.6.4 rtchat16.bin's generation path is
corrupt (the matmul cycle leaks 8 stack bytes per iteration -> the
epilogue RET pulls 0x0000; proven by SP-trace AND by an independent
reference emulator run). The byte-patch (v065.4, chat.max_new=72) fixed
only root cause 1 (app16.c never calls rt_chat_init). Root cause 2
needed a rebuild from source - and the rebuild also lets app16.c carry
the max_new fix at source level (chat.greedy/chat.max_new set in main).

No motorfix here: the new binary is generated correctly (Z80 harness:
n=72 chars, clean HALT, SP intact), so patching would corrupt it.

Usage: v066build.py <rtchat16.bin> <boot16.bin> <out-dir> [tape-name]

Isolation variants (real-hardware freeze hunt, v066 follow-up):
  - GLM_v066     : rebuilt motor + rebuilt boot   (boot16.bin,  5897 B)
  - GLM_v066A    : rebuilt motor + V0.6.4 OLD boot (rboot16.bin, 5137 B)
                   -> the boot that DID reach the you> prompt on real
                   hardware in v065.4; isolates the z88dk 2.5 boot rebuild
  - GLM_v066o    : rebuilt motor + old-crt0 boot  (boot16_oldcrt0.bin, 5521 B)
  - GLM_v066B    : NO boot block at all - the shell LOADs RTBASE16
                   directly. Decisive step: the RTBOOT1M payload is
                   byte-identical between the WORKING v065.4 tape and
                   the freezing v066A tape (0 differing bytes in 15897),
                   so the boot binary is exonerated; if v066B answers
                   on the real machine, the boot's logo/blob/NMI
                   path was the environmental culprit, and the engine
                   itself is fine (its max_new=72 init answers without
                   the profile questions). If v066B still freezes, the
                   rebuilt engine's z88dk 2.5 crt0/altint start is next.

The v066B shell replaces the annoying INPUT C gate with PAUSE 0
(token 0xF2 - VERIFIED from the ROM keyword table AND Wikipedia's ZX81
character set; the 0xF1 noted earlier is LET and would have broken the
line). PAUSE 0 stacks the 5 zero FP bytes of 0 and waits for ANY key.
"""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

import t81build16 as tb

REMB, PRINT_, INPUT_, LOADB, PAUSEB = 0xEA, 0xF5, 0xEE, 0xEF, 0xF2
NL, SPACE, QUOTE, HYPHEN = 0x76, 0x00, 0x0B, 0x16


def zx_text(s):
    out = []
    for ch in s:
        if ch == " ":
            out.append(SPACE)
        elif "A" <= ch <= "Z":
            out.append(0x26 + ord(ch) - 65)
        elif "0" <= ch <= "9":
            out.append(0x1C + int(ch))
        elif ch == "-":
            out.append(HYPHEN)
        else:
            raise ValueError(f"loader text: unsafe char {ch!r}")
    return bytes(out)


def zx_quoted(s):
    return bytes([QUOTE]) + zx_text(s) + bytes([QUOTE])


def bnum(n):
    return bytes(((n >> 8) & 0xFF, n & 0xFF))


def llen(body):
    return bytes(((len(body) + 1) & 0xFF, ((len(body) + 1) >> 8) & 0xFF))


def build_loader_lines():
    lines = []

    def add(body):
        lines.append((bnum(len(lines) + 1), llen(body), body, bytes([NL])))

    add(bytes([REMB]) + zx_text("PICO AI GLM SHELL LOADER"))
    add(bytes([PRINT_]) + zx_quoted("PICO AI V066 IS LOADING"))
    add(bytes([PRINT_]) + zx_quoted("MINIATURE AI MODEL FOR 16K"))
    add(bytes([PRINT_]) + zx_quoted("IT THINKS AND WRITES ANSWERS"))
    add(bytes([PRINT_]) + zx_quoted("13 TOPIC PACKS RIDE THE TAPE"))
    add(bytes([PRINT_]) + zx_quoted("PRESS PLAY THEN PRESS ENTER"))
    add(bytes([PRINT_]) + zx_quoted("LOADING IS SLOW - STAY CALM"))
    add(bytes([INPUT_, 0x28]))
    add(bytes([LOADB, QUOTE]) + tb.zx_name("RTBOOT1M") + bytes([QUOTE]))
    prog = b"".join(h + l + b + n for h, l, b, n in lines) + bytes([NL])
    return prog


def build_loader_lines_b(ver="V066D", load_name="RTBASE16"):
    """v066B/C shell: NO boot chain, NO INPUT gate. PAUSE 0 waits for any
    key (token 0xF2 = PAUSE, verified; FP(0) = 5 zero bytes), then the
    next line LOADs the engine's first block, whose own line 2
    (IF USR 16514=1 THEN LOAD ...) chains the rest of the tape.

    v066C FIX: the number literal MUST start with a digit character
    ('0' = 0x1C). The ROM's runtime expression parser SCANNING ($0F55)
    only enters S-STK-DEC ($106F) on a digit char; a bare 0x7E falls
    through to S-FUNCT (SUB +C4; JR C,REPORT-C) -> REPORT C Nonsense.
    Canon: F2 1C 7E 00 00 00 00 00 (token + '0' + marker + FP(0)).
    The v066B line was F2 7E 00 00 00 00 00 - the missing 0x1C made the
    shell abort with REPORT C instead of waiting for a key. (The same
    digit+marker+FP recipe zx_digits()+0x7E+zx_fp() uses everywhere.)"""
    lines = []

    def add(body):
        lines.append((bnum(len(lines) + 1), llen(body), body, bytes([NL])))

    add(bytes([REMB]) + zx_text("PICO AI GLM SHELL LOADER"))
    add(bytes([PRINT_]) + zx_quoted(f"PICO AI {ver} IS LOADING"))
    add(bytes([PRINT_]) + zx_quoted("MINIATURE AI MODEL FOR 16K"))
    add(bytes([PRINT_]) + zx_quoted("PRESS PLAY THEN ANY KEY"))
    add(bytes([PAUSEB, 0x1C, 0x7E, 0, 0, 0, 0, 0]))  # PAUSE 0: '0'+marker+FP(0)
    add(bytes([LOADB, QUOTE]) + tb.zx_name(load_name) + bytes([QUOTE]))
    prog = b"".join(h + l + b + n for h, l, b, n in lines) + bytes([NL])
    return prog


def boot_chain_payload(boot_bin):
    """RTBOOT01 image (FULL) from the NEW boot16.bin, NXTLIN patched to
    PROG for the mid-chain resume (same recipe as v065.3)."""
    code = boot_bin
    img = tb.build_boot(code)
    assert img[0x20] | img[0x21] << 8 == tb.DFILE, "boot $4029 not D_FILE"
    out = bytearray(img)
    out[0x20:0x22] = tb.le16(tb.PROG)
    return bytes(out)


def main():
    code_bin, boot_bin, out_dir = sys.argv[1:4]
    tape_name = sys.argv[4] if len(sys.argv) > 4 else "GLM_v066_RT16_TOPICS.t81"
    # bootless shell mode: v066B (the first bootless variant, broken
    # PAUSE line) and v066C (fixed PAUSE + engine-side blob install)
    mode_b = any(t in tape_name.lower() for t in ("v066b", "v066c", "v066d"))
    # v066E: the PROVEN v065.4 chain (shell + RTBOOT1M boot + engine blocks)
    # but with the FIXED engine; the boot installs the display blob itself
    # (boot16_v064.bin contains CALL $7A40 + CALL $0F2B) and asks the
    # profile questions, exactly like the chain that reached you> on the
    # real machine. The shell keeps the PAUSE 0 gate (no INPUT C).
    mode_e = "v066e" in tape_name.lower()
    code = open(code_bin, "rb").read()
    boot = b""
    if not mode_b:
        boot = open(code_bin and boot_bin, "rb").read()
    # the rebuilt sizes: engine 13206 (v066C: CALL $7A40 in main,
    # -4 B vs the v066 13210); boot may be the 2.5 rebuild (5897),
    # the old-crt0 rebuild (5521) or the shipped v0.6.4 binary (5137) -
    # guard against one-byte shifts only (the v0.5.6 lesson)
    # v066C engine: 13206 (2.5 crt0); v066D engine: 12648 (OLD 1.8 crt0,
    # the real-hardware-proven startup - see zx81/v066d_crt0.asm)
    # v066F engine: 12662 (v066D crt0 + feltetel nelkuli SLOW belépés + AF'
    # mentés/visszatöltés a save81/restore81-ben - a bevalt v0.6.4-es
    # crt0-forma pontos mása, a 2.5-ös zcc IF-gardjainak kikerülésével)
    assert len(code) in (13206, 12648, 12662, 12778, 13110, 12899, 12974, 13012, 12859), \
        f"engine is {len(code)} B, want ... (12859 = v066I: a clib getk kiesett, helyette getk_raw, restore81 es zx81toasc nelkul)"
    assert mode_b or len(boot) in (5137, 5521, 5897, 5313, 5098, 5173, 5140, 4987), \
        f"boot is {len(boot)} B, want ... (4987 = v066I boot a getk_raw fixxel)"
    if mode_e:
        assert len(boot) == 5137, "v066E needs the proven v0.6.4 boot (5137 B)"
    os.makedirs(out_dir, exist_ok=True)

    # the shell block (FULL, first on tape)
    vers = {"v066b": "V066B", "v066c": "V066C", "v066d": "V066D", "v066e": "V066E", "v066f": "V066F", "v066g": "V066G", "v066h": "V066H", "v066i": "V066I"}
    mode_ver = next((t for t in ("v066i", "v066h", "v066g", "v066f", "v066e", "v066d", "v066c", "v066b")
                     if t in tape_name.lower()), None)
    if mode_e:
        prog = build_loader_lines_b(vers[mode_ver], load_name="RTBOOT1M")
    elif mode_b:
        prog = build_loader_lines_b(vers[mode_ver])
    else:
        prog = build_loader_lines()
    core = bytearray(tb.sysvars()) + prog
    assert PROG_SZ_OK(len(core))
    img = tb.make_full(bytes(core))
    assert img[-1] == 0x80
    wt = img[29] | img[30] << 8
    assert wt == 0x7FFD, "RAMTOP sysvar moved: 0x%04x" % wt

    # the boot block for the mid-chain load
    boot_img = boot_chain_payload(boot)

    blocks = []
    blocks.append(("RTLOAD01", tb.zx_name_record("RTLOAD01") + img))
    if mode_b:
        # no RTBOOT1M block: the shell LOADs RTBASE16 directly
        pass
    else:
        blocks.append(("RTBOOT1M", tb.zx_name_record("RTBOOT1M") + boot_img))

    for i, (nm, model_file) in enumerate(tb.RT_TOPICS):
        model = open(os.path.join(models_dir(), model_file + ".bin"), "rb").read()
        assert len(model) == tb.MSIZE and model[:4] == b"RTLM"
        raw, M = tb.build_image(code, model, i, nm, nm, True)
        short = tb.short_image(raw)
        blocks.append((nm, tb.zx_name_record(nm) + short))
        print(f"{nm:10} {model_file:16} short={len(short)} B, model @0x{M:04X}")

    tape = b"EO81" + b"".join(tb.wrap_eo81(nm, d) for nm, d in blocks)
    out = os.path.join(out_dir, tape_name)
    open(out, "wb").write(tape)
    print(f"RTLOAD01 full={len(img)} B, RTBOOT1M={'NONE (B-mode)' if mode_b else len(boot_img)}")
    print(f"{out}: {len(tape)} B, {len(blocks)} blocks "
          f"({'bootless B-mode' if mode_b else ('PROVEN-BOOT + fixed engine (v066E)' if mode_e else 'REBUILT v0.6.6 engine')})")


def PROG_SZ_OK(n):
    return n <= tb.DFILE - tb.Z


def models_dir():
    here = os.path.abspath(os.path.join(TOOLS, ".."))
    cand = os.path.join(here, "models16_v05")
    if os.path.isdir(cand):
        return cand
    return os.path.join(here, "models16")


if __name__ == "__main__":
    main()
