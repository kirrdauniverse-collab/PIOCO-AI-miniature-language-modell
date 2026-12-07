# Fejlesztési napló — PIOCO AI

> Minden fázis lezárásakor frissül. A részletes anyagok a `docs/` mappában.

## 2026-11-21 · 1. fázis — Ötlet és koncepció ✅

- GitHub repo: `kirrdauniverse-collab/PIOCO-AI-miniature-language-modell` (nyilvános)
- Mesterprompt rögzítve: `MASTERPROMPT.md`
- `docs/fazis-1-koncepcio.md` elkészült, benne:
  - koncepció egy mondatban + realitásvizsgálat (mi fér be 16 KB-ba, mi nem),
  - a valódi generálás láncának terve (tokenizálás → reasoning → generálás → hőmérséklet → állapotfrissítés),
  - modultérkép és **memóriatérkép-javaslat** (0x4000–0x7FFF, folytonos, pontosan 16 384 bájt, 512 B tartalék — Python-számítással ellenőrizve),
  - a kért memória-arányok vs. a valóság: chat 2–3 → 1,5 KB, tudás 7–10 → 6 KB rezidens + multiload,
  - `.T81` sávstruktúra (S1 INDÍTÓ / S2 MOTOR+ALAPTUDÁS / S3..N TÉMACSOMAG / M EMLÉKEZET-MENTÉS) + a kazetta-felülírás korlátjának kezelése,
  - 0x76-/karakterbiztonsági és bitmező-szabályok (XOR-maszk, elavulás-kezelés),
  - vezérlők (SHIFT+1..4, SHIFT+9, SHIFT+5/6, SHIFT+S, SHIFT+SPACE), képernyővázlatok,
  - tréning-eszközterv (PC), fázisterv, kockázati lista.
- Döntések: hivatalos név **PIOCO AI**; turbo/fast tape a fejlesztés alatt **kikapcsolva**; emlékezet-mentés szalagvég-re hozzáfűzéssel, dátumbélyeggel.
- **Következő:** 2. fázis — tervezés és dizájn (végleges memóriatérkép, bitmezők, karaktertábla, sávformátum, képernyők, Agent-parancsok).

## 2026-11-21 · Mesterprompt-kiegészítés beépítve (1. fázis v1.1) ✅

- `MASTERPROMPT.md` új 5. fejezete rögzíti a projektgazda kiegészítését (fogalmak, tömörítés, D_FILE-buktatók, viselkedési példák) — hű, szöveghű változatban.
- `docs/fazis-1-koncepcio.md` frissült (v1.1):
  - új **2.1 Fogalomtár** (motor vs. tudástár; token; paraméter/súly; temperature; reasoning),
  - **4 bites kvantálás (`-8..+7`, bájtonként 2 súly)** beépül a generálásba és a PC-s tréning eszközbe,
  - temperature = Z80 **R regiszter + FRAMES (50 Hz)** entropiaforrás,
  - reasoning a **`[THINK_START]` / `[THINK_END]`** jelöléssel, hangulat-felismeréssel (ingerlés/humor/vita),
  - **PERSIST_BLOCK** (védett tartós blokk) és **BOOT** (indító sáv) elnevezés, overlay-k,
  - új **7. fejezet — viselkedési képességek**: humor/ingerlés/vitakövetés, **rajzolás 64×44-en hozzáadó módban** (352 B vászon a MUNKATERÜLET-ben), **BASIC-írás és utólagos módosítás**, **időzített emlékeztető** FRAMES-sel,
  - **pörgő karakterek** effekt biztonságos tartományra szűrve,
  - memóriatérkép-zónák leírása frissült (a bájtösszegek és a 16 384 B-es folytonos lefedés **változatlan**, újraszámolva),
  - fázisterv (2. fázis bővült: rajzvászon/BASIC-puffer/elhelyezés, emlékeztető-modul) és a kockázati lista **6. ponttal** bővült.

## 2026-11-21 · 2. fázis — Tervezés, működés és dizájn ✅

- `docs/fazis-2-terveles.md` elkészült (14 fejezet). **Megjegyzés:** a repóba közben feltöltött párhuzamos 2. fázis-váz (commit `947f060`) beolvadt — a legjobb elemek egyesítve, az ütköző számokat egyetlen, `scripts/pio_f2_calc.py`-val ellenőrzött elrendezés váltotta fel.
- Végleges döntések (részletesen a dokumentumban):
  - **MUNKATERÜLET (768 B):** rajzvászon 352 + token-puffer 128 + reasoning verem 32 + **BASIC-puffer 256** — a vászon és a BASIC-puffer egyszerre él (D-2.1); a bemenet külön bufferét elhagytuk (a ROM INPUT a képernyősorra olvas);
  - **SYSVARS-farok:** tervezett mezők (MODE, TEMP, REASON, CHAT_HEAD, CHAT_VIEW, TOK_IN/OUT, TICKS, CLOCK_H/M, FRAME_ANCHOR) — a pontos kezdőcím a 3. fázisban a ROM-listából;
  - **SZÓTÁR (2304 B):** 1144 B tokenrekord + 16 B betűtábla + 1000 B trigram súlytömb (250 rekord × 4 B) + 144 B tartalék;
  - **őszinte korrekció** (D-3.1): 1 bájtos token-ID → max 256 ID → a végleges szótár 224 tartalmi token (180 szó + 28 toldalék + 16 betű); a fázis-1-es „400–460 token" becslés javítva;
  - **PERSIST_BLOCK (256 B):** mágia „P","C", verzió, FLAGS (korosztály a születési évből), név (12), születés, munkamenet dátum+óra, **STATE[8] + STATE_DAY[8]** (64 darab 1 bites tény, napi elavulás 7 napos küszöbbel), **REMIND[4] × 6 B**, vitakövető (16 B), tartalék, **CRC-16** + **XOR 0xA5 maszk + „76-kerülő"**;
  - **ZX81 karaktertábla forrás-hitelesítve** (0x00–0x3F + 0x80–0xBF engedélyezett; 0x40–0x75 keyword-tokenek, 0x76 NEWLINE, 0x77+, 0xC0+ tiltott) + **D_FILE elrendezés: 24 × 33 = 792 B a 0x4200-on, 232 B 0x76-mentes scratch** + **print-tölcsér** (egyetlen kiírási kapu, tiltott bájt → szóköz) + boot scrub és SHIFT+K önteszt;
  - **.T81 blokkformátum:** elnevezett blokkok (`PIOCOBOOT`, `PIOCOMOT`, `PIOCOSZO`, `PIOCOALAP`, `PIOCOPACK`, `PACK####`, `SAVEnnnn`), 4 bájtos belső fejléc (típus/verzió/hossz) + **CRC-16 (0x1021/0xFFFF)** — mert a ROM LOAD checksumot nem ad; mentés mindig **szalagvég-re, `SAVEnnnn`**; impulzusszintű kódolás a 3. fázisra;
  - **6 képernyőterv sor-szintű vázlatokkal** (K1 splash – pörgő karakterekkel, K2 csevegő – inverz fejlécekkel + ROM INPUT/KSCAN fallback-döntés, K3 gondolkodási sáv, K4 rajz, K5 BASIC, K6 emlékeztető-riasztás); plot-terület 64×44 = felső 22 sor (forrás-hitelesítve);
  - **vezérlők véglegesítve:** a mesterprompt 5 kötelező + 5 új mód-billentyű (SHIFT+D/B/M/K/T), saját nyers billentyű-szkenneléssel;
  - **Agent-parancsnyelv: 14 parancs** (SAY, ASK, SETBIT, REMIND, DRAW, DRAWCLR, BASIC, BASICEDIT, MOOD, STANCE, LOADPACK, SAVE, WAKE, STOP) a **nem printelhető 0x10–0x1F token-tartományban** + példafolyamok;
  - **rajz alrendszer:** vászon-zónák (ég/táj/előtér) + fix alakzat-területek (ház x16–47/y16–40, ablak x22–30/y22–30, fa x50–60/y18–40), **csak-hozzáadó (OR) mód, törlés csak DRAWCLR**;
  - **BASIC alrendszer:** sorszám-csere/beszúrás/törlés, ~14–16 soros puffer; futtatás-átlépés nyitott a 3. fázisra;
  - **emlékeztető-modul:** FRAMES 50 Hz, 3 bájtos számláló (1 nap = 4 320 000 frame), **D-12.1: futás csak SLOW-ban** (FAST-ba esés → visszakapcsolás, perc-léptetés szünetel);
  - **generálási lánc futásidőben:** max 4 reasoning lépés, 1 Agent-parancs, hőmérséklet top-k leképezés (1→legnagyobb; 2→top2, R-bit; 3→top4; 4→top8, R+FRAMES), válasz max 4 sor + `TOVABB?`;
  - a 3. fázis „nem dönt újra" listája + **első öt futtatható szelet** (BOOT → üres csevegő → tokenizáló+SAY → SETBIT/REMIND/DRAW/BASIC → mentés/visszatöltés).
- Minden bontást `scripts/pio_f2_calc.py` ellenőrzött; a platformtények forrás-hitelesítve (Wikipedia ZX81 character set, Timex Sinclair Video Display System, ZX81 ROM listing, reids4fun PLOT-méret, andrivet memóriatérkép).
- **Következő:** 3. fázis — kódolás és csomagolás (Z80 motor, PC-s eszközök, első futó `.T81`, turbo OFF), a 14.4 szeletei szerint.

## 2026-11-21 · Nyelvi döntés (D-3.2) + 3. fázis elindítva — 1. szelet 🔵

- **Nyelvi döntés (a projektgazda kérésére, D-3.2):** a prototípus nyelve **angol** — a magyar nagy helyet foglal és bonyolult, az angol egyszerűbb morfológiával több szót enged el a 224 tartalmi tokenbe; a magyar a kiforrott modell utáni finomítási fázisban tér vissza (a 0x20–0x3B toldalék-sáv akkor vált magyar ragrendszerre). A ZX81 csak nagybetűt tartalmaz → minden szöveg nagybetűs ASCII, a motor ASCII→ZX81 táblája fordít printkor; a PERSIST mágia egyszerűsítve ASCII „P”, „C”. Rögzítve: `docs/fazis-2-terveles.md` új 3.4 fejezet.
- **3. fázis, 1. szelet elkészült** (`eszkozok/`, `motor/`, `tudas/`, `kazetta/`):
  - `eszkozok/crc16.py` — CRC-16/CCITT-FALSE, önteszt a szabványos 0x29B1 vektorral;
  - `tudas/alap_korpusz_en.txt` — angol prototípus-korpusz (59 sor: üdvözlet, állapot, rajz, BASIC, emlékeztető, hangulat, vita);
  - `eszkozok/tokengen.py` → `kazetta/adat/szotar.bin` (pontosan 2304 B): 19 funkciószó (0x20+) + 126 tartalmi szó (0x3C+) + 16 betű (0xF0+), rekordterület 723/1144 B, **250/250 trigram**, korpusz-lefedettség 100% (betűesés a maradékra); ember-olvasható lista: `tudas/szotar_en_lista.txt`;
  - `eszkozok/alapmag_gen.py` → `alapmag.bin` (2048 B, 32 slot × 64 B, 32 angol vázsablon hangulat-bitekkel);
  - `eszkozok/z80asm.py` — mini Z80 assembler, **57 kézzel ellenőrzött kódolás + DB/DW/címke önteszt**; két átmenet, méret-mód előre-hivatkozásokhoz, unáris mínusz;
  - `motor/boot.asm` — **1. szakasz** (képernyő-nullázás 792 B, PERSIST init mágia+verzió+nullázás+CRC, blokk-betöltő a ROM **IN-BYTE 0x034C** hívásával, típus→célcím táblával) → `boot.bin` **262 B** a 382-es korlát alatt (120 B ráhagyás);
  - `motor/motor0.asm` — **2. szakasz** (hátralévő blokkok betöltése, splash, főciklus-váz, print-tölcsér + ASCTBL) → `motor0.bin` 155 B (0x4600);
  - `eszkozok/epites.py` — assemble + korlát-ellenőrzés (stage-1 < 0x4200!);
  - `eszkozok/csomaggen.py` → `kazetta/pioco-0.1.tape` (**5 blokk, 4863 B**: PIOCOBOOT 262 → PIOCOMOT 155 → PIOCOSZO 2304 → PIOCOALAP 2048 → PIOCOPACK 64; minden blokk: 4 B fejléc + CRC-16; **visszatöltés-teszt: minden CRC OK**).
- **Hitelesített ROM-anchorgok** (forrás: ZX81 ROM listing / Timex Sinclair / andrivet): IN-BYTE = 0x034C (bájt a C-ben), LOAD = 0x0340, gépi kód belépés = 16514 (0x4082, REM sor), billentyűzet: `IN r,(C)` a B-felső címvonalakkal (A8–A15 sorkiválasztás, port 0xFE).
- **Architektúra-javítás a méretmérésből:** az eredeti egyfokozatú BOOT-kód (520 B) átnőtt volna a 0x4200-as D_FILE-zónába → **két szakaszos indítás** (karcsú betöltő ≤ 382 B + stage-2 a 0x4600-ra töltve), ami egyébként is a fázis-2 blokktervének felel meg (PIOCOBOOT → PIOCOMOT).
- **Nyílt tételek a következő körre** (emulátor-ellenőrzéssel): a szalag **pulse-rétege** (a `.tape` most a saját 6.2 blokkformátum nyers bájtja — a `.p`/`.T81` burkolás és a pilot/sync csak emulátor-igazolással készül el, nem találgatással); ASCTBL tartalma (ROM-karaktertábla); IN-BYTE regiszter-megőrzése; INPUT-döntés (ROM INPUT vs KSCAN).
- **Következő:** 2. szelet — emulátoros futás (EightyOne/z81), INPUT + Agent-kör váza, majd a 14.4 lista szerint tovább.

## 2026-11-21 · 3. fázis, 2. szelet — Z80-szimulációs végpont-teszt: MINDEN ZÖLD ✅ (+ D-3.3)

- **Környezet-megjegyzés:** a fejlesztői sandbox újraindult, a helyi munkakönyvtár elveszett — minden visszatöltve a GitHub-repóból (1fc76b4), a binárisok determinisztikusan regenerálva (CRC-azonosság), a letöltési mappába a fázis-dokumentumok pandoc-visszaállított példányai és a képernyőkép kerültek.
- **ASCTBL nyílt tétel LEZÁRVA** (forrás: Wikipedia „ZX81 character set”): szóköz = 0x00, számjegyek 0x1C–0x25, A–Z = 0x26–0x3F, írásjelek a fentiek szerint; **aposztróf és felkiáltójel nincs a ZX81-készletben** (szóközre képeznek). A `motor0.asm` 59 bejegyzéses táblája forráshű.
- **Új eszközök:** `eszkozok/z80sim.py` — Z80-szimulátor (a z80asm utasításkészlete, CALL-hookok, íráskövetés, önugrás-detektálás; 6 mintaprogramos önteszt); `eszkozok/szimfuttatas.py` — **végpont-teszt**: a valódi `boot.bin` fut 0x4082-től, a `.tape` hátralévő 4 blokkja a ROM IN-BYTE (0x034C) szerepét játszó hookon át érkezik; hat ellenőrzés (leállás-mód, szalag-felhasználás, zóna-hűség, PERSIST+CRC, D_FILE-szerkezet+splash, írás-zónák).
- **Eredmény — minden ellenőrzés zöld:** 507 522 lépés a MWAIT-ig; a szalag pontosan elfogy (4594/4594 B); MOTOR/SZÓTÁR/ALAPMAG/PACK bájt-hűen a helyén; PERSIST-mágia „P”„C” + verzió + nullák + **CRC-16 kereszteszt Z80↔Python OK (0xEC23)** — a motor saját CRC-rutinja hitelesítve; D_FILE 24×(32+0x76) szerkezettel és a splash-szövegekkel a helyükön; 44 704 írás, mind az engedélyezett zónákban. A D_FILE dekódolt képe: `kazetta/kepernyokep_szimulacio.txt`.
- **A végpont-teszt három VALÓDI hibát fogott** (ez volt a célja):
  1. `z80asm.py` feltétel-tábla: az NC/C indexek hibásak voltak → a `JR NC` `LD B,B`-vé kódolta magát (az önteszt csak NZ/Z-t fedte le) — javítva, 9 új önteszt-esettel lezárva (66 kódolás);
  2. **D-3.3 korrekció:** a REM-sori boot-kód (0x4082-től nő) átfedte a PERSIST-zónát (0x4100–0x41FF) — a nullázó ciklus saját magát törölte volna ki. **PERSIST → 0x7F00–0x7FFF**, TARTALÉK 256 B-ra zsugorodott, **0x4082–0x41FF a BOOT-betöltő saját sávja** (464 B); a memóriatérkép a fázis-2 dokumentumban korrigálva;
  3. `boot.asm` PZL nullázó ciklus: a számláló-teszt (`LD A,B / OR C`) felülírta az írandó nullát → csökkenő számlálóértékek íródtak a zónába; javítva azonnali operandumú `LD (HL),0`-val.
- **Továbbra is nyitott** (a 3. szelethez): billentyűmátrix (a D0–D4↔gomb táblázat forrása elérhetetlen volt — robotvédelem; ROM-listás KSCAN-ellenőrzéssel zárjuk), a szalag pulse-rétege/.p-burkolás (valódi emulátorban), IN-BYTE regiszter-megőrzés.
- **Következő:** 3. szelet — GETKEY (billentyűzet) + INPUT + Agent-kör váza, szimulátoros billentyű-szkript-teszttel.

## 2026-11-21 · 3. fázis, 3. szelet — KIPRÓBÁLHATÓ .P: rezidens terjesztés (pioco-0.1.p) ✅

- **Cél (felhasználói kérés):** az első kipróbálható változat átadása a chatben.
- **.P formátum forrás-hitelesítve** (zx81-utils `p2txt`/`rem2bin` + a zmakebas ZX81 mód forrásakódjából): a fájl `[116 B (0x74) sysvars a 0x4009-től][program][25×0x76 összezsugorított képernyő][0x80 VARS-záró]`; sor: `[sorszám BE:2][hossz LE:2][törzs…0x76]` (a hosszvezérelt feldolgozás miatt a REM-testben bármilyen bájt megengedett); szám a sorban: `0x7E` + 5 B lebegőpontos (dbl2spec-algoritmus); tokok: REM=0xEA, RAND=0xF9, USR=0xD4; sysvar-címek: D_FILE @0x400C, DF_CC @0x400E; CDFLAG=0x40 = SLOW mód.
- **Új: rezidens terjesztés** (a klasszikus ZX81 REM-terjesztés): a motor (160 B), szótár (2304 B), alapmag (2048 B) és pack (64 B) REM-sorokként (2–5. sor) utazik a programban; a 6. sor `RAND USR 16514`. A boot `BOOTMODE=1` mellett a **RESCOPY** rutinja másolja fel a REM-testeket a végleges címekre — egyetlen .P fájl szalaglánc nélkül, minden emulátorban futtatható. A másolási sorrend **mért kényszer**: ALAPMAG → PACK → SZÓTÁR → MOTOR (a SZÓTÁR célzónája, 0x5400+, átfedi az ALAPMAG/PACK forrásait; a MOTOR célja a SZÓTÁRét) — a pfuttatas ezt először elrontva találta meg, javítva; a pgen most statikusan is ellenőrzi.
- **Motor-bővítések:** BOOTMODE váltóbájt (0 = szalag mód, 1 = rezidens); SCRFILL immár **ROM-standard 25 sor × (32+0x76) + záró 0x76 = 826 B** (stop-bájt @0x4539 — nélküle a NMI átfutna a 0x76-mentes scratch-en; D-3.4 pontosítás a fázis-2 doc 5.2-ben); a boot a **D_FILE/DF_CC sysvar-mutatókat** a saját képernyőre állítja (0x4200/0x4201) — a korábbi „nem írjuk" nyitott tétel lezárva.
- **Új eszközök:** `pgen.py` (a .P generátora: zmakebas-recept fejléc + dbl2spec + @PG*@ immediate-patchek + sorrend-ellenőrzés + szerkezeti önteszt), `pfuttatas.py` (virtuális emulátor: .P → ROM LOAD-szimuláció → CLS-utánzat → `RAND USR 16514` → teljes futás; rezidens módban az IN-BYTE hívás tiltott).
- **Eredmények:** `pioco-0.1.p` **5273 B** (program 5131 B @0x407D, D_FILE=0x5488, REM-testek: motor@0x4288, szótár@0x432E, alapmag@0x4C34, pack@0x543A); a virtuális futás **66 694 lépés** a MWAIT-ig, minden zóna bájt-hű, CRC-kereszteszt OK (0xEC23), 7998 írás mind engedélyezett zónában, szalagolvasás nem történt. A szalag-mód teszt ismét zöld (508 222 lépés). Képernyőkép: `kazetta/kepernyokep_p.txt`.
- **Külső (harmadik feles) validáció:** az önállóan lefordított `p2txt` hibátlanul végigjárja a fájlt (1–5 REM + „RAND USR", a 2. sorban felismerhető a karaktertáblánk), a `rem2bin` az 1. sor REM-testét **bájt-hűen** (512/512 B) hozza ki. Ez a formátumhelyesség független bizonyítéka; valódi emulátortesthez (EightyOne/SZ81/z81) a használati útmutató a letöltésben.
- **Nyitva:** a .T81 multiload-burkolat (EightyOne formátum — a forráskód elérése függőben), az alsó sorok (DF_SZ/E_LINE) megjelenítése valódi gépen, INPUT/billentyűmátrix (ROM-listás KSCAN), pulse-réteg.
- **Következő:** 4. szelet — GETKEY + INPUT + Agent-kör váza; .T81-burkolat forrás-ellenőrzése.

## 2026-11-21 · 3. fázis, 4. szelet — C/6-javítás, v2 kézbesítés (pioco-by-GLM-0.1.p) ✅

- **Felhasználói visszajelzés:** a v1 .P a valódi emulátorban **C/6** hibajelentéssel leállt (a 6. sor = a `RAND USR 16514` belépő sor). Új névkonvenció: minden átadott fájl innentől `pioco-by-GLM-<verzió>…`.
- **Három valódi hiba — mind a PC-s szimulátor és a valódi ROM nem modellezett különbsége:**
  1. **D-3.7 — beágyazott számformátum (a C/6 közvetlen oka):** a zmakebas forrása szerint a sorba írt szám a JEGYEIT (ZX81 kódkarakterként) ÉS a `0x7E`+5 B FP kódolást is tartalmazza, a mantissza felső bitje (jelbit) pedig nulla marad. A v1 kódolásunk (`7E 8F 81 04 00 00`) jelbitje 1 volt → a ROM szemében **−16514**, az USR egész operandusa tartományon kívüli → hibajelentés a belépő sornál. A javított sorkar: `F9 D4 1D 22 21 1D 20 7E 8F 01 04 00 00` — **bájtonként azonos** a lefordított zmakebas `-p` referenciakimenetével (a dbl2spec-átirat a kerekítést és a jelbit-törlést is hűen követi).
  2. **D-3.6 — REM-hordozás 0x76-korlátja:** a régi ROM-ban dokumentált, hogy a 0x76 bájt a sorban sornak számít — a 3. szelet „a REM-testben bármilyen bájt megengedett" megállapítása a valóságon megbukott. A v1 bootjában 2 db `LD (HL),0x76` immediate volt; a boot most **0x76-mentes** (a képernyő 0x76-jait aritmetikailag állítja elő: `LD A,0x3B` + `RLCA`), az adatok (motor, szótár, alapmag, pack) pedig a REM-sorokból a **program utáni adatterületre** költöztek (a .P-ben az összezsugorított képernyő előtt) — ott valóban bármilyen bájt megengedett. Az epites.py véglegesen őrzi a boot 0x76-mentességét; a pgen pad-ciklusa a RESCOPY immediate-ekre is kiterjeszti.
  3. **D-3.5 — veremütközés:** a valódi ZX81 ROM a vermet a RAM tetejére állítja (SP≈RAMTOP) — a PERSIST-init nullázása (0x7F04–0x7FFD) felülírta volna a ROM USR-visszcímét és a saját CALL-kereteket. A boot első utasítása mostantól `LD SP,0x5400`: a saját verem a MOTOR zóna tetején fut (a v1 szimulátor-feltételezés SP=0xFFFE valós gépen nem áll).
- **Egyéb:** a D_FILE/DF_CC mutatóírás szakadás-mentes sorrendje (felső bájt először, hogy a NMI ne lásson felfeslett mutatót); NXTLIN a program végére mutat.
- **Eredmények:** `pioco-0.1.p` **5101 B** = 383 B program (1 REM 359 B + 2 RAND USR 16514) + 4576 B adat @0x41FC + D_FILE=0x53DC. Virtuális emulátor-teszt zöld (66 698 lépés; RESCOPY bájt-hű; CRC-kereszteszt 0xEC23; írás-zónák rendben; IN-BYTE nem hívódott), szalag-mód teszt zöld (508 226 lépés, SP=0x5400-zal). **Külső validáció:** a belépő sor bájtonként a zmakebas referenciával azonos; a rem2bin a REM-testet bájt-hűen (359/359 B) hozza ki. (Megjegyzés: a p2txt listázó a klasszikus „D_FILE a program után" elrendezést feltételezi, a mi adatterület-hordozónkat nem tudja listázni — eszközkorlát, nem fájlhiba.)
- **Kézbesítés (új névkonvenció):** `download/pioco-by-GLM-0.1.p` + `pioco-by-GLM-0.1-hasznalat.txt` + `pioco-by-GLM-0.1-kepernyokep(.txt|-szalag.txt)`.
- **Következő:** valódi emulátoros visszajelzés alapján korrekció; INPUT + Agent-kör váza; .T81 multiload-burkolat.

## 2026-11-21 · 3. fázis, 5. szelet — C/F080 + száguldozó pixelek: ROM-listás diagnózis, v0.2 (pioco-by-GLM-0.2.p) ✅

- **Felhasználói visszajelzés:** a v2 .P betöltés után C/F080-jellegű (hexa-szemétes) hibajelentést mutatott, RUN után pedig „apró pixelek száguldoztak" a képernyőn. (HI-RES nincs és nem is cél — a tünetek a ROM képernyő-generátorával való ütközésre mutattak.)
- **Eszközbeszerzés:** a valódi 8 KB-os ZX81 ROM (`kutatas/zx81.rom`) + a teljes Logan–O'Hara disassembly szövegesen (`kutatas/romlist.txt`) — innentől a ROM viselkedése forráshiteles tény, nem találgatás.
- **ROM-tények, amik mindent megváltoztattak:**
  1. **REPORT-C = „no numeric value"** — a v1-es C/6 végleg magyarázva: a ROM az USR operandusán nem talált (elfogadható) számot.
  2. **A gép vereme a RAM legtetején él:** az INIT `SP = RAMTOP−2 = 0x7FFE`, `ERR_SP = 0x7FFC`; az NMI képernyő-generáláskor `LD SP,(ERR_SP)`-et tesz, mentései (0x7FF4–0x7FFB) minden képkockán ott íródnak. **A D-3.3/D-3.5-ös PERSIST @0x7F00 tehát a ROM élő veremterületén ült**: a PERSIST-init nullázása (0x7F04–0x7FFD) a RAND-USR kiértékelő kereteit és az ERR_SP-alapú vermet semmisítette meg, a ROM pedig képkockánként visszairta a PERSIST-et.
  3. **A képernyő-generálás a megjelenítőfájlt kódként végrehajtva működik** (`LD HL,(D_FILE); SET 7,H; … JP (HL)` — a 0x8000-es A14-tükörben; az üres sorok NOP-ok, a 0x76 = HALT). Ha a D_FILE szemétre mutat, a Z80 képkockánként más vándorpályán fut — **pontosan a „száguldozó apró pixelek" mechanizmusa**; a C/F080-jellegű jelentéssor ugyanebből a káoszból renderelt szemét.
  4. A CLS (0x0A2A) a PRINT-gépezaton át terjeszti ki a képernyőt (MAKE-ROOM @0x099E; a POINTERS @0x09AD a D_FILE-tól 9 szomszédos pointer-szót korrigál egy lépésben) — a mi „adat a program után, képernyő előtt" hordozónk kompatibilis: csak a pointer-láncot használja, semmi nem feltételez közvetlen illeszkedést.
- **D-3.8 — PERSIST 0x7F00 → 0x7E00** (csere a TARTALÉK-kal): a 0x7F00+ zóna ezennel a ROM-é (verem + ERR_SP + NMI-mentések); a PERSIST-init többé nem ír oda. Minden teszt zöld maradt (CRC változatlan: 0xEC23).
- **Új eszköz: `eszkozok/romsim.py` + `romprobe.py`** — teljes Z80 mag + ZX81 gépréteg (NMI/INT-kadencia az FD-port 7es bitje szerint; A14-es memóriatükör: 0xC000+ a RAM tükörképe, 0x8000–0xBFFF nem leképezett — így a RAM-CHECK 0x8000-nél megáll, RAMTOP=0x8000). **Állapot:** a ROM initje hibátlanul lefut (RAM-CHECK, INIT, CLS/LOC-ADDR/MAKE-ROOM protokoll lépésenként igazolva); a SLOW-képernyő megszakítás-koreográfiájának (HALT-szinkron + soralapú INT) finomhangolása következik — a teljes ROM-szintű zöld futás a 6. szelet tétele.
- **Kézbesítés:** `download/pioco-by-GLM-0.2.p` + használat + képernyőképek (névkonvenció szerint).
- **Következő:** ROM-szintű vég-ellenőrzés; INPUT + Agent-kör; .T81 multiload.

## 2026-11-21 · 3. fázis, 6. szelet — a C/F080 VALÓDI oka: .P-formátumú 0x80-terminátor a hordozóban, v0.3 (pioco-by-GLM-0.3.p) ✅

- **Felhasználói visszajelzés:** v0.2-re ugyanaz a C/F080 — a PERSIST-javítás (D-3.8) jogos volt, de nem EZT a hibát javította (a hiba nem a futó kódban, hanem a FÁJLBAN ül, mindkét verzióban azonosan).
- **A valódi ok (kétszeresen hitelesítve):** a ROM-lista szerint a ROM saját LOAD-rutinja E_LINE-alapú (a fejléc E_LINE-ja a fájl végéig olvas) — DE a .P közösségi formátumspecifikációja szerint **a fájl az első 0x80 bájtnál ér véget**, és a legtöbb emulátor .P-betöltője ezt a specet követi. A mi 4576 B-os bináris hordozónkban pedig ott ült EGY 0x80: a szótár trigram-táblájának egyik kulcsa (0x80 = teljesen legitim tokinkód a 0x3C–0xEF tartományból — forrásszinten nem kerülhető el). **A spec-hű betöltők ezért a fájl 56%-ánál (a motor után, a szótár közepén) levágták a betöltést** → a sysvarok a betöltetlen szemétre mutattak (a „C/F080"-as szemét-jelentéssor), RUN-nál pedig a félig betöltött szótárral/alapmaggal dolgozó motor write-elt szét mindent (a „száguldozó apró pixelek"). A felhasználó fájl méretére vonatkozó megérzése („az tuti nem működhet") bevált.
- **D-3.9 — a hordozó XOR 0x40-kódolása:** a pgen a teljes hordozót XOR-olja a 0x40 kulccsal (a kulcs előképe, a 0xC0 bájt nem fordul elő a nyers hordozóban — a pgen kapuval érvényesíti), a boot BLKCPY-ja másolás közben dekódol (+2 B; a boot immár 361/383 B). A szalag-mód blokkjai érintetlenek (a ROM IN-BYTE útján nincs 0x80-korlát).
- **Kapuk és tesztek:** a pgen gyártás után elutasítja a fájlt, ha a testben bármely 0x80 ül (elvárt: pontosan egy, a legvégén, a VARS-záró); a pfuttatas a hordozó-pozíción a KÓDOLT, a végleges címeken a NYERS bájtokat ellenőrzi (a RESCOPY dekódolás bájthű); a spec-töltő szimuláció szerint az első 0x80-ra csonkolt fájl ≡ az egész fájl. Minden korábbi teszt zöld maradt (CRC 0xEC23).
- **Kézbesítés:** `download/pioco-by-GLM-0.3.p` + használat + képernyőképek.
- **Következő:** ROM-szintű zöld futás (romsim), INPUT + Agent-kör, .T81 multiload.

## 2026-11-22 · 3. fázis, 7. szelet — a beszélgetés ADAT-rétege: nyelvtan, hangulat, szándék-válaszok (D-3.10) ✅

A felhasználó hét kérdésére épülő kör (mind válasz MOST került az adatokba és a szabályokba, nem csak a tervbe):

- **Q1 múlt idők/többes:** a -S/-ED/-ING/-LY utótag-tokenek mostantól RÖGZÍTETT ID-n élnek (FUNC-sáv 0x20–0x3C, 29 szó — a korábbi korpuszfüggő szűrés ID-eltolódást okozhatott volna). Bemeneti szabály: egész szó → szár+utótag (DREAMED → DREAM + -ED) → betűesés; a tő 4 ragozott alakot „ingyen" ér. Kimondott gyakori alakok egész szóként maradtak a korpuszban (STARS, ACHED).
- **Q2 számok:** SZÖVEG-tokenként (a korpusz stílusa: „THE TIME NOW IS 8 00 ."); a 0–9 számjegyek kényszerrel a szókincsbe kerültek, hogy bemenetként ne vesszenek el; numerikus kiértékelés NINCS (a ROM FP-hívásai drágák lennének, a csevegéshez nem kellenek — későbbi opció).
- **Q3 hangulat:** HAHA/WOW/NOOO és a :) :( :O smiley-ok szótár-tokenek + korpuszmondatok; 3 hangulat-válasz-slot (humor/humor/sajnálkozó) a meglévő hangulat-bit-rendszerre épülve.
- **Q4 más nyelv:** SPEAK+GERMAN/FRENCH/HUNGARIAN/SPANISH/ITALIAN/LANGUAGE szándékok → „I SPEAK ONLY ENGLISH . SORRY ."
- **Q5 konzerv válaszok (a felhasználó jó meglátása: spórol memóriát és tokent):** SZÁNDÉKTÁBLA a szótár tartalék-területén (18 bejegyzés × 6 B: minden kulcsszó jelen → nyer, a generálás ELŐTT fut). Válaszok az alapmag 7 új slotján: WHO MADE YOU → „I WAS MADE BY SAFAR SANDOR , WITH HELP FROM QWEN ." / WHO IS SAFAR SANDOR → „HE IS A HUNGARIAN BUS DRIVER , AMATEUR WRITER AND ASTRONOMER ." / közmondás: „ONE SWALLOW DOES NOT MAKE A SUMMER ." — a válaszok ANGOLUL (az angol üzem + a ZX81 karakterkészlet dönt; a magyar szöveg egy soron átírható az alapmag_gen.py-ban).
- **Q6 DO/DOES/DO NOT/DOES NOT:** DOES felkerült a FUNC-sávba; DO NOT / DOES NOT korpuszban; a bemenet-normalizáló DON'T→DO NOT, DOESN'T→DOES NOT bontással dolgozik (l. token_demo).
- **Q7 angol nyelv:** megerősítve — korpusz, szótár, alapmag mind angol (rövidebb szavak, kevesebb token, a ZX81 csak nagybetűs).

**Eszközök/hardon:** `eszkozok/token_demo.py` — a chat-kör bemeneti tokenizálásának PC-side REFERENCIA-implementációja (= a Z80 pontos specifikuma, bemutató kimenettel); `tudas/alapmag_slotok.txt` slot-manifeszt (a tokengen név szerint hivatkozik a slotokra — nincs kézzel tartott sorszám); az alapmag 32/32 slot (5 összevonás + 2 elhagyás szabadította fel a helyet az 7 új válasznak).

**Megtalált és javított valós hiba:** az „A"/„I" kettősség (funkciószó ÉS betű) a betűkiosztásnál felülírta a FUNC-ID-jüket, és a rekordterület folytonosságát is megbontotta (222 rekord a várt 208/224 helyett) — most a betűk NEM kapnak rekordot (a keresés a betűesésre fut rájuk), a rekord-ID-k 0x20–0xEF közt zártan folytonosak (assert).

**D-3.9 folytatás:** az új adatban 0xC0 bájt jelent meg, a pgen-kapua lecsapott (pontosan, ahogy terveztük); a XOR-kulcs egyetlen forrása most a motor/boot.asm (XORKEY EQU 0x3E), a pgen és a pfuttatas onnan olvassa — többé nem csúszhat szét három kézzel tartott érték.

**Minden teszt zöld** (epites, csomaggen, szimfuttatas, pgen + 0x80-kapu, pfuttatas; CRC-k frissültek). A .P felépítése változatlan (5103 B, 1 db 0x80 a záróban) — a viselkedés splash-demo marad; az új adatréteget a következő szelet, a Z80 CHAT-KÖR fogyasztja (v0.4 = az első valóban beszélgető, kipróbálható változat).

## 2026-11-22 · 3. fázis, 8. szelet — AZ AZONNALI RESTART GYÖKERE (D-4.0) + a gazda új kérései ✅

**A hiba (végleges diagnózis):** a .P fejlécében a NXTLIN rendszerváltozó (0x4029, "a következő
végrehajtandó BASIC-sor címe") a hordozó-adat címét kapta (0x41FE) — a pgen "a program utáni
első bájt" feltételezéssel írta. A ROM a LOAD utáni futtatásnál innen olvas "sort": a
XOR-kódolt hordozót BASIC-sorként értelmezve parser-chaos → RST 0 = azonnali restart. A korábbi
verzióknál a C/F080-csonkolás elfedte ezt (sosem jutottak el idáig); a v0.3 volt az első, ami
egészben betöltött — ezért jelentkezett most. A javítás: NXTLIN = a display-file címe (a
hiteles zmakebas no-autostart recept), és a pfuttatas VÉGLEGES KAPUVAL őrzi a teljes 0x74 B-s
fejlécet (D_FILE/DF_CC/VARS/E_LINE/CH_ADD/STKBOT/STKEND/DF_SZ/S_TOP/LAST_K/FRAMES/MARGIN/
NXTLIN/S_POSN — a hiteles receptet a timex-sinclair zmakebas-port createHeader() adja).
**Renderváltozó-térkép hitelesítve** a valódi ROM listájából: RAMTOP=0x4004 (nem 0x4008!),
VARS=0x4010 (nem 0x4009!), CH_ADD=0x4016, STKBOT=0x401A, DF_SZ=0x4022, S_TOP=0x4023,
NXTLIN=0x4029, MARGIN=0x4028 — a korábbi pfuttatas "VARS=0x4009"-olvasása hibás címezés volt.

**Emulátor-hitelesség (romsim, D-4.0):** három valódi eltérés javítva a saját ROM-szimulátorban:
(1) reset után az NMI-kapu ZÁRVA (a valódi ULA: OUT(FD) bit7; a resetkor mindig-BE állás a
RAM-CHECK-et döntötte szét); (2) kapuzárt állapotban a "soralapú INT-csalás" ELTÁVOLÍTVA (a valódi
ZX81 ULA kapuzárva-nállásban SEMMILYEN megszakítást nem ad — a korábbi 0x0038-vihar az init
IM1-utáni részét rombolta); (3) a 0x0044-es videó-trükk (LD R,A / EI / JP (HL)) hookolva: a
JP-t nem hajtjuk végre, helyette soridő + sor-NMI (a valódi gépen az ULA ciklus-csenése miatt a
kijelző-bájtok végrehajtása láthatatlan — CPU-szinten nélküle wild PC → RST 38). Ismert nyitott
tételek: a sim teljes szerkesztői útja (CLS LDIR/RET lánc) még kisodródik — saját sim-hiba,
nem blokkolja a .P validációt (a pfuttatas USR-útja + a fejléc-kapu a mérvadó).

**A gazda új kérései (mind megvalósítva):** magyar identitás-válaszok (GLM SEGITSEGGEL KESZITETT
SAFAR SANDOR / MAGYARORSZAGON ELO AUTOBUSZVEZETO, AMATOR IRO ES CSILLAGASZ / CSAK ANGOLUL
BESZELEK SAJNALOM / EGY FECSKE NEM CSINAL NYARAT) + EMAIL-slot (SAFIZX810GMAIL.COM — a 0 az @,
a ZX81 nem tud kukacot) + HU trigger-tokenek (KI/KESZITETT/CSINALTA/EMAIL/MAGYARUL/BESZEL, a
szándéktábla 23 bejegyzésre bővült, 139/144 B); obszcén-mód (durva → azonnal sérteget-vissza,
enyhe → kocsma-regiszter; a detektor-szólista SZÁNDÉKOSAN kimarad a szótárból, hogy normál
beszédben sosem generálja); elgépelés-tűrés (Levenshtein-1, SANDEOR→SANDOR); ismeretlen szó
visszatanulása (echo-puffer spec, 8×16 B szabad RAM-ban); sortörés (egész szavak, minden szótári
szó ≤ 18 B ≤ 32 kar). Az alapmag slot-összevonásokkal (howareyou+askname, drawhouse+window,
tree+erase, daygreet+bye) helyet kapott a 4 új válasz. Rekordlimit 15→18 B (SAFIZX810GMAIL.COM).
v0.4 = pioco-0.4.p (5103 B), minden teszt zöld (epites/csomaggen/szimfuttatas/pgen+kapuk/pfuttatas).

## 2026-11-22 · 3. fázis, 9. szelet — A RESTART MÁSODIK GYÖKERE: SP-VÁLTÁS (D-4.1) ✅

**A gazda jelzése:** a 0.4 is azonnal restartol. A fejléc (D-4.0) helyes — a
zmakebas-plus port createHeader() forrásával bájtonként ellenőrizve (NXTLIN
no-autostart = D_FILE cím; minden más mező egyezik). A maradék hiba a BOOT-ban
volt: **LD SP,0x5400**. A ZX81 SLOW-kijelzője veremre szőtt koreográfia
(binárisból dekódolva, nem az OCR-listából): az NMI-kezelő (0x0066:
EX AF,AF' / INC A' / PUSH AF,BC,DE,HL a futó program veremére / LD HL,(D_FILE) /
SET 7,H / HALT / OUT(FD),A / JP (IX)) és a display-hurok (0x0038: DEC C / POP HL /
DEC B / RET Z / SET 3,C / LD R,A / EI / JP (HL) — a kijelző-bájtok a
ciklus-csenés miatt valóságon láthatatlanul "futnak le") a SP-re épül.
SP-csere esetén a következő NMI a mi adatainkra POP-ol → JP (HL) wild → restart.
A D-3.5-ös SP-váltás oka (PERSIST a 0x7F00-on) a D-3.8-cal megszűnt — a
váltás feleslegesen maradt bent. **Javítás: a boot a ROM veremén fut**
(USR-belépési SP ≈ 0x7FFE; a boot CALL-keretei ~40 B mélységig, a
PERSIST 0x7E00-0x7EFD-en tág határral nem ütközik).

**Teszteszköz-hiba is kijavítva:** a szalag-úton az elszállás (0x27 @ 0x4667 =
szótár-adat a motor-zónában) oka az volt, hogy ebben a körben a csomaggen
kimaradt a láncból → az ELAVULT pioco-0.1.tape-ben a stage-2 CALL STG1LOAD
címe a régi (3 bájtal nagyobb) boot LOADBLK-jére mutatott → a rutinba 3 bájttal
beljebb esve a fejléc-elcsúszás → TBL-tévedés → a szótár a 0x4600-ra íródott.
**Elavulási kapu** a szimfuttatasban: a szalag motor-blokkja bájtonként
egyezhessen az aktuális motor0.bin-nel. (A csomaggen parse_and_verify payload
mezője data[:0] — üres; a kapu a szalagot közvetlenül olvassa.)

**Verzió:** v0.5 = pioco-0.5.p (5100 B, REM-törzs 358 B, adat 0x41FB-től,
D_FILE=0x53DB), splash "16K  PIOCO  0.5". Teljes lánc zöld: epites →
csomaggen → szimfuttatas → pgen → pfuttatas. Nyitott tétel: a romsim
teljes ROM-szintű végpont-tesztje (a saját sim NMI/IX-protokollja még nem
hű a 0x0066-ás állapotgéphez — a pfuttatas + a fejléc-kapu a mérvadó).

## 2026-11-22 · 3. fázis, 10. szelet — A RESTART VALÓDI GYÖKERE: AZ ELVESZETT JAVÍTÁS (D-4.2) ✅

**A gazda jelzése:** a 0.5 sem indul. Következmény: felépítettem a fej nélküli
VALÓDI emulátort (ZEsarUX 13.1-B1, --vo stdout/null, ZRCP távvezérlés —
eszkozok/zvaloditest.py), és benben futtattam a fájlt. A lelet lesúlyos:
**a D-4.0-ás NXTLIN-javítás soha nem került a fájlba** — egy git-rebase
konfliktusfeloldása (a 9. szelet végén) a pgen.py régi `hw(32, data_start)`
sorát és a pfuttatas fejléc-kapujának hiányát hagyta meg; a 0.4 és az 0.5 is
hibás NXTLIN=0x41FB-val készült, a kapu nélkül a lánc zöldet mutatott.
Az emulátorok a .P betöltése után NXTLIN-ra ugranak (ZEsarUX-ben
megfigyelve: a saját autostartos tesztfájljuk magától fut le) — a
hordozócím az XOR-adatot futtatja BASIC-ként → azonnali restart, minden
verziónál. A diagnózis tehát 0.4 óta helyes volt, a javítás elveszett.

**Javítás (D-4.2):** pgen NXTLIN = 0x407D (az 1. sor címe — a zmakebas
autostart receptje; a betöltő emulátorok így REM → RAND USR 16514 → a
boot útvonalra lépnek) + a pfuttatas VÉGLEGES bájtonkénti fejléc-kapuja
(0x74 B a zmakebas createHeader receptje ellen, NXTLIN-nal együtt).

**Igazolás valódi emulátorban (ZEsarUX 13.1-B1):** mindkét betöltési úton
(közvetlen memóriakép és --realtape/--fastautoload) a boot lefut,
D_FILE=0x4200, a képernyőn "PIOCO AI" / "16K  PIOCO  0.6", a CPU a SLOW
kijelzőzési koreográgiában stabil (PC a tükörzött képernyőcímeken — a
ZX81 "kijelző-végrehajtása", a regiszter-pillanatképben visszaigazolva).
A lelet: kazetta/kepernyokep_valodi.txt. A futógépes bizonyság innentől
a szimulátor-hűség vitája helyett közvetlen: ami ZEsarUX-ben fut, az a
valódi gépen is fut.

**Verzió:** v0.6 = pioco-0.6.p (5100 B), splash "16K  PIOCO  0.6".
Teljes lánc zöld: epites → csomaggen → szimfuttatas → pgen → pfuttatas
→ zvaloditest (valódi emulátor, mindkét út).

## v065.3 után: a válaszadás vizsgálata (PC-motor igazolás + kettéosztás)

- A teljes v064-es ellenőrzés a chat-PROMPTIG jutott (banner + `you>`),
  a válasz-előállítást valós gépen senki nem mérte — ez a mostani
  jelenség (prompt él, válasz nincs) valószínűleg nem a v065 shell
  hibája, hanem a v0.6.4 motor-útvonal sosem tesztelt következő lépése.
- PC-igazolás (host/host_chat, base_g.bin): a motor BETÖLT és VÁLASZOL.
  A blob karakterkészletének 0. bájtja (0x0D) a mai PC-motor 0x0A
  elvárásával ütközik (rt_model_load rc=-6) — a szalagban lévő régi
  bináris viszont épp a 0x0D-t várja (v0.6.4-es igazítás), ezért a
  gépen a modell BETÖLT (a banner ezért jelenik meg).
  PC-teszt eljárás: index28-at 0x0A-ra állítani, additív checksumot
  újraszámolni, majd `./host/host_chat` (dátum/idő profil után a
  válaszok jönnek, pl. `WHO ARE YOU` -> rövid, durva G-osztályú válasz).
- A ZX81-oldali konzolút statikusan tiszta (D_FILE+1+row*33, sorok 8-21,
  saját görgetés, üres hal_flush, entropy=FRAMES) — a nyomozás a
  gen_reply/rt_chat_gen gépi szintű lépéséreTerjed: verem (USR-belépés
  SP-je ~0x7FF6, crt0 nem állít SP-t) vagy a SLOW-módú generálás
  látható fagyása (a gépelés után a képernyő percekig mozdulatlan,
  a válasz karakterenként jön).
- Döntő kettéosztás (a gazdának): az EREDETI GLM_v064_RT16_TOPICS.t81
  futtatása (LOAD "" -> RUN -> boot -> profil -> you> -> kérdés).
  Ha ott sem jön válasz: a hiba a v0.6.4 motorban van (v066: z88dk
  újraépítés SP-kezeléssel + gondolkodás-jelzővel). Ha ott jön: a
  v065 shell-lánc a gyanús.

## v065.4 + Z80-szintu nyomozas lezarasa (a valasz-hiany ket gyokere)

A v065.4-es kasszetan a max_new byte-patch van (a v065.3-as
"azonnali visszateres you>-ra" tunet elsodleges oka), DE a valaszadas
meg mindig nem mukodik — es most mar tudjuk, hogy miert.

### 1. Gyoker 1: max_new = 0 (JAVITVA)

A `ports/zx81/app16.c` ZX81-port SOH NEM hivja meg a `rt_chat_init()`-et
(a PC-port hivja). Ezert a `chat.max_new` 0 maradt, es a generalo ciklus
egyszer sem futott le: azonnali, ures, crash-mentes visszateres.
Byte-patch: az img+0x2DF0 tenylegesen lefuto max_new-fetch kodjat
`LD DE,$0048` (72) + 7xNOP cserere; banner "tinyllm v0.6.4" -> "v0.6.5".
Eszkoz: `tools/motorfix.py`, integralt a `tools/rtlbuild.py`-ba.
Eredmeny: v065.4 kasszeta (17 blokk, t81verify OK, md5 bdaad407).

### 2. Gyoker 2: a szallitott binaris generalo kodja serult (IGAZOLT)

Z80-szintu validacio a romsim magjanak javitasaval es differencialis
teszttel:

- **romsim mag 5 hibanak javitasa** (`eszkozok/romsim.py`): CB-utanasos
  SRA/SLL felcsereles, BIT/RES/SET dispatch elcsuszas (reg es (HL),
  tovabba DD/FD CB is), INC/DEC P/V forditva, SBC HL,rr P/V. A torture
  teszt 26/26 zold.
- **Harness v2** (a chat+model structok a valodi cimeken, $5874 / $583C,
  pointeres rt_model layout): a generalas 17935 lepes utan PC=0x0000-en
  keresztul szalad (SP=0x7E40).
- **SP-kovetes:** a 0x63D3-as matmul-fuggveny kialso ciklusteste
  ITERACIONKENT 8 bajttal melyebben hagyja a vermet; a masodik
  iteracio garbage hatart olvas; az epilogus RET-je 0x0000-et huz fel.
- **Differencialis teszt a PyPI `z80` referencia-emulatorral:** az
  UGYANAZ a setup az UGYANOTT bukik (PC=0x0000, SP=0x7E40, ~17k lepes)
  -> a szimulator jo, a SZALLITOTT `rtchat16.bin` generalasi utvonala
  valoban hibas (valoszinuleg z88dk forras/compiler konvencio-mismatch
  a regi buildben; a build16kban ket kulonbozou meretu rtchat16 is van).
- **Kovetkeztetes:** a max_new patch onmagaban NEM teszi mukodoke a
  motort. A tenyleges javitas a motor UJRAEPITese z88dk-val (a v066
  LD SP, RAMTOP plan elefeltetele is ez).
- **Forras-szintu javitas a rebuildhez:** app16.c-be bekerult a
  `chat.greedy = 0; chat.max_new = 72;` inicializalas (state_apply/
  state_default utan) — a max_new gyoker forras-szintu foltja.

## v066: a motor UJRAEPITVE z88dk 2.5-tel - a valaszadas Z80-szinten MUKODIK

- A z88dk 2.5 forrasbol epult (a Debian/Ubutu csomagok torolve, a
  releases csak forrast ad); az appmake/z80asm felulozasai:
  ti8xk kihagyva (gmp hiany), perl make_lib_list javitva, zx81 clib
  libsrc TARGET=zx81 + ixiy stdlib objektekkel epult.
- Forditas (ports/zx81): DEFS = RT_MAX_VOCAB=48 CTX=8 EMB=16 HID=48
  APP_MODEL_MAX=10240 MEM_MAX=6 JOURNAL_MAX=8 LINE_MAX=64.
  Eredmeny: rtchat16.bin = 13210 B (regi: 13542), boot16.bin = 5897 B
  (regi: 5137). A javitott app16.c benne van (chat.greedy/max_new init,
  banner v0.6.6).
- Z80 harness (harness_new.py): chat=$715C model=$7134 rt_chat_gen=$6628,
  blob 0x746A (a build_image keplettel egyezik). Eredmeny:
  steps=19 698 912, HL(n)=72 (teli valasz), tiszta HALT, SP=0x7E78.
  A regi binarissal ellentetben NINCS veremszivargas - az ujraepites
  meggyogyitotta a generalast.
- Uj kasszeta: tools/v066build.py (motorfix NELKUL - a forrasbol javult):
  RTLOAD01 shell (V066 banner) + RTBOOT1M (uj boot, NXTLIN patch) +
  14 blokk az uj motorral.
  GLM_v066_RT16_TOPICS.t81 = 243868 B, 16 blokk, t81verify OK.
  md5: b195d8a5694ca176a28295203a4e6fdf
- Ezutan: valodi emulator/gep ellenorzes (LOAD "" -> RUN -> ENTER ->
  profil -> kerdes -> valasz), majd a fazis-3 RAMTOP/LD SP terv.

## v066 valosi gepi teszt: a boot elso logo-sora utan fagy - izolalas

- **Felhasznaloi jelentes (valodi gep):** a 15 KB-os elso blokk (RTLOAD01)
  betolt, az RTBOOT1M is, de a tobbsoros karaktergrafika logonak csak az
  ELSO sora jelenik meg, aztan a gep lefagy. (Megjegyzes: az elso blokk
  azert 15 KB, mert nem "pár BASIC sor", hanem a teljes RAM-kép
  0x4009-0x7FFD kijelzo-fajllal egyutt - igy allitja helyre a LOAD a gep
  alsó memóriáját; a BASIC sorok benne vannak.)
- **romsim-mutermek, LEZARVA (kontroll-teszttel):**
  1. A RUN-gepeles mar a BIZONYITOTAN MUKODO `pioco-0.6.p` kontrollal is
     elhal a szimulátorban (sysvars 0xFFFF) -> a romsim RUN/INPUT
     gepelés-utánzása megbízhatatlan, programindításra NEM használható.
  2. Közvetlen boot-harness (teljes kép 0x4009-tol, PC=0x4082): a
     CALL $0F2B (SLOW) soha nem tér vissza - UJ (2.5-ös crt0) ES REGI
     crt0-val egyaránt. Mivel a v064 ugyanazzal a `cd 2b 0f` hívással a
     valodi gepen MUKODOTT, ez a szimulátor display-render/NMI
     műterméke - a valodi fagyás oka NEM ebben rejlik. Több szim-időt a
     hibába fektetni NEM ér.
- **Izoláló kasszetak (a crt0/codegen gyanu eldöntésére):** a v065.4-ben a
  RÉGI boot bináris (rboot16.bin, 5137 B, z88dk 1.8, banner "v0.6.4") a
  valodi gepen felbootolt a you> promptig. A v066 bootja ujraepitett
  (5897 B, z88dk 2.5 crt0: save81/zx81_altint utvonal). Két uj kasszeta:
  - `GLM_v066A_RT16_TOPICS.t81` = UJ motor (13210 B) + RÉGI boot
    (boot16_v064.bin). HA EZ MUKODIK: a hibás a 2.5-ös boot-újrafordítás,
    es a felhasznalonak azonnal valaszolo v066-ja lesz.
  - `GLM_v066o_RT16_TOPICS.t81` = UJ motor + regi-crt0-val ujraforditott
    boot (boot16_oldcrt0.bin, 5521 B). Tartalék: ha a v066A sem jó, ez
    dönt a crt0 vs. 2.5-ös codegen kérdésről.
  - `tools/v066build.py` paraméterezve (boot-hossz 5137/5521/5897,
    tetszőlegs kimeneti név); a két boot-bináris a build16/-ben
    (boot16_v064.bin, boot16_oldcrt0.bin).
  - md5: v066A = 25fb7bc4ffe0a8392bfb36d13dc94b29,
    v066o = 01f570c98ffc096c0f2d05137de2054c (mindkettő t81verify OK, 16 blokk).
- Ha a v066A sem jó a valodi gepen: kovetkezo kandidatus a 2.5-ös
  codegen a say()/hal_putchar útvonalon (-O1/-O2 ujraforditas), vagy
  diagnosztikai byte-patch a logo masodik sora elotti elso hívásra.

## v066B: boot nelkuli lanc + PAUSE 0 (2025-, fagy-nyomozas 3. kor)

- **Donto bizonyitek - a boot felmentve:** a v065.4-es (valodi gepen MUKODO)
  es a fagyo v066A kazetta RTBOOT1M blokkja bajtonkent OSSZEHASONLITVA:
  **0 eltérés (15897 bajt)**. A shell (RTLOAD01) csak 213 bajtban ter el,
  mind szoveg/banner. A boot-binaris tehat NEM a bunoS.
- **Szim-mutermek, LEZARVA (masodik kor):**
  1. A boot altint-blobja a szimban a 0x7A59-es FRAMES-spinben ragad
     (az elso NMI-ra var); a blob-hivas NOP-olasaval a boot LEFUT es
     a getchar-gatenel EL.
  2. Az UJ motor crt0-ja (z88dk 2.5 zx81_altint) a 0x40F2-es FRAMES-spinben
     ragad - szinten elso-NMI-varakozas. A REGI motor (v065.4) a 0x7A59-es
     blob-spinben. Mindketto a szimulator kapuzott-NMI modelljeben nem
     tuszkodik ki; valosi HW-n a v064-ben atmentek -> a szim NEM dantobiro
     az NMI-varakozasoknal.
  3. A RUN-gepeles 0xFFFF-es sysvars-mutermike a KONTROLLAL (pioco-0.6.p,
     valosi gepen bevalt) is megvan -> a romsim RUN/INPUT utanzasa
     megbizhatatlan (a korabbi kontroll-kerdes ezzel LEZARVA).
- **PAUSE token javitas:** a korabbi jegyzet PAUSE=0xF1-et mondott - HIBAS,
  a 0xF1 a LET. Ket fuggetlen forrasbol igazolva: a kutatas/zx81.rom
  kulcsszo-tablaja ES a Wikipedia ZX81 karakterkeszlet-tablaja (a sorok
  egyeznek a valosi gepen bevalt tokenjeinkkel: INPUT=0xEE, LOAD=0xEF,
  USR=0xD4, THEN=0xDE, IF=0xFA...): **PAUSE = 0xF2** (LIST=0xF0, LET=0xF1,
  PAUSE=0xF2, NEXT=0xF3, POKE=0xF4, PRINT=0xF5).
- **UJ kasszeta GLM_v066B_RT16_TOPICS.t81** (boot NELKUL, 15 blokk, verify OK,
  md5 518c1dc953edd105838b0b37dbc22811):
  - a shell NEM tolti az RTBOOT1M-et: egyenesen LOAD "RTBASE16" -> ha
    valasol, a boot-logo/kerdeses resz volt a kornyezeti bunoS; ha nem,
    az UJ motor 2.5-os crt0/altint indulasa a kovetkezo gyanusitott
    (kovic: -O1 ujraforditas -> v066C).
  - a shell INPUT C gate LECSERELOVE a felhasznalo kererearasara:
    **PAUSE 0** (`F2 7E 00 00 00 00 00` = barmely billentyure tovabblep;
    a PAUSE 4e4 ervenytelen lenne >32767, igy egyertelmuen PAUSE 0).
  - a motor app16.c forrasszintu initje (chat.greedy=0, chat.max_new=72)
    garantalja, hogy profil-kerdesek NELKUL is valaszol.
  - byte-ellenorzes: a shell 6 sora kidekodolva pontos (REM + 3 PRINT +
    PAUSE 0 + LOAD "RTBASE16"), 0x76 csak sorszarvan, 0xF1 sehol.
  - Epites: `python3 tools/v066build.py build16/rtchat16.bin \
    build16/boot16_v064.bin zx81/16k GLM_v066B_RT16_TOPICS.t81`
    (a "v066b" nev B-modot kapcsal: nincs boot blokk).
- Tesztelelesi eloiras: a kovetkezo valosi teszt ELKAPCSOLAS-BEKAPCSOLASSAL
  kezdodjon (power-cycle), mert a gep allapota magyarazhatja a
  v065.4-vs-most paradoxont.

## v066C: a feher kep ket oka megtalalva es javitva

**Felhasznaloi jelentes (v066B):** "Szep feher kepet kaptam... total kiakadt
a betoltos utan azonnal... A REM sor ep, tehat a toltes eleje biztos jo."

### 1. hiba: a PAUSE 0 sorban hianyzott a szamjegy-bajt (biztosito javitas)

A v066B shell PAUSE sora `F2 7E 00 00 00 00 00` volt - HIANYZIK belole a
'0' szamjegy-karakter (0x1C). A ROM bizonyiteka (Logan & O'Hara listing):
a futasideju kifejezes-elemzo SCANNING ($0F55) csak SZAMJEGY-karakterre
(0x1C-0x25) agazik az S-STK-DEC ($106F) szam-beolvasoba (vagy '.'-re,
0x1B -> S-DECIMAL); a meztelen 0x7E-markerre a S-FUNCT ag jut
(`SUB +C4; JR C,REPORT-C` - 0x7E < 0xC4 -> **REPORT C Nonsense**). A kanonikus
alak: szamjegy(ek) + 0x7E + 5 FP-bajt (ugyanigy irja a usrlines a 16514-et:
zx_digits+0x7E+zx_fp). Javitas: `F2 1C 7E 00 00 00 00 00`.
Ez a hiba REPORT C-t adott volna (nem feher kepet) - de a sor igy is
kotelezoen javitandora bizonyult.

### 2. hiba (a feher kep fo gyanusitottja): a motor mergelte az IX-et

- A ROM NMI-lanca: `0066 NMI: ... 006F NMI-CONT: ... JP (IX)` - a kijelzo-vonal
  rajzolas az IX altal mutatott rutinra tortenik (friss gepen a ROM sajat
  $0281/$028F; a mi ALTINT_ON blobunk sajat $7AC9-es rutinja).
- A kiszallitott, valodi gepen BEVALT v0.5.x motor main()-je az ELEJEN
  hivta az ALTINT_ON-t: `CALL $7A40` (a t81check16_v05.py SLOW_SEQ
  `CD 40 7A ...` ellenorzes bizonyitja; a v064 kazetta Minden blokkjaban
  pontosan 1 elofordulas).
- A z88dk 2.5-os UJRAEPITETT motor (v066/v066A/v066B) ETTOL ELFERTOZETT:
  a main() eleje `ld ix,$4000` + `call $0F2B` volt - az `ld ix,$4000`
  az IX-et a sysvar-teruletre mutatta, ES a blob-install hianyaban a
  SLOW gep valos HW-n az elso NMI-nal a `JP (IX)` a $4000-re ugrott,
  ahol sysvar-bajtokat hajtott vegre -> osszeomlas FAST-ban -> **orok feher
  kep**. Bajtszintu igazolas: a build16/rtchat16.bin (13210 B) egyetlen
  `CD 40 7A` bajtsort sem tartalmaz.
- A boot nelkuli v066B lancban raadasul senki sem installalta a blobot:
  az eddigi Minden lanc boot-tal indult, a boot tette meg; igy a motor
  valos HW-n soha nem futott boot nelkul.
- **Javitas (app16.c):** a main() eleji #asm most a bevalt szekvencia:
  `call $7A40` (ALTINT_ON: IY=$4000, SLOW, IX=$7AC9) - a $7A40-es blob
  minden SHORT blokkkepben benne van (build_image), a main() futasakor
  mar betoltve.

### Az uj motor + kasszeta

- Forditas (azonos recept, mint a v066): `zcc +zx81 -vn -O3 -startup=2 -m
  -o rt_v066c -DRT_MAX_VOCAB=48 -DRT_MAX_CTX=8 -DRT_MAX_EMB=16 -DRT_MAX_HID=48
  -DRT_APP_MODEL_MAX=10240 -DRT_MEM_MAX=6 -DRT_JOURNAL_MAX=8 -DRT_LINE_MAX=64
  -I$ENG app16.c hal_zx81.c rt_charset.c rt_model.c rt_engine.c rt_chat.c`
  -> **13206 B** (org $4082), map: model=$7130, chat=$7158, rt_chat_gen=$6624,
  main=$4F31; a CALL $7A40 a mainben abs $4F34-nel.
- **Z80 harness (tools/harness_v066.py, cimek az UJ mapbol):** zold -
  steps=19 698 912, HL(n)=72, SP=$7E78, tiszta HALT. Megjegyzes: a teljes
  72-token valasz ~19.7M lepes (l_small_mul); a regi 5M-os lepes-plafon
  tul alacsony volt -> 60M-ra emelve, a binaris utvonal a repobeli
  build16/rtchat16_v066c.bin-re allitva.
- **UJ kasszeta GLM_v066C_RT16_TOPICS.t81** (boot nelkuli B-mod, 15 blokk,
  verify OK, md5 351083bbc9388c75a4fc255384108ba2): javitott PAUSE-sor
  (`F2 1C 7E 00 00 00 00 00`, a hibas `F2 7E` forma sehol) + az uj motor
  mind a 14 blokkban (CALL $7A40 mindenkepp jelen, ellenorizve).
- build_all.sh: minden v066-lepes az uj motorral + 9/9 v066C lepes +
  harness futtatas; teljes futtas 9/9 zold.
- Teszteloiras: power-cycle, LOAD "" -> RUN -> PLAY -> barmely billentyu.
  A PAUSE alatt es a LOAD alatt a kep FEHER - az NEM hiba (FAST/LOAD alatt
  a kijelzo-generator kikapcsol); ~1.5-2 perc utan a gepnek vissza kell
  jonnie a kepernyore es a "you>" promptra.

## v066D: a kettes szint (kerdesek + modulbetoltes UTAN) összeomlasa -> REGI crt0

**Felhasznaloi jelentes (v066C):** "az adatokat bekerte, betoltotte a
kovetkezo modult, majd megjelent alul egy grafikus karakter, egy kerdojel
es ismet egy grafikus karakter. Gombnyomasra a felso sort kiusztatta balra,
majd eltunt a kep es ket vastag fekete csik fut fuggolegesen."

### A jelentés erteke

- A v066C Ket nagy lepest tett: a profil-kerdesek MUKODTEK es a modul
  BETOLTOTT - a main() eleji CALL $7A40 (IX=$7AC9) fix hatos, a motor el.
- Az összeomlas most a 2.5-os crt0 SAJAT altint-masolatanak kornyekezeteben
  van (a crt0 startup=2-n az sajat 0x4157-es altintjat installalja, a mi
  blobunk meg felulirja IX-et - a kettvegyites valos HW-n soha nem volt
  tesztelve), ill. a prompt/echo kijelzo-utjan. A "grafikus karakter, kerdojel,
  grafikus karakter" garas prompt es a billentyure jotto balra-uszas+fekete
  csikok a kijelzo-lanc karenciajanak tunetei.

### A dontes: a tervezett 3. ut - REGI crt0 (v066D)

- Az egesz motor UJRAEPULVE a REGI (z88dk 1.8-kori, valos gepen BEVALT,
  v0.6.4-ben hasznalt) crt0-val: `ports/zx81/build16k/zx81rt_crt0.asm`
  (org 16514; startup=1 -> call $F2B SLOW; nincs sajat altint-install).
- A 2.5-os z80asm kompatibilitasi javitasok a masolaton
  (zx81/v066d_crt0.asm): a HRG-agak hrg_on/hrg_off hivasai es a
  zx81_altint.def INCLUDE kikommentezve (a mi motorunk maga hivja a
  $7A40-es blobot), plusz a 2.5-os clib altal kovetelt
  __CLIB_ZX_CAPITAL_TRANSFORM / __CLIB_ZX_INVERSE_TRANSFORM defc-ek
  (mode 0: kisbetu -> nagybetu).
- UJ motor: **12648 B** (org 0x4082), map: model=$69DC, chat=$6A04,
  rt_chat_gen=$6314, main=$4C21; a CALL $7A40 a main elejen (abs $4C24),
  pontosan 1 db - a bevalt v0.5.x-mintaval egyezik.
- **Z80 harness: zold** - steps=19 698 912, HL(n)=72, SP=$7E78, tiszta HALT
  (tools/harness_v066.py a v066D binarisra + cimekre allitva).
- **UJ kasszeta GLM_v066D_RT16_TOPICS.t81** (15 blokk, verify OK,
  md5 0aa2de00477fc52e70ba9058379298e9): shell "PICO AI V066D IS LOADING",
  PAUSE 0 bajtok F2 1C 7E 00 00 00 00 00, CALL $7A40 Minden (14/14)
  motorblokkban.
- build_all.sh 10/10 lepes; teljes futtatas zold.
- Ha a v066D sem jo valos gepen: a kovetkezo izolacios lepes a motoron
  beluli LOAD-ut (a ROM LOAD IX-kezelese) es a CRT0-vegleges ellenorzes;
  de a v065.4-es valos-gepi tapasztalat (REGI crt0 + blob install = el a
  you>-ig) erosen e mellett szol.

## v066E: a bevalt v065.4-es lanc + a javitott motor (a "semmi se valtozott" utan)

**Felhasznaloi jelentes (v066D):** "semmi se valtozott" - a REGI crt0 sem
segitett: ugyanaz a kep, mint a v066C-ben (kerdesek + modulbetoltes OK,
utana garas prompt, billentyure uszas + fekete csikok).

### A crt0-gyanu LEZARVA, a bajonetalani kulonbseg: a BOOT

- A v065.4 (a te gepeden eljutott a you>-ig) es a v066C/D kozott mar CSAK
  egy strukturális kulonbseg van: a v065.4-ben a lanc RTBOOT1M BOOT-tal
  indult. Bajtszintu igazolas: a boot16_v064.bin (5137 B) maga tartalmaz
  1 db CALL $7A40 (blob-install, IX=$7AC9) ES 1 db CALL $0F2B (SLOW) -
  vagyis a BEVALT lancban a boot epitette fel a kijelzo-kornyezetet,
  mielott a motor barmihez nyult volna, es a boot kerdezett (logo + kerdesek).
- A boot nélkuli lancokban a BASIC-szintu kerdesek utan a motor
  "nyers" LOAD-kornyezetben indul - ez a kulonbseg (chained LOAD mas
  regiszter-kornyezete, l. a retro-tinyllm STATUS 3. pontjat) a maradok
  gyanusitott.

### v066E: az egyetlen bevalt konfiguracio + a megjavitott motor

- Lanc: RTLOAD01 shell (PAUSE 0 kapu, "PICO AI V066E IS LOADING") ->
  RTBOOT1M (a BEVALT v0.6.4-es boot, bajt-azonosan visszaallitva:
  a kasszeta RTBOOT1M blokkja bajtrol bajtra egyezik a v065.4-essel -
  programozottan ellenorizve) -> a JAVITOTT v066D motor 14 blokkja
  (mindben 1 db CALL $7A40, ellenorizve).
- A v065.4-hez kepest az EGYETLEN elteres a motorblokkok tartalma
  (uj, sérult-codegen-mentes engine) - pont az, ami javitva lett.
- UJ kasszeta GLM_v066E_RT16_TOPICS.t81 (16 blokk, verify OK,
  md5 0151b212c3509fcfc856e37dea3fe04e). build_all 11/11 lepes.
- Ha EZ sem valasol valos gepen, akkor a motor-indulas utani allapotban
  keresendo a hiba a boot-kornyezeten kivul is (motoron beluli LOAD-ut,
  DF_CC/echo ut) - de a v065.4-es tapasztalat alapjan ez a legnagyobb
  esellyel indulo konfiguracio.

## v066F: a feher-kep crash GYOKERE megtalalva es javitva - a crt0 AF'/SLOW-ja

**Felhasznaloi jelentesek (v066B..E):** "szep feher kep... total kiakadt" (B);
"grafikus karakter, kerdojel, grafikus karakter... gombnyomasra a felso sor
kiusztatva balra, ket vastag fekete csik" (C); "semmi se valtozott" (D);
"gombnyomrasra kiusztatja a legfelso sort balra, majd lefagy feher keppel" (E).

### A nyomozas lezarasa (harom szmok esese, aztan a donto bjt-szintu diff)

1. **IX-szm LEZARVA:** sem a mi (v066D), sem a kiszallitott motor nem tartalmaz
   EGYETLEN DD-prefixes utasitast sem - mert a z88dk 2.5 zx81-cele alapbol
   `-mz80_ixiy` fordit (a config: `-Cs--reserve-regs-iy -L.../clibs/ixiy`,
   ixiy_clib). Ezert a forras `ld ix,16384`-e a binarisban `FD 21 00 40`
   (LD IY,$4000) - UGYANAZ, mint a bevalt binarisban. Teves gyanu.
2. **A kiszallitott $7117 azonositva:** `21 E4 40; E5; C3 24 71...` = a z88dk
   1.8 heap-free (freeall) rutinja a cleanupbol - mi nem hasznalunk malloc-ot,
   nem kell helyettesiteni.
3. **A donto lepes: bajt-szintu crt0-osszehasonlitas** (kiszallitott 1.8-as
   $4082.. vs mi v066D $4082..). A kulonbseg PONTOSAN ket dolog:
   - a bevalt belépés: `save81; CALL $0F2B (SLOW); ld (start1+1),sp; ...`
     - a miénkbol a `CALL $0F2B` HIANYZIK;
   - a bevalt save81: FLAGS-mentes + `EX AF,AF'; ld (a1save),A; EX AF,AF'`
     - a miénkbol az AF'-mentes HIANYZIK;
   - a bevalt restore81: `EX AF,AF'; ld A,(a1save); EX AF,AF'; EXX; ld HL,
     (hl1save); EXX; LD IY,$4000; RET` - a miénkbol az AF'-visszatoltes HIANYZIK.
   Mindezt az okozta, hogy a 2.5-os zcc -startup=2-vel az IF-gardok
   (`IF (!DEFINED_startup | (startup=1))`) FALSE-t adtak, es a hivasok/bajtok
   KIKERULTek a binarisbol (a forrasban megvannak!).

### A mechanizmus (ROM-bol bajtonként igazolva)

- A ZX81 NMI-szinkronszamlalo az **A'**-ben el: `$0066: EX AF,AF'; INC A;
  JP M,$006D; JR Z,$006F; ...` - a kijelzo-tanc CSAK akkor fut le, ha a
  INC elotti A' PONTOSAN $FF; a tanc a `$02A0: EX AF,AF'`-nal irja vissza
  A'-t a MARGIN ($4028) szamabbol (MARGIN=2 -> $FF = stady state).
- A bevalt crt0-ban a getk() MINDEN hivasnal meghivja a restore81-et
  (binarisban igazolva: $40A9 ket hivoja: a cleanup es a getk $6CC5), tehat
  minden billentyu-lekerdezes VISSZAPINNLI az A'-t az USR-belepessel
  elmentett ertekre - a tanc szinkronja sosem csuszik el.
- A v066D/E-ben az AF'-kezeles hianya miatt a 2.5-os clib kodja (amely af'-
  et hasznal) osszekeverheti a szamlalot -> kimaradt kepkockak (a "felso sor
  kiuszik balra" a klasszikus ZX81 frame-slip!), elromlik a CDFLAG-tiltatas,
  a tanc `JP (IX)`-ja rossz kornyezetben fut -> PC=0 -> ROM init ->
  RAM-CHECK ($03C9: CALL $02E7 sync + $02-toltes) -> **feher kep**.
- Ez egysegesen magyarazza a v066B "azonnali feher kep"-et es a v066C/E
  "halal a modulbetoltes utani elso gombnyomasra"-t: a lanc BASIC-vezérelt,
  a crt0-kilépés + UJRA-bepés MINDEN modulbetoltesnel lefut.

### A javitas (v066F) - a bevalt forma pontos masa

- UJ crt0: `zx81/v066f_crt0.asm` (a v066d_crt0-bol): a `call $F2B` (belépés),
  az AF'-mentes (save81) es az AF'-visszatoltes (restore81) FELTETEL NELKULI,
  az a1save adatterulet mindig jelen. Igazolas a kasszetta-motorban:
  - belépés `$408A: CD BB 40 (save81); CD 2B 0F (CALL $0F2B)` ✓
  - restore81 `$40AC: 08 3A CC 40 08 D9 2A CD 40 D9 FD 21 00 40 C9` =
    BAJTON AZONOS a bevalt binaris $40BE.. formaival ✓
  - save81 `$40BB: 3A 01 40 32 D1 40 08 32 CC 40 08 D9 22 CD 40 D9 C9` ✓
- UJ motor: **12662 B** (org 0x4082), map: model=$69EA, chat=$6A12,
  rt_chat_gen=$6322, main=$4C2F; a CALL $7A40 a main elejen (1 db).
- Z80 harness (tools/harness_v066.py cimekkel): ZOLD - steps=19 698 912,
  HL(n)=72, SP=$7E78, tiszta HALT.
- UJ kasszeta **GLM_v066F_RT16_TOPICS.t81** (16 blokk, verify OK,
  md5 57d8fbbbad4c5cca39458e38e0b41c41): a BEVALT v065.4-es lanc
  (RTLOAD01 PAUSE 0 kapu -> RTBOOT1M bajt-azonos) + a 14 motorblokk,
  mindben ellenorizve a CALL $7A40 + a SLOW-belépés + az AF'-par.
- build_all.sh **12/12** lepes, teljes futtatas zold.
- tools/v066build.py: 12662 B-os motor elfogadva, V066F verzioszoveg.

### Ha a v066F sem jo valos gepen (B-terv, elokeszitve)

- A kiszallitott 13542 B motor SP-leakje ($63D3 matmul ciklus, iteracionkent
  8 B, RET 0x0000 - sp_leak.py valos reproduce-vel) bajt-patchje a kovetkezo
  izolacios lepes; igy a teljes 2.5-os toolchain-kockazat kikapcsolhato.

## v066G: a "nem valaszol" GYOKERE (adathiba) + a boot-tunetek javitasa - a szim VALASZOL

**Gyoker 1 - ADATHIBA (a felhasznalo "nem valaszol / azonnal you>" tunete):**
a `models16_v05/` class-G blobok (base_g + 13 tema, 1030 B) charset[0]
bajtja **0x0D** (`'\r'`), a tanitas viszont `'\n'` (0x0A) szemantikaval
tortent (`training/rtcharset.py`: NEWLINE = IDX["\n"] = 0). A C-oldal
`RT_CHARSET="\n abc..."` -> az rt_model_load szigoru charset-ellenorzese
**-6-tal elutasitotta minden blokk modelljet** -> ures modell -> 0 emit ->
a felhasznalo akkor kapott "you>"-t, hogy a generacio el sem indult.
A szallitott v064 csak azert ment at, mert az 1.8-as z88dk fehreforditotta
az ellenorzest; a 2.5-os helyesen hasonlit, es felszinre hozta a lappango
adathibat. Javitas: a 0. pozicioban `'\n'` es `'\r'` egyenerteku
(`engine/rt_model.c`), a blobok ujrageneralasa helyett mindefelhez jo.

**Gyoker 2 - SZIMULATOR-HIBA (tobb kornyomozasi tevut lezarasa):**
a v066G szim elejen a modell -6-tal elutasitva TUNTEJT - a DEEP-trace
utasitas-szintu nyomkovesevel kiderult, hogy a `romsim.py` Z80
**OR/XOR/AND utasitasai nem allitottak be a Z flaget nulla eredmeny nel**
(`F = r & (FS|FZ|F5|F3)` - a Z bit a 6-os bitre villant, nem a nullara).
A sccz80 altal generalt `LD A,D / OR E / OR H / OR L / JR NZ` (i==0 teszt)
mintara ez minden 'i==0' elagazast rossz agra terelt. **A korabban
feltetelezett "2.5-os sccz80 fehreforditja a charset-ellenorzest" TEVES
volt** - a forras jo volt, a szim hazudott. Javitas: `eszkozok/romsim.py`
ALU ops 4/5/6 - `FZ if r==0` + paritas (P/V), az AND H-flagjevel.

**Gyoker 3 - APP-hiba (a "grafikus karakter / kerdojel" boot-tunet):**
`recall_print()` EW-tipus-vedelem nelkul say()-t hivott garbage/ures
allapotnal (wild pointer), es a `state_default()` nem toltotte az
uname-et (b[4..11]) szokozzel. Javitva mindketto (app16.c).

**Szim-igazolas (GLM_v066G_RT16_TOPICS.t81, javitott romsim, build4 =
12778 B, int-temporariusok a charset-loopban):**
- boot tiszta: `tinyllm v0.6.6` -> `udv! /help` (garbage nelkul),
- `rt_model_load` visszateres = **0**, a modell betolt (blob @0x72BA),
- **115 emit-hivas, 3 generalt valasz** (SEQ: HI / HOW ARE YOU TODAY
  MY FRIEND / TELL ME ABOUT STARS), minden valasz utan visszatert a
  `you>` promptba - nincs feher kep, nincs fagyas, a gep a ROM SLOW
  varo-ciklusaban iddogal,
- a kasszettan a modell-blob az uj motorhoz atpozicionalva (0x7246 ->
  0x72BA); a v066build.py assert-je 12778 B-t elfogad, V066G verzioszoveg.

**Maradt:** a valosi gepi teszt; a recall "emlek:"-utvonal szimbeli
tesztelese ervenyes allapottal; a models16_v05 fejecek vegleges
rendbe hozasa (pack.py ujrafutas) dokentalva.

## v066H: a D-FILE-tulcsordulas ("félbevágott inverz K") GYÖKERE javítva - 4 hiba, szimmel igazolva

**A felhasználó tünete:** a képernyő jobb alsó sarkában félbevágott,
inverz betű; görgetés után hibás adat a D_FILE-ban; ilyen állapotban a
ZX81 bármelyik pillanatban kiakad (a ROM a kijelző-láncot olvassa).

**1. gyökér - a D-FILE LÁNC vs. a rögzített 24x33 szerződés.** A ZX81
display fájlja változó hosszú sorok LÁNCA; a ROM (START $0401, CLS $0A2A,
a LOAD-név kiírás okozta alsó-képernyő scroll) bármikor átformálhatja. A
HAL, az építő és a csomagolt profil a FIX 24x33 (32 cella + 0x76
terminátor, 793 bájt, VARS közvetlenül utána) szerződést feltételezi.
Új rutin: `hal_display_repair()` (`zx81/hal_zx81.c`, teljesen inline
assembly-ben, mert a 2.5-ös sccz80 -O3 a C-változat pointer-aritmetikáját
elrontotta: row*33 KETSZER adódott hozzá): minden 24 sor terminátora
vissza, a ROM alsó képernyője (22-23. sor) üresítve + kurzora
parkettdva (üres alsó képernyő nem tud wrapolni/scrollolni!),
VARS=$80-jel + VARS/E_LINE/CH_ADD/DF_CC/DF_SZ újraékelve. Hívási pontok:
boot-belépés, boot-átadás LOAD "RTBASE16" ELŐTT (megelőző), app-belépés.
A 0-7. sorok tartalma (profil + ring) megőrzve.

**2. gyökér - off-by-2 a repair asm-ben (élő gépállapotban leleplezve).**
A 24 terminátor utáni HL = vend+2 (CH_ADD), így a `ld de,-66` a 22. sor
eleje helyett 2-vel arréb ért: a 66 bájtos törlés a VARS-jelig nyúlt,
kitörölte a 22-23. sor terminátorait ÉS a $80 jelet is. Élő gépállapotban
szimulált rongálás + repair-hívás tette láthatóvá (DF_CC=0x7DD9 vs
0x7DD7, VARS-jel=00). Fix: `ld de,-68`. Ugyanez javította a normál boot
utáni 22-23. sor-anomáliát is.

**3. gyökér - a ring-buffer átbújik a konzolba (a "scroll utáni hibás
D_FILE" tünet egyik gyökere).** Az `emit()` '\n' padding-ciklusa
`ring_pos++`-t csinált `% RING_CELLS` NÉLKÜL: pár sor után
`i = RING_BASE + ring_pos` > 255, az `i/32` már 8, 9, 10... sort adott -
a ring a konzolsorokba írt. Fix: wrap a padding-ciklusban is
(`zx81/app16.c`).

**4. gyökér - regiszter-clobber a long osztásban (a szöveg-törlés
mechanizmusa).** A `hal_scratch_put/get/char` `(int)(i/32))[i%32]`
formája long osztás/modulo library-hívásokat generál
(l_divu_32_32x16, l_long_mod); a 2.5-ös sccz80 -O3 ezek alatt elviszi a
`v` / az eredmény regiszterét -> 0x00 (esetleg 0x20) íródik a cellába:
a konzol szövere TUNT, a profilba '@' került. A szim frame-felbontású
D-FILE-figyelője mutatta meg (sorok nullázódása sorban 8->12, PC a
math/div könyvtárban). Fix: int-re vett shift/mask (nincs hívás) +
határ-védelem (i>255 -> return).

**Szim-igazolás (GLM_v066H_RT16_TOPICS.t81, motor 13012 B, boot 5140 B,
modell @0x73A4):**
- élő repair-teszt: 2 frame után ZÖLD, mesterséges rongálás (terminátor-
  csúsztatás + szemét + DF_CC/VARS-jel) után a repair MINDENT visszaállít
  (24/24 terminátor, VARS-jel=$80, DF_CC=0x7DD7, DF_SZ=2) - ZÖLD,
- boot: `tinyllm v0.6.6` -> `udv! /help` -> `you> ` (garbage nélkül),
- `rt_model_load` betölt (a charset-0x0D/0x0A egyenértékűséggel),
- "hi" bemenetre VALASZT generál (emit-hívások, 32 bites mul/div loopokkal
  - a generálás ténylegesen lefut), nincs crash, nincs wild PC,
- D-FILE-figyelő: a javítás ELŐTT sorban törölt sort 8->12 (2.9M-6.0M
  T-állapot közt), a javítás UTÁN ZÉRÓ indokolatlan törlés 8M T-állapoton át,
- végső gépállapot: D=0x7B00, V=0x7E19, DF_CC=0x7DD7, DF_SZ=2, tiszta SP,
  a gép a váró-ciklusban iddogál.

**Kasszetta:** GLM_v066H_RT16_TOPICS.t81 (16 blokk, verify OK, modell
@0x73A4). build_all.sh 13/13 lépés. v066build.py assert-ek: 13012 B
motor, 5140 B boot elfogadva.

**Maradt a valódi gépre:** a teljes kazetta-lánc (shell -> boot ->
RTBASE16) és a /topic blokk-átmenet kézi tesztje; a page_show (a ring
oldal a konzol 8-12. soraira újrarajzolva) viselkedés megerősítése.
## v066I - A FEHER KEPERNYO + HALOTT-N GYOKERE (ket hiba, szimban bizonyitva)

**A valosi gepi tunet:** "megjelenik a fokep (Ujra itt vagyok...), majd feher
lesz minden, gombnyomasra egy pillanatra bevillan a kep; az N betu (a kell-e
segitseg kerdes) nem csinal semmit." Ez a klasszikus ZX81 FAST-mod csapda
($0207 NO-SLOW aga: RES 6,(CDFLAG) = feher kepernyo, kulcsra villano fagyott
kep) - es mogotte meg egy masodik, fuggetlen hiba: a betuk eldobasa.

**1. gyoker - A'-szinkron-eheztetes (feher kepernyo):** a 2.5-os z88dk clib
getk()-ja MINDEN hivasnal meghivja a crt0 restore81-et, ami A'-be (a ZX81
NMI kijelzo-szinkronszamlaloja, $0066: EX AF,AF'; INC A; a tanc csak
A'=$FF->$00 atfordulaskor fut) visszairja az USR-belepesi erteket (a1save).
A kapu-ciklus (hal_getchar szoros hurok) iteracioja ~1000-1500 T-allapot =
~5-7 NMI (LINE_T=208T), igy A' sosem eri el a $FF-et -> a $0066-os tanc sosem
fut -> nincs kepgeneralas -> FEHER KEPERNYO. A $0207-es SLOW/FAST sync (a
crt0 CALL $F2B-je) kozben OUT(FD),regi-A'-t ir: bit7-tol fuggoen NO-SLOW
(REs 6 = FAST) aga fut - a t81build16.py kommentje mar dokumentalta ezt a
tunetet ("blank screen, one flash per keypress"). A bevalt v064 getchar
portos ASM volt, sosem nyult A'-hoz.

**2. gyoker - ASCII dupla-mapping (a halott N):** a clib getk a zx81toasc-cal
ASCII-t ad vissza (a ZX81-kod 0x32 eseten pl. ASCII 'n' = 0x6E), a mi
zx81_ascii()-unk viszont NYERS ZX81-kodot var (k>63 -> -1) -> minden
betubillentyu eldobva, az N is. A szim-harness stubja nyers kodokat adott,
ezert ez a simben sosem latszott.

**A fix (hal_zx81.c):** uj getk_raw() inline-ASM: a clib getk ROM-hivasait
ismetli ($02BB KEY-SCAN + $07BD DECODE, B=H/C=L/D=C+1 konvencio) restore81
ES zx81toasc NELKUL, es a NYERS ZX81-kodot adja vissza (ld l,(hl) a DECODE
tablacimenek bajtjarol - ugyanaz a bajt, amit a zx81toasc is olvas). A
konvencio a ROM SAJAT input-olvasoja ($0FA1: CD BB 02 44 4D 51 14 C4 BD 07)
bajt-azonos masa, tehat valodi-gep-bizonyitott. A clib getk/zx81toasc
kiesett a linkbol: motor 13012 -> 12859 B, boot 5140 -> 4987 B.

**Szim-igazolas (NMI-harness, /tmp/dfwork/bootnmi3.py):**
- v066H (BUG): tancok osszesen 8, a kapu-ciklusban MEGFAGYNAK, A' pinned
  $C0-$C5 kozott, a DATUM: EV? sosem jelenik meg - pontosan a user tunete,
- v066I (FIX): tancok folyamatosan futnak (45 frame alatt 41), A' szabadon
  wrapol ($83,$B7,$EC,$21,$55,$8A,$BE,$F3), a kep MARAD (logo 11-15. sor,
  RETRO-TINYLLM 16K V0.6.6, banner, UJRA ITT VAGYOK / UTMUTATO KELL? (I/N)),
  es a (7,3) pozicion lenyomott N-t a kapu MEGESZI: megjelenik a DATUM: EV?
  a 20. sorban.
- A DECODE-tabla + zx81_ascii lanc kulon igazolva: nyers 0x33 -> 'n'.

**romsim ket hibaja javitva (eszkozok/romsim.py, op_ed):**
(1) az ED-blokk IN/OUT megkulonboztetese hibas volt: a regi kod bit3-mal
kulonboztetett, de az ED-prefixed blokkban a valo kulcs a low-3 bit
(IN r,(C) = 0x40+r*8, mod 8 = 0; OUT r,(C) = 0x41+r*8, mod 8 = 1) - igy az
ED 78 = IN A,(C) (pontosan amit a KEY-SCAN hasznal!) OUT-kent kezelese
tortent, a port soha nem olvasott = a regota dokumentalt
"billentyumatrix-press() romsim-hianyossag" gyokere;
(2) az IN r,(C) a teljes F-et felulirta, letorolve a CY zaszlot (a valodi
Z80-on az IN nem erinti a CY-t) - a KEY-SCAN RLC B ciklusvalasztasa emiatt
1-2 sor utan kilepett.
A javitas utan a sim press()-e eloszor mukodott vegig a valodi ROM
keyboard utjan (KEY-SCAN -> DECODE -> nyers kod).

**Kasszetta:** GLM_v066I_RT16_TOPICS.t81 (16 blokk, 243868 B, verify OK,
modell @0x730B). build_all.sh 14/14 lepes. v066build.py assert-ek: 12859 B
motor, 4987 B boot + v066I mod.

**Maradt a valodi gepre:** teljes lanc (power-cycle + kazetta + N-visszaszamlalas);
a kepnek MARADNIA kell a kapu-ciklusban, es az N-re folytatnod kell a
Datum: ev? kerdessel.
