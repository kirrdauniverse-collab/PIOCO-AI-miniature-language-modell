# -*- coding: utf-8 -*-
"""rt_chat_gen Z80 harness az UJRAEPITETT (z88dk 2.5) motorhoz.
v066C: a motor most mar a main() elejen CALL $7A40 (ALTINT_ON, IX=$7AC9)
- a feher-kep javitas; a gen-ut szamara ignoralhato, a harness a gen-t
kozvetlenul hivja. v066D: a REGI (1.8-as, valos HW-n bevalt) crt0-val ujraepitett motor;
cimek a rtchat16_v066d.map-bol: model=$69DC, chat=$6A04, rt_chat_gen=$6314.
A kod 0x4082-tol toltodik (12648 B), a blob M = 0x4009+116+len(code)+83.
LEPSZ-PLAFON: a teljes 72-token valasz ~19.7 millio Z80 lepes a 32x32-es
szorzassal (l_small_mul) - az 5M-os plafon TUL ALACSONY volt (a regi
zold futas magasabb plafonnal futott); most 60M.
"""
import os, sys
_HERELF = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERELF)          # .../GLM
sys.path.insert(0, os.path.join(_ROOT, "eszkozok"))
from romsim import Z80

TAPE = os.path.join(_ROOT, "zx81", "16k", "GLM_v065_4_RT16_TOPICS.t81")
CODE = os.path.join(_ROOT, "build16", "rtchat16_v066d.bin")  # v066D motor, REGI crt0 (org 0x4082=16514)

MODEL, CHAT, GEN = 0x69DC, 0x6A04, 0x6314
VOCAB, CTX, EMB, H1, H2, TEMP_SH = 48, 8, 8, 4, 0, 2

def blob_from_tape():
    data = open(TAPE, "rb").read()
    assert data[:4] == b"EO81"
    pos = 4
    while pos < len(data):
        name = data[pos:pos+32].split(b"\0")[0].decode()
        ln = int(data[pos+32:pos+48].split(b"\0")[0])
        blob = data[pos+48:pos+48+ln]
        if name == "RTBASE16":
            img = blob[8:]              # RAM kep 0x4009-tol
            # a blob a programveget koveti: M = 0x4009+116+prog_len;
            # prog_len (v064 lanchoz tartozo usrlines) a regi kepbol:
            # regi BLOB abs 0x75B6, regi code 13542
            old_m = 0x75B6
            off = old_m - 0x4009        # 13741
            return img[off:off+1030]
        pos += 48 + ln
    raise SystemExit("nincs RTBASE16 blokk")

def main():
    code = open(CODE, "rb").read()
    blob = blob_from_tape()
    assert len(blob) == 1030, len(blob)
    c = Z80()
    c.mem[0x4082:0x4082+len(code)] = code
    M = 0x4009 + 116 + len(code) + 83
    c.mem[M:M+len(blob)] = blob

    def w16(a, v): c.mem[a] = v & 0xFF; c.mem[a+1] = (v >> 8) & 0xFF
    m = MODEL
    w16(m+0, 2); w16(m+2, 0)
    w16(m+4, VOCAB); w16(m+6, CTX); w16(m+8, EMB); w16(m+10, H1)
    w16(m+12, H2); w16(m+14, 7)
    w16(m+16, 0); w16(m+18, 0); w16(m+20, 0); w16(m+22, TEMP_SH)
    emb = M + 92; sh1 = emb + VOCAB*EMB; w1 = sh1 + H1
    sho = w1 + H1*(CTX*EMB+1); wo = sho + VOCAB
    w16(m+24, emb); w16(m+26, sh1); w16(m+28, w1)
    w16(m+30, 0); w16(m+32, 0)
    w16(m+34, sho); w16(m+36, wo); w16(m+38, M)
    size = (wo + VOCAB*(H1+1) + 2) - M
    assert size == 1030, size

    chat = CHAT
    hist = [0x26, 0x29, 0x2E, 0x2C, 1, 1, 1, 1]
    for i, v in enumerate(hist): c.mem[chat+i] = v
    w16(chat+8, len(hist))
    w16(chat+10, 0x1234); w16(chat+12, 0)
    w16(chat+14, 0); w16(chat+16, 1); w16(chat+18, 72)

    c.mem[0x5000] = 0xC9   # emit: RET
    harness = bytes([
        0x21, chat & 0xFF, chat >> 8, 0xE5,
        0x21, m & 0xFF, m >> 8, 0xE5,
        0x21, 0x00, 0x50, 0xE5,
        0x21, 0x00, 0x00, 0xE5,
        0xCD, GEN & 0xFF, GEN >> 8,
        0x76])
    c.mem[0x5200:0x5200+len(harness)] = harness
    c.PC = 0x5200; c.SP = 0x7E80
    steps = 0
    try:
        while not c.halted and steps < 60_000_000:
            c.step(); steps += 1
    except Exception as e:
        print(f"KIVETEL: {e} PC=0x{c.PC:04X} SP=0x{c.SP:04X} steps={steps}")
        sys.exit(2)
    if not c.halted:
        print(f"NEM ALLT MEG: PC=0x{c.PC:04X} SP=0x{c.SP:04X} steps={steps}")
        sys.exit(2)
    n = c.HL
    print(f"UJ BINARY: steps={steps} HL(n)={n} SP=0x{c.SP:04X} blob@0x{M:04X}")
    ok = 0 < n <= 72
    print("EREDMENY:", "OK - VALASZ KELETKEZETT" if ok else "HIBA")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
