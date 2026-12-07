#!/bin/sh
# ZX81 AI micro language modell - GLM: teljes, itt futtathato build + ellenorzes.
set -e
cd "$(dirname "$0")"

echo "== 1/6 Z80 asm-motor (PIOCO vonal) assemble =="
python3 eszkozok/epites.py

echo "== 2/6 Multiload sáv + adatblokkok (PIOCO vonal) =="
python3 eszkozok/csomaggen.py

echo "== 3/6 Rezidens .P (PIOCO vonal) =="
python3 eszkozok/pgen.py

echo "== 4/6 16K multiload .T81 szalag-ellenőrzés (GLM_v064) =="
python3 tools/t81verify.py zx81/16k/GLM_v064_RT16_TOPICS.t81

echo "== 5/7 RTLOAD01 shell betöltő + v065 kazetta (RAMTOP-előkészítés) =="
python3 tools/rtlbuild.py
python3 tools/t81verify.py zx81/16k/GLM_v065_RT16_TOPICS.t81

echo "== 6/9 v066 kazetta az újraépített motorral (z88dk rebuild, javított app16.c) =="
python3 tools/v066build.py build16/rtchat16_v066c.bin build16/boot16.bin zx81/16k
python3 tools/t81verify.py zx81/16k/GLM_v066_RT16_TOPICS.t81

echo "== 7/9 v066 izoláló kazetták (valódi-gepi fagy: RÉGI boot + UJ motor) =="
python3 tools/v066build.py build16/rtchat16_v066c.bin build16/boot16_v064.bin zx81/16k GLM_v066A_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066A_RT16_TOPICS.t81
python3 tools/v066build.py build16/rtchat16_v066c.bin build16/boot16_oldcrt0.bin zx81/16k GLM_v066o_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066o_RT16_TOPICS.t81

echo "== 8/9 v066B kazetta (boot NELKUL + PAUSE 0 - a fagy-nyomozas dontolepes) =="
python3 tools/v066build.py build16/rtchat16_v066c.bin build16/boot16_v064.bin zx81/16k GLM_v066B_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066B_RT16_TOPICS.t81

echo "== 9/9 v066C kazetta (javított PAUSE 0 + motor oldali NMI-blob install) =="
python3 tools/v066build.py build16/rtchat16_v066c.bin build16/boot16_v064.bin zx81/16k GLM_v066C_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066C_RT16_TOPICS.t81
python3 tools/harness_v066.py

echo "== 10/11 v066D kazetta (REGI crt0-s motor + NMI-blob install + javitott PAUSE 0) =="
python3 tools/v066build.py build16/rtchat16_v066d.bin build16/boot16_v064.bin zx81/16k GLM_v066D_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066D_RT16_TOPICS.t81

echo "== 11/12 v066E kazetta (a bevalt v065.4-es lanc + javitott motor; RTBOOT1M bajt-azonos) =="
python3 tools/v066build.py build16/rtchat16_v066d.bin build16/boot16_v064.bin zx81/16k GLM_v066E_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066E_RT16_TOPICS.t81

echo "== 12/12 v066F kazetta (crt0 AF'-javitas: a bevalt v0.6.4 forma pontos masa) =="
python3 tools/v066build.py build16/rtchat16_v066f.bin build16/boot16_v064.bin zx81/16k GLM_v066F_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066F_RT16_TOPICS.t81

echo "OK: minden lépés hibátlanul lefutott."

echo "== 10/10 v066G kazetta (charset-0x0D/0x0A fix + recall/state fix - a szim VALASZOL) =="
python3 tools/v066build.py build16/rtchat16_v066g.bin build16/boot16_v064.bin zx81/16k GLM_v066G_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066G_RT16_TOPICS.t81

echo "== 13/13 v066H kazetta (a D-FILE-tulcsordulas GYOKERE javitva: ROW_OFF tabla + asm kijelzo-or minden blokkhataron + CALL $7A40 boot) =="
python3 tools/v066build.py build16/rtchat16_v066h.bin build16/boot16_v066h.bin zx81/16k GLM_v066H_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066H_RT16_TOPICS.t81

echo "== 14/14 v066I kazetta (a feher-kepernyo + halott-N GYOKERE javitva: getk_raw a clib getk helyett - restore81 A'-pinning es ASCII dupla-mapping nelkul) =="
python3 tools/v066build.py build16/rtchat16_v066i.bin build16/boot16_v066i.bin zx81/16k GLM_v066I_RT16_TOPICS.t81
python3 tools/t81verify.py zx81/16k/GLM_v066I_RT16_TOPICS.t81

echo "OK: minden lépés hibátlanul lefutott."
