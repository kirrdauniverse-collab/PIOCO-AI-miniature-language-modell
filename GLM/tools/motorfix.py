#!/usr/bin/env python3
"""motorfix.py - v065.4: the missing chat.max_new fix, as a motor byte-patch.

THE BUG (found by binary analysis of the shipped v0.6.4 motor, rtchat16.bin
13542 B - byte-identical inside every RTBASE16 / topic block of the tape):

  * app16.c (the ZX81 port) NEVER calls rt_chat_init(). The chat struct
    is BSS, so it starts zeroed; state_apply() restores hist/hist_n/seed/
    temp_sh but not max_new.
  * rt_chat_gen() starts with  cap = c->max_new;  and its whole generation
    loop is  while (n < cap).  cap == 0  ->  the loop never runs ->
    rt_chat_gen returns 0 instantly, printing NOTHING, without crashing.
  * That is exactly the real-machine symptom on v064 AND v065.x:
    the prompt returns immediately and no answer ever appears.
  * The PC host app (engine/rt_app.c, load_model_blob) DOES call
    rt_chat_init(), which sets max_new = 72 - that is why the same model
    answers on the PC (proven: host/host_chat with the charset-adjusted
    base_g blob answers).

THE PATCH (inside the motor, at $6DF9, the max_new fetch in rt_chat_gen):

  original (10 B):  CD 5E 72  01 12 00 09  5E 23 56
                    CALL $725E (fetch chat ptr)     ; HL = SP+$14 -> chat
                    LD BC,$0012 / ADD HL,BC         ; HL = chat + 18
                    LD E,(HL) / INC HL / LD D,(HL)  ; DE = chat.max_new
  patched  (10 B):  11 48 00  00 00 00 00 00 00 00
                    LD DE,$0048 (72) + 7 x NOP      ; cap = 72, always

  $0048 = 72 = the exact cap rt_chat_init() sets on the PC side. The chat
  pointer arg is re-fetched from the stack everywhere else, and HL/DE are
  reloaded right after, so the patch is stack- and register-neutral.

A second one-byte patch marks the build: the banner string
"tinyllm v0.6.4" becomes "tinyllm v0.6.5" - the first visible line on the
machine proves which tape is loaded (the "nothing changed" lesson).

Every patch is signature-guarded: the tool asserts the original bytes are
present before touching anything, and reports how many blocks were fixed
(the motor rides in RTBASE16 + the 13 topic blocks = 14 images; the boot
blocks carry no motor and are left untouched).
"""
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

import t81build16 as tb

# motor base address inside the RAM image (the USR entry)
MOTOR_AT = 0x4082
MOTOR_LEN = 13542

# rt_chat_gen $6DF9: the max_new fetch, 10 bytes, in the shipped v0.6.4 motor
CAP_SIG_OFF = 0x6DF9 - MOTOR_AT          # 0x2D77
CAP_SIG = bytes.fromhex("CD5E72011200" "095E2356")
CAP_FIX = bytes.fromhex("114800" + "00" * 7)

BANNER_OLD = b"tinyllm v0.6.4"
BANNER_NEW = b"tinyllm v0.6.5"

EXPECTED_MOTOR_BLOCKS = 14   # RTBASE16 + 13 topics


def patch_motor_image(img):
    """Apply both patches to one RAM image; return (new_img, n_caps).
    Images that carry no motor (the shell / boot blocks) return unchanged."""
    out = bytearray(img)
    off = MOTOR_AT - tb.Z
    if len(out) < off + CAP_SIG_OFF + len(CAP_SIG):
        return bytes(out), 0        # too short to hold the motor: skip
    motor = bytes(out[off:off + MOTOR_LEN])
    n = 0
    # 1) the cap patch - signature-guarded
    sig_at = motor.find(CAP_SIG)
    if sig_at >= 0:
        assert sig_at == CAP_SIG_OFF, \
            f"cap-signature at motor+{sig_at:#x}, expected {CAP_SIG_OFF:#x}"
        out[off + sig_at:off + sig_at + len(CAP_SIG)] = CAP_FIX
        n += 1
    elif motor[CAP_SIG_OFF:CAP_SIG_OFF + len(CAP_FIX)] != CAP_FIX:
        return bytes(out), 0        # no motor (or an unknown build): skip
    # 2) the banner mark - only if still the old version
    b_at = out.find(BANNER_OLD)
    if b_at >= 0:
        out[b_at:b_at + len(BANNER_OLD)] = BANNER_NEW
    return bytes(out), n


def patch_tape(tape):
    """Patch every motor-carrying block of an EO81 tape. Returns new tape."""
    assert tape[:4] == b"EO81"
    out = bytearray(tape)
    i, fixed, caps = 4, 0, 0
    while i < len(tape):
        nm = tape[i:i + 32].split(b"\0")[0].decode()
        i += 32
        ln = int(tape[i:i + 16].split(b"\0")[0])
        i += 16
        blk = tape[i:i + ln]
        nrec = len(tb.zx_name_record(nm))
        img = blk[nrec:]
        new_img, n = patch_motor_image(bytes(img))
        if n:
            new_blk = blk[:nrec] + new_img
            out[i:i + ln] = new_blk
            fixed += 1
            caps += n
        i += ln
    return bytes(out), fixed, caps


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        TOOLS, "..", "zx81", "16k", "GLM_v065_RT16_TOPICS.t81")
    src = os.path.abspath(src)
    tape = open(src, "rb").read()
    new_tape, fixed, caps = patch_tape(tape)
    assert fixed == EXPECTED_MOTOR_BLOCKS, \
        f"{fixed} motor blocks patched, expected {EXPECTED_MOTOR_BLOCKS}"
    assert caps == EXPECTED_MOTOR_BLOCKS
    assert len(new_tape) == len(tape), "tape length changed?!"
    # the patched motor must now carry the new banner
    assert new_tape.count(BANNER_NEW) == EXPECTED_MOTOR_BLOCKS
    assert BANNER_OLD not in new_tape
    open(src, "wb").write(new_tape)
    print(f"motorfix: {fixed} blokk javitva (cap=72 + banner v0.6.5), "
          f"{len(new_tape)} B -> {os.path.basename(src)}")


if __name__ == "__main__":
    main()
