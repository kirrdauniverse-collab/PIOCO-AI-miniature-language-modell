# GLM státusz — mesterprompt-megfelelés térképe

Ez a dokumentum a `MASTERPROMPT.md` 11 kötelező elvárását és a gazda
javaslatait rendeli a mostani kódhoz. Minden sor: hol van a megoldás,
és mennyire kész.

| # | Elvárás | Állapot | Hol / jegyzet |
| --- | --- | --- | --- |
| 1 | Valódi generálás, gondolkodási fázis | ✅ | tokenizálás → szándék → tudáslekérdezés → választerv → generálás; `engine/rt_engine.c`, `engine/rt_chat.c`; a gondolkodási blokk és a hőmérséklet a `docs/fazis-2-terveles.md`-ben van leírva |
| 2 | Többlépcsős `.T81`, tartós profil-memória | ✅ | 15 blokk; profil → `RTBOOT01` REM-tömb (`zx81/16k/`), a védett 48 bájtos tail az 1. BASIC-sorban utazik → a későbbi sávok nem írják felül (l. `t81build16.py`, `T81_FORMAT.md`) |
| 3 | Memória-arányok (motor/szótár/history/tudás) | ✅ | 16K-os eloszlás a `t81build16.py` fejléc-dokumentációjában: motor 13,5 KB, modell 1,97 KB (base), témakazetta 1,03 KB, a scrollback a RAMTOP alatt |
| 4 | D_FILE munkaterület, 0x76-tiltás | ✅ | D-file-ban él a csomagolt állapot (sorok 0–2), a motor kódja a REM-ben; építő-kapuk: `epites.py` (0x76-számolás), `t81build16.py` (a REM-torzs 0x76-mentes) |
| 5 | 1 bit / tulajdonság | ✅ | profil- és eseménybitek a csomagolt állapotsorokban (profil + 10 emlék-event), l. `bootstrap question → D-file state`; kezelés: `engine/rt_memory.c` |
| 6 | Tömörítés + 50–150 B tartalék | ✅ | 4-bites súlyok dalban, tömörített korpusz-sávok; a kazetta-blokkok pad-térrel épülnek (`t81build16.py`) |
| 7 | Tokenizáló (1–2 KB keret) | ✅ | `eszkozok/tokengen.py` (generálás), `engine/rt_charset.c` (kódolás), a szótár a modellblobban |
| 8 | Kazettás tudáscsomagok + tréning | ✅ | 13 téma (RT-TUDOM…RT-VERSE), tréning: `training/train.py`, `training/pack.py`, korpusz: `training/data16/topics/*.txt` |
| 9 | Memória-mentés kazettára, elavulás-kezelés | ✅ | `SHIFT+S` → a ROM SAVE-je újraírja az `RT-BASE16` blokkot, a tartós adat az 1. sor REM-jében vándorol; elavulás: esemény-dátumbélyeg + `engine/rt_memory.c` |
| 10 | Turbo/fast tape (fejlesztés alatt kikapcsolva) | 🟡 | tervezett modul, kapcsolóval; ma gyári szalagsebesség fut (emulátor-kompatibilitás) |
| 11 | Dizájn, vezérlés, INPUT | ✅ részlegesen | bejelentkező kép + inverz fejlécek + `you>` prompt működik; a SHIFT-vezérlők egy része a 2. fázisban leírt, még nincs hozzá mind futáspélda |

## Gazda-javaslatok (a korábbi beszélgetésekből) — megoldási helyek

| Javaslat | Állapot |
| --- | --- |
| Felfelé futó fekete csíkok → érvénytelen D_FILE-adat | javítva: a 0x4009-es képformátum, a `DF_SZ=2`, a `D_FILE` +1-es címzése és a CDFLAG=0x40 a `t81build16.py`-ben; l. `docs/T81_FORMAT.md` |
| Múlt idők, többes alakok, szám-értelmezés | részkész; a tokenizáló utótag-tokenekkel (`eszkozok/tokengen.py`) kezdi; a teljes ige-morfológia a 4. fázisban |
| HAHA / WOW / NOOO / :) :) :O hangulatjelek | a beszélgetés-adatréteg felismeri (hangulat-smiley tábla) |
| "Tudsz másik nyelven?" | angol a működő nyelv (a mesterprompt döntése); a válasz a rugalmas generálásból jön |
| Ki kell készített / kicsoda | profil-válaszok a szándéktáblában ("GLM segítseggel készitett Safar Sandor", "Magyarországon élő autobuszvezető, amatőr író és csillagász", e-mail @ helyett inverz-0: `SAFIZX810GMAIL.COM`) |
| Obszcén / kocsmanyelv tükrözés | a szándéktábla obszcén-móda (`mirror` válaszstratégia), l. fejlesztési napló |
| Szó-elválasztások, elgépelések | rugalmas token-egyezés (nem IF/THEN); a fuzzy illesztés a tokenizerben |
| Ismeretlen szó mondatkörnyezetből | echo-tanulás: az új szó a beszélgetésből visszahozható, szótár-frissítés nélkül |
| DO/DOES/DO NOT alakok | nyelvtani edzés a 4. fázisban (korpusz-bővítés) |
| "MIT TENNÉL, ha ember lehetnél?" / "milyen nap van ma?" | nem konzerv válasz: a day-of-week a dátum-profilból számolható (óramodul + naptár-rutin tervezve); a hipotetikus kérdés a szándéktábla + szabad generálás kombinációja |
| Szólások / konzerv válasz-slotok | 7 konzerv slot a 18 bejegyzésű szándéktábla mellett — memória- és token-spórolásra, ahogy javasoltad |
| RAMTOP-átállítás + felső-memória tartószóna (adatok, szótár, tudás, esetleg a képernyő) | 🟢 v065: az `RTLOAD01` BASIC shell betöltő készen (bejelentkezőkép + magyarázat + ENTER → `LOAD "RTBASE16"`; `zx81/16k/GLM_v065_RT16_TOPICS.t81`); a valódi védett zóna (RAMTOP=0x7F00, motor-indító `LD SP` + 0x4026-írás) a v066 z88dk-körben — l. `docs/fazis-3-ramtop.md` |

## v066 allapot (friss)

- A valasz-hiany ket gyokere megtalalva: (1) max_new=0 (app16.c nem
  hivta meg az rt_chat_init-et) -> forrasban javitva; (2) a szallitott
  binaris generalo kodja serult (matmul veremszivargas, SP-nyomkovetes +
  kulonbozo referencia-emulator igazolas) -> a motor UJRAEPITVE
  z88dk 2.5-tel, a Z80 harness mar VALASZT general (n=72, tiszta HALT).
- Uj kasszeta: zx81/16k/GLM_v066_RT16_TOPICS.t81 (16 blokk, verify OK).
  Epites: tools/v066build.py; teljes lanc: bash build_all.sh (6 lepes zold).
- **Valódi gépi teszt (felhasználó):** a v066 kazetta betölt, de a boot
  logójának csak az ELSO sora jelenik meg, aztán a gép lefagy.
  A romsim-ösvény LEZÁRVA: a RUN-gépelés a bizonyítottan működő
  `pioco-0.6.p` kontrollal is elhal, és a SLOW-hívás ($0F2B) a szimban a
  régi (valódi gépen bevált) crt0-val sem tér vissza → szimulátor-
  műtermék, nem bináris-hiba (l. FEJLESZTESI-NAPLO).
- **Izoláló kazetták kész (7/7 build lépés):**
  `GLM_v066A_RT16_TOPICS.t81` = ÚJ motor + RÉGI (v0.6.4-es, valódi gépen
  bevált) boot → ha ez megy, a hibás a z88dk 2.5 boot-újrafordítás, és a
  felhasználónak azonnal válaszoló v066-ja lesz;
  `GLM_v066o_RT16_TOPICS.t81` = ÚJ motor + régi-crt0 boot (tartalék).
- Kovetkezo: a v066A valódi gépi tesztje; ha jó → fazis-3 (RAMTOP + LD SP).
- **v066B (legfrissebb, tesztes):** a boot felmentve (RTBOOT1M bajt-azonos a
  mukodo v065.4-essel, 0 eltérés 15897 bajton) -> UJ kasszeta BOOT NELKUL:
  a shell INPUT C helyett PAUSE 0 (barmely billentyu tovabblep) es egyenesen
  LOAD "RTBASE16"; 15 blokk, verify OK,
  md5 518c1dc953edd105838b0b37dbc22811. Ha valasol -> a boot/logo/kornyezet
  volt a bunoS; ha nem -> az UJ motor 2.5-os crt0/altint indulasa a gyanus
  (kovetkezo lepes: -O1 ujraforditas -> v066C). Teszt elott KOTELEZO a
  power-cycle (kikapcs-bekapcs).
- PAUSE token javitas: PAUSE = 0xF2 (a 0xF1 a LET!) - ROM tabla + Wikipedia
  igazolassal; a shell PAUSE 0 bajtsora: F2 7E 00 00 00 00 00.
- Kovetkezo: a v066B valosi gepi tesztje; ha jo -> fazis-3 (RAMTOP + LD SP).

## v066C allapot (a feher-kep hiba ket oka javitva)

1. **PAUSE 0 szamjegy-hiba:** a v066B shell `F2 7E ...` sora hianyos volt -
   a '0' szamjegy-bajt (0x1C) kotelezo (SCANNING csak szamjegyre indul el;
   meztelen 0x7E -> REPORT C). Javítva: `F2 1C 7E 00 00 00 00 00`.
2. **Feher kep fo oka - az IX mergelse:** az ujraepitett motor main()-je
   `ld ix,$4000`-et csinalt (es nem hivta az ALTINT_ON-t), igy a SLOW
   gepen az elso NMI a `JP (IX)` miatt a sysvar-teruletre ugrott ->
   osszeomlas FAST-ban -> orok feher kep. A bevalt v0.5.x motor `CALL
   $7A40`-tal kezdte a main()-t (minden v064 blokkban 1 elofordulas;
   az uj buildben 0 volt!) - visszaallitva (IX=$7AC9).
3. Uj motor: 13206 B (CALL $7A40 a main elejen), harness zold
   (n=72, SP=$7E78, ~19.7M lepes - a lepes-plafon 5M->60M).
4. Uj kasszeta: `zx81/16k/GLM_v066C_RT16_TOPICS.t81` (15 blokk, verify OK,
   md5 351083bbc9388c75a4fc255384108ba2), boot nelkuli lanc, javitott
   PAUSE 0-val. build_all 9/9 zold (utolso lepes a harness).
5. Teszt: power-cycle; a PAUSE/LOAD alatti feher kep ELVARHATO (~1.5-2 perc);
   utana "you>" prompt es valasz.

## v066D allapot

- v066C valos gepen: kerdesek + modulbetoltes OK (az IX-fix hatos!), de
  utana garas prompt, billentyure kepernyo-uszas es ket fekete fuggoleges
  csik -> a 2.5-os crt0 sajat altintja (0x4157) + blob-kettos install
  karenciaja.
- v066D: a motor UJRAEPITVE a REGI (1.8-as, valos HW-n bevalt) crt0-val
  (org 16514, startup=1 SLOW, nincs sajat altint) + a main() eleji
  CALL $7A40 megtartva. 12648 B; harness zold (n=72, SP=$7E78).
- UJ kasszeta: GLM_v066D_RT16_TOPICS.t81 (15 blokk OK, shell "PICO AI
  V066D IS LOADING", javitott PAUSE 0). build_all 10/10 zold.

## v066E allapot

- v066D (regi crt0) valos gepen: "semmi se valtozott" -> a crt0-gyanu lezarva.
- A meghatarozo kulonbseg: a bevalt v065.4-es lancban a BOOT (RTBOOT1M)
  installalta a kijelzo-blobot (CALL $7A40 a boot16_v064.bin-ben,
  bajtszinten igazolva) es a boot kerdezett. A boot nelkuli lancokban ez hianyzik.
- v066E = a bevalt lanc pontos visszallitasa (shell PAUSE 0 -> RTBOOT1M
  bajt-azonos a v065.4-essel) + a JAVITOTT motor 14 blokkja. 16 blokk,
  verify OK. build_all 11/11 zold.

## v066F allapot - A GYOKER MEGTALALVA, JAVITVA

- A feher-kep crash gyokere: a 2.5-os zcc -startup=2-vel a regi crt0
  IF-gardjai FALSE-t adtak -> a binarisbol KIKERULT a belépési `call $F2B`
  (SLOW) ES az AF' mentese/visszatoltese (save81/restore81). A ZX81 NMI
  szinkronszamlaloja az A'-ben el ($0066; a tanc $02A0-nal irja, csak
  A'=$FF-nel fut) - a bevalt build minden getk()-nal visszapinnli
  (a getk minden hivasnal restore81-et hiv!), a mienk nem hagyta.
  Ez magyarazza a frame-slip-et ("felso sor kiuszik balra") es a PC=0
  feher kepet egyarant, minden modulbetoltesi ciklusban.
- Az IX/IY-szm lezarva: a 2.5-os zx81-cele alapbol -mz80_ixiy fordit,
  a forras ld ix,16384-e FD 21 00 40 (LD IY,$4000) lesz - UGYANAZ, mint
  a bevalt binarisban. A kiszallitott $7117 = 1.8-as heap-free, nem kell.
- v066F = a bevalt crt0-forma pontos masa (v066f_crt0.asm: feltetel
  nelkuli SLOW-belépés + AF'-par), motor 12662 B, harness zold (n=72).
- UJ kasszeta: GLM_v066F_RT16_TOPICS.t81 (16 blokk OK; bevalt lanc:
  RTLOAD01 PAUSE 0 -> RTBOOT1M bajt-azonos -> 14 motorblokk). build_all
  12/12 zold.
- B-terv (elokeszitve): a kiszallitott 13542 B motor $63D3-as SP-leakjenek
  bajt-patchje, ha a valos gep ujra fagyna.

## v066G allapot (a legfrissebb - SZIMBEN VALASZOL)

- **A "nem valaszol" gyokere megtalalva (adathiba):** a models16_v05
  blobok charset[0] bajtja 0x0D ('\r'), a tanitas '\n' (0x0A)
  szemantikaju -> rt_model_load -6-tal elutasitotta a modellt ->
  ures modell -> 0 emit -> azonnali "you>". Javitas: a 0. pozicioban
  '\n' es '\r' egyenerteku (engine/rt_model.c).
- **A "grafikus karakter / kerdojel" boot-tunet javitva:** recall_print
  EW-tikus-vedelem + state_default uname-szokozok (zx81/app16.c).
- **romsim.py Z80 OR/XOR/AND Z-flag hiba javitva** - ez hozta a hamis
  -6-ot a szimben (a "2.5-os sccz80 fehreforditasa" gyanu teves volt).
- **Uj kasszeta: zx81/16k/GLM_v066G_RT16_TOPICS.t81** (16 blokk, verify
  OK, V066G verzioszoveg, motor 12778 B, modell-blob @0x72BA).
- **Szim-eredmeny:** boot tiszta ("tinyllm v0.6.6" + "udv! /help"),
  rt_model_load = 0, **115 emit / 3 generalt valasz**, prompt vissza -
  nincs feher kep, nincs fagyas.
- **Kovetkezo: valosi gepi teszt** (power-cycle, Load "" RUN, barmely
  billentyu a PAUSE 0 kapun); ha jo -> fazis-3 (RAMTOP + LD SP).

## v066H allapot (friss)

- A "felbevagott inverz K" / D-FILE-tulcsordulas GYOKERE javitva
  (4 hiba, mind szimmel igazolva, l. FEJLESZTESI-NAPLO v066H):
  (1) hal_display_repair() - a ROM barmilyen kepernyo-atformalasa utan
  visszaallitja a fix 24x33 D-FILE szerzodest (terminatorok, ures alsó
  kepernyo, VARS/E_LINE/CH_ADD/DF_CC/DF_SZ) - hivas boot-belepeskor,
  boot-atadas ELott es app-belepeskor; (2) a repair asm off-by-2 (-66
  helyett -68), elonepesen a 22-23. sort es a VARS-jelet torolta;
  (3) az emit() ring_pos wrap-hibaja (a ring atbujt a konzolsorokba);
  (4) a hal_scratch_put/get/char long-div regiszter-clobberje (0x00
  irdott a cellaba = a konzol szovege tunt).
- Uj kasszeta: zx81/16k/GLM_v066H_RT16_TOPICS.t81 (16 blokk, verify OK).
- Szim: boot tiszta, modell betolt, "hi"-ra valasz, ZERO kepernyo-romlas,
  stabil sysvarok, tiszta SP. Epites: bash build_all.sh (13 lepes zold).
- Kovetkezo: valosi gepi teszt (power-cycle + teljes lanc).

## v066I allapot (friss)

- A "feher kepernyo + gombra villano kep + halott N" GYOKERE javitva
  (ket fuggetlen hiba, mind szimmel igazolva, l. FEJLESZTESI-NAPLO v066I):
  (1) A'-szinkron-eheztetes: a 2.5-os clib getk minden hivasnal meghivja a
  crt0 restore81-et, ami A'-t (NMI szinkronszamlalo) visszapinnli az
  USR-belepesi ertekre -> a $0066-os tanc sosem fut -> feher kepernyo
  (a $0207 NO-SLOW aga FAST-ba kapcsolt);
  (2) ASCII dupla-mapping: a clib getk ASCII-t ad, a zx81_ascii nyers
  ZX81-kodot var -> minden betu -1, eldobva.
- Fix: getk_raw() inline-ASM a hal_zx81.c-ben - a ROM SAJAT input-olvaso
  konvencioja ($0FA1: $02BB KEY-SCAN + $07BD DECODE, B=H/C/L/D=C+1)
  restore81 es zx81toasc NELKUL, nyers kod visszateressel. A clib getk
  kiesett a linkbol: motor 12859 B, boot 4987 B.
- romsim ket hibaja javitva (op_ed): ED 78 = IN A,(C) OUT-kent kezelese
  (a "press() romsim-hianyossag" gyokere) + IN a CY zaszlo letorlese.
- Szim: BUG (v066H) tancok 8-nal fagynak, A' pinned, N sosem dolgozodik fel;
  FIX (v066I) tancok folyamatosak, kep marad, N -> "DATUM: EV?" megjelenik.
- Uj kasszetta: zx81/16k/GLM_v066I_RT16_TOPICS.t81 (16 blokk, verify OK).
- Kovetkezo: valosi gepi teszt (power-cycle + teljes lanc, az N billentyu
  tesztelese a kapu-kerdesnel).
