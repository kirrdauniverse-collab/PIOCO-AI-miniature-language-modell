/* hal_zx81.c - Sinclair ZX81 16K HAL (z88dk 1.8, no stdio chain).
 *
 * 16K edition (v0.4): the engine, ONE class-E model blob and the
 * display file share a single 16K pack (see docs/T81_FORMAT.md):
 *
 *   0x4009   system variables (D_FILE=0x7B00, VARS=0x7E19, 16K RAMTOP)
 *   0x407D   line 1: 1 REM <engine code from 0x4082 = 16514>
 *   line 2   2 RAND USR VAL "16514"
 *   0x6900   model blob (RT_MODEL_BUF_ADDR, injected by t81build16.py)
 *   0x7B00   D-file (ABOVE every image end - topic loads keep it)
 *              rows 0-7  work area / scratch tier (256 x 6 bit cells)
 *                         row 0/1: live context window
 *                         rows 6-7: packed session state
 *              rows 8-23 chat console (own cursor + scroll)
 *   0x7E19   VARS 0x80 marker; stack at the 16K top ($7FFC)
 *
 * The crt0 boots SLOW (display on, FRAMES ticking - see zx81rt_crt0.asm);
 * getk() polls the ROM keyboard scan so typing works while the program
 * runs. No printf anywhere: the text layer writes glyphs straight into
 * the D-file, so the ROM's scroll can never touch our rows 0-7.
 */
#include <stdio.h>   /* getk() lives here in z88dk 1.8 (not in zx81.h!) */
#include <zx81.h>
#include "rt_hal.h"

/* --- console: ZX81 char codes in, ASCII out ---
 * Table-driven on purpose: sccz80 1.8 turns a switch into a long
 * compare chain (~550 bytes for these two maps); the tables cost 160
 * bytes of image data. The input table is the exact inverse of the
 * output table below (the v0.3 input switch had drifted from it:
 * e.g. key 0x05 rendered as '?' but decoded as '('). ZX81 letters are
 * uppercase glyphs; the chat folds them to lowercase. */
static const signed char ZX81_TO_ASCII[64] = {
    /* v0.5: the exact inverse of the corrected ASCII_TO_ZX81 table
     * below - every code from the ROM K-UNSHIFT/K-SHIFT tables
     * ($007E/$00A5). The v0.3-era table had drifted badly: no comma,
     * no slash, no period, '$' sat at 0x10. Keys 0x01-0x0A are the
     * graphics codes (no ASCII), 0x0C is the pound glyph. */
    /* 0x00 */ ' ',  -1,   -1,   -1,   -1,   -1,   -1,   -1,
    /* 0x08 */ -1,   -1,   -1,   '"',  -1,   '$',  ':',  '?',
    /* 0x10 */ '(',  ')',  '>',  '<',  '=',  '+',  '-',  '*',
    /* 0x18 */ '/',  ';',  ',',  '.',  '0', '1', '2', '3',
    /* 0x20 */ '4', '5', '6', '7', '8', '9', 'a', 'b',
    /* 0x28 */ 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j',
    /* 0x30 */ 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r',
    /* 0x38 */ 's', 't', 'u', 'v', 'w', 'x', 'y', 'z',
};

static const rt_u8 ASCII_TO_ZX81[96] = {
    /* v0.4.5: the punctuation codes were systematically wrong ('-'
     * printed as the pound-sign glyph $0C - the "strange B" the user
     * saw in "no model - bad cassette", '>' as a graphic). Every code
     * now comes from the ROM's own keyboard tables, K-UNSHIFT at $007E
     * and K-SHIFT at $00A5: '('=$10 ')'=$11 '*'=$17 '+'=$15 ','=$1A
     * '-'=$16 '.'=$1B '/'=$18 ':'=$0E ';'=$19 '<'=$13 '='=$14 '>'=$12
     * '?'=$0F '$'=$0D; digits $1C+$v; letters $26+$v. */
    /* 0x20 ' ' */ 0x00, 0x00, 0x0B, 0x00, 0x0D, 0x00, 0x00, 0x00,
    /* 0x28 '(' */ 0x10, 0x11, 0x17, 0x15, 0x1A, 0x16, 0x1B, 0x18,
    /* 0x30 '0' */ 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x21, 0x22, 0x23,
    /* 0x38 '8' */ 0x24, 0x25, 0x0E, 0x19, 0x13, 0x14, 0x12, 0x0F,
    /* 0x40 '@' */ 0x00, 0x26, 0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2C,
    /* 0x48 'H' */ 0x2D, 0x2E, 0x2F, 0x30, 0x31, 0x32, 0x33, 0x34,
    /* 0x50 'P' */ 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C,
    /* 0x58 'X' */ 0x3D, 0x3E, 0x3F, 0x00, 0x00, 0x00, 0x00, 0x00,
    /* 0x60 '`' */ 0x00, 0x26, 0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2C,
    /* 0x68 'h' */ 0x2D, 0x2E, 0x2F, 0x30, 0x31, 0x32, 0x33, 0x34,
    /* 0x70 'p' */ 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C,
    /* 0x78 'x' */ 0x3D, 0x3E, 0x3F, 0x00, 0x00, 0x00, 0x00, 0x00,
};

static int zx81_ascii(int k)
{
    if (k == 0x76)
        return '\n'; /* NEWLINE key */
    /* v0.5: the shifted command keys fold to app-level codes so the
     * REPL can implement the temperature/reasoning/scroll keys:
     * SHIFT+1..4 -> 0x11..0x14, SHIFT+5/0 (arrows) -> 0x1E/0x1F,
     * SHIFT+2 (RUBOUT) -> 0x12 = backspace-marker for the app. */
    if (k == 0x70)
        return 0x1E;
    if (k == 0x71)
        return 0x1F;
    if (k == 0x73)
        return 0x14;
    if (k == 0x74)
        return 0x13;
    if (k == 0x75)
        return 0x11;
    if (k == 0x77)
        return 0x12;
    if (k < 0 || k > 63)
        return -1;
    return ZX81_TO_ASCII[k];
}

/* v066I: a 2.5-os clib getk()-ja minden hivasnal meghivja a crt0
 * restore81-et, ami A'-be (a ZX81 NMI kijelzo-szinkronszamlaloja,
 * $0066: EX AF,AF'; INC A; a tanc csak A'=$FF-kor fut) visszairja
 * az USR-belepesi erteket. A szoros input-ciklusban az iteracionkenti
 * ~5-7 NMI (LINE_T=208T) nem eleg, hogy A' elerje a $FF-et -> a tanc
 * sosem fut -> FEHER KEPERNYO (es a $0207 NO-SLOW aga FAST-ba kapcsolt:
 * "blank screen, one flash per keypress"). Raadasul a clib getk a
 * zx81toasc-cal ASCII-t ad vissza, a zx81_ascii viszont nyers ZX81-kodot
 * var (k>63 -> -1) -> minden betubillentyu eldobva, az N is. A bevalt
 * v064 getchar portos ASM volt, sosem nyult A'-hoz. Ez a raw-olvaso a
 * clib getk ROM-hivasait ismetli ($02BB KEY-SCAN + $07BD DECODE)
 * restore81 es zx81toasc NELKUL, es a nyers ZX81-kodot adja vissza
 * (HL = (HL) a decode tablafeliratorol). IY=$4000 garancialt (a $7A40
 * blob allitja; a DECODE (IY+1)-et hasznalja). */
static int getk_raw(void)
{
#asm
    call   $02BB          ; KEY-SCAN: HL = matrix-maszk (display-semleges)
    ld     b,h
    ld     c,l
    ld     d,c
    inc    d
    call   nz,$07BD       ; DECODE: siker -> HL a kod-bajtra mutat, C=1
    jr     nc,nokey_raw
    ld     l,(hl)         ; a nyers ZX81-kod
    ld     h,0
    ret
nokey_raw:
    ld     hl,0
    ret
#endasm
}

int hal_getchar(void)
{
    int k = getk_raw();
    return k ? zx81_ascii(k) : -1;
}

int hal_kbhit(void)
{
    return getk_raw() != 0;
}

/* --- text area rows 8-23; rows 0-7 belong to the scratch tier ---
 * Direct D-file output with own cursor and scroll: the ROM would scroll
 * all 24 lines and scramble the stored cells. Only real single-cell
 * glyph codes are written (0x00-0x3F); keyword/control codes and the
 * 0x76 (HALT) line terminator never appear. */
#define ZX81_TEXT_TOP 8
#define ZX81_TEXT_BOT 21  /* rows 22-23 = the ROM's lower screen (DF_SZ=2):
                              never written by us, the ROM owns them */

static int zx81_row = ZX81_TEXT_TOP;
static int zx81_col = 0;

static rt_u8 *zx81_dfile(void)
{
    /* D_FILE system variable at 16396 (0x400C) - the REAL ZX81 map,
     * confirmed byte-exact against the z88dk appmake .P reference
     * (MEM=0x405D sits at 0x401F only with base 0x4009), against the
     * original ARTILLER.P (D_FILE at header word 3 = 0x4A12, exactly
     * where its 96-line chain ends), and against the user's memory
     * dump. 0x400A is E_PPC; reading it made every poke land in ROM. */
    unsigned d = *(unsigned *)0x400C;
    return (rt_u8 *)d;
}

/* v0.6.6H FIX #3 (a "félbevágott inverz K" GYÖKERE): a 2.5-ös sccz80
 * (O2-n és O3-on ugyanúgy) a "row * 33" szorzás UTÁN egy fölösleges
 * ADD HL,HL-t generál (a szorzó-segéd után: CALL muls; ADD HL,HL;
 * POP DE; ADD HL,DE) -> minden sormutató a DUPLA sorszámra mutatott:
 * a logó a 22. sorba íródott, a chat-glyphok a VARS-on túlra (0x7E19+)
 * mentek - pont a képernyő aljának sérülése, amit a user látott. A
 * v066G motorban ugyanez a hibás kódsorozat van (a szim akkor a
 * tartalom-mezőket figyelte, a címezést nem). Megoldás: előre
 * kiszámolt offset-tábla - nulla szorzás, nulla kódgenerálási kockázat. */
static const unsigned ROW_OFF[24] = {
        0U,   33U,   66U,   99U,  132U,  165U,  198U,  231U,
      264U,  297U,  330U,  363U,  396U,  429U,  462U,  495U,
      528U,  561U,  594U,  627U,  660U,  693U,  726U,  759U
};

static rt_u8 *zx81_line(int row)
{
    /* D_FILE points at the display file's LEADING 0x76 newline byte;
     * the first cell of row 0 is D_FILE+1 (= DF_CC right after CLS),
     * then 32 cells + 0x76 terminator per row. Without the +1 every
     * write lands one byte left and eats the previous row's 0x76. */
    unsigned r = (unsigned)row;

    if (r > 23)
        r = 23;                       /* defenzív: soha a táblán túlra */
    return (rt_u8 *)((unsigned)zx81_dfile() + 1U + ROW_OFF[r]);
}

/* ZX81 glyph code for an ASCII char (unknown -> space). Letters and
 * digits map through the table above; 0x20-0x7F only, anything else is
 * a space. */
static rt_u8 zx81_code(int c)
{
    if (c < 0x20 || c > 0x7F)
        return 0x00;
    return ASCII_TO_ZX81[c - 0x20];
}

static void zx81_scr_scroll(void)
{
    int row, col;
    for (row = ZX81_TEXT_TOP; row < ZX81_TEXT_BOT; row++) {
        rt_u8 *dst = zx81_line(row);
        rt_u8 *src = zx81_line(row + 1);
        for (col = 0; col < 33; col++)
            dst[col] = src[col]; /* cells + terminator together */
    }
    for (col = 0; col < 32; col++)
        zx81_line(ZX81_TEXT_BOT)[col] = 0x00; /* spaces; terminator stays */
}

/* v0.6.6H FIX: D-FILE structure guard - the root of the cut inverse-K
 * and the bottom-of-screen garbage.
 *
 * The ZX81 display file is a CHAIN of variable-length lines: the ROM
 * START ($0401) builds 25 one-byte lines ($76 only) and CLS ($0A2A)
 * rebuilds it whenever it feels like it. Our HAL, the builder and the
 * packed profile all assume the FIXED 24x33 contract (32 cells + 0x76
 * terminator per row, exactly 793 bytes, VARS right after). Any ROM
 * lower-screen activity between the tape blocks - the LOAD name print
 * wrapping, the scroll that inserts a line at the display tail -
 * reshapes the chain; after that our generator reads/writes past row
 * ends into VARS and the display generator runs off the end of the
 * file: inverted half-glyphs at the bottom rows (the user's "cut
 * inverse K"), sometimes a frozen machine.
 *
 * This routine puts the whole structure back into the contract:
 *   1. every one of the 24 rows gets its 0x76 terminator back
 *   2. the ROM lower screen (rows 22-23) is blanked and its cursor
 *      (DF_CC) parked at row 22 cell 0 - a blank lower screen cannot
 *      wrap or scroll, so a LOAD name print can never reshape the file
 *   3. VARS gets the 0x80 "no variables" marker exactly at the end of
 *      row 23, and VARS/E_LINE/CH_ADD are re-pinned to it
 *   4. DF_SZ=2 restated
 * Rows 0-7 (packed profile + ring) are PRESERVED - only terminators
 * are rewritten, never the 32 cells.
 *
 * Call at every block boundary: boot16 main() entry, boot16 right
 * before the hand-over to LOAD "RTBASE16" (the preventive one - the
 * clean lower screen is what keeps the profile alive across the block
 * swap), and app16 main() entry (defensive, after the tape load). */
void hal_display_repair(void)
{
    /* v0.6.6H FIX #2: a C-valtozatot a 2.5-os sccz80 -O3 ELRONTOTTA:
     * a zx81_line(konstans) pointer-aritmetikajabol a row*33 KETSZER
     * adodott hozza (DF_CC=0x80AD, VARS=0x8110 lettek a helyes
     * 0x7DD7/0x7E19 helyett - a szim iras-figyeloje leplezte le).
     * Ezert a teljes rutin inline assembly-ben, bajt-pontosan:
     *   HL = d+1; 24x: (HL+32)=$76, HL+=33 -> minden sor terminatora
     *   HL = vend (=0x7E19): $80 jel, VARS/E_LINE/CH_ADD
     *   HL = vend+2 (CH_ADD); HL -= 68 (22. sor eleje = vend-66 = $7DD7):
     *   DF_CC ide, 66 bajt torles,
     *   terminatorok vissza (32. es 65. bajtra), DF_SZ=2
     * Az 1. szamu fix (hivasi pontok: boot belepes, boot kezatadas,
     * app belepes) es a 0-7. sorok tartalmanak megovasa valtozatlan. */
#asm
    ld hl,($400C)        ; D_FILE
    ld a,h
    or l
    jr nz,have_d
    ld hl,$7B00          ; LOAD kozben nullazodott: a 16K szerzodes cime
    ld ($400C),hl
have_d:
    inc hl               ; HL = 0. sor elso cellaja
    ld c,24
term_loop:
    ld de,32
    add hl,de
    ld (hl),$76          ; a sor terminatora a helyere
    ld de,1
    add hl,de            ; kovetkezo sor eleje
    dec c
    jr nz,term_loop
                         ; HL = vend = d+1+24*33 = $7E19
    ld (hl),$80          ; VARS: nincs valtozo
    ld ($4010),hl        ; VARS
    inc hl
    ld ($4014),hl        ; E_LINE
    inc hl
    ld ($4016),hl        ; CH_ADD
    ld de,-68
    add hl,de            ; HL = 22. sor eleje: CH_ADD(vend+2)-68 = vend-66 = $7DD7
                         ; (az elozo ket inc hl miatt -68 kell, a -66 off-by-2
                         ; volt: a 66 bajtos torles a VARS-jelig nyult, kitortte
                         ; a 22-23. sor terminatorait es a $80 jelet is!)
    ld ($400E),hl        ; DF_CC: a ROM also kepernyo-kurzora parkelve
    ld b,66
clr_loop:
    ld (hl),$00
    inc hl
    djnz clr_loop        ; a 22-23. sor 64 cellaja + 2 terminatora torolve
    ld hl,($400E)
    ld de,32
    add hl,de
    ld (hl),$76          ; 22. sor terminatora
    ld de,33
    add hl,de
    ld (hl),$76          ; 23. sor terminatora
    ld a,2
    ld ($4022),a         ; DF_SZ=2
#endasm
    /* a konzol kurzora vissza a chat-ablakba (a HAL sajat static-ja) */
    if (zx81_row < ZX81_TEXT_TOP || zx81_row > ZX81_TEXT_BOT) {
        zx81_row = ZX81_TEXT_TOP;
        zx81_col = 0;
    }
}

static void zx81_advance(void)
{
    zx81_col = 0;
    if (++zx81_row > ZX81_TEXT_BOT) {
        zx81_scr_scroll();
        zx81_row = ZX81_TEXT_BOT;
    }
}

void hal_putchar(int c)
{
    if (c == '\n') {
        zx81_advance();
        return;
    }
    if (zx81_col > 31)
        zx81_advance();
    zx81_line(zx81_row)[zx81_col] = zx81_code(c);
    zx81_col++;
}

void hal_flush(void)
{
}

void hal_msleep(long ms)
{
    /* FRAMES at 16436 (0x4034), 20 ms ticks. Needs SLOW mode: the
     * counter is bumped by the display NMI, which only runs with the
     * display on - in FAST mode this loop would never end. The crt0
     * boots SLOW (see zx81rt_crt0.asm). */
    unsigned char *f = (unsigned char *)0x4034;
    unsigned start = (unsigned)(f[0] | (f[1] << 8));
    unsigned want = (unsigned)(ms / 20);
    while ((unsigned)(f[0] | (f[1] << 8)) - start < want)
        ;
}

rt_u32 hal_entropy(void)
{
    /* FRAMES counter at 0x4034 (16436), 20 ms ticks */
    unsigned char *f = (unsigned char *)0x4034;
    return (rt_u32)f[0] | ((rt_u32)f[1] << 8) | 0x81000000UL;
}

/* --- screen-RAM scratch tier: D-file rows 0-7, 256 cells x 6 bit ---
 * The ZX81 ROM renders every D-file cell, so only real glyph codes
 * (0x00-0x3F) may be stored; the app packs its session state 3 bytes
 * -> 4 cells. Rows 6-7 hold the packed state, rows 0-1 the live
 * context window (see app16.c). */
rt_u8 hal_scratch_get(long i)
{
    /* v0.6.6H FIX: int-re vett shift/mask a long osztas/modulo helyett -
     * a long-div library hivasok (l_divu_32_32x16, l_long_mod) regiszter-
     * kolcsonosesek, es a 2.5-os sccz80 -O3 az eredmenyt/v-t elviszi
     * kozbenjuk. A hatarvedelem a ring-tulcsordulast is lefoltozza:
     * i > 255 mar a konzolsorokba (8+) esett. */
    int ii = (int)i;

    if (ii < 0 || ii > 255)
        return 0x00;               /* a scratch tier 8 sor, 256 cella */
    return zx81_line(ii >> 5)[ii & 31];
}

void hal_scratch_put(long i, rt_u8 v)
{
    /* v is a packed 6-bit value: always a legal, single-cell glyph.
     * v0.6.6H FIX: l. hal_scratch_get - a (int)(i/32))[i%32] forma a
     * long-div library hivasok kozben 0x00-at irhatott (a konzol szovege
     * tunt: a "gorgestas utan hibas D_FILE" tunte gyokere). */
    int ii = (int)i;

    if (ii < 0 || ii > 255)
        return;
    zx81_line(ii >> 5)[ii & 31] = v;
}

/* show one ASCII char in scratch cell i (row 0/1 context display) */
void hal_scratch_char(long i, char c)
{
    /* v0.6.6H FIX: itt i 256..415 (a page_show a konzolsorokat irottja)
     * - a long osztas/modulo library hivasai a 2.5-os sccz80 -O3 alatt
     * a zx81_code(c) eredmenyet / az indexet romboltak. shift/mask: */
    int ii = (int)i;

    if (ii < 0 || ii > 415)
        return;
    zx81_line(ii >> 5)[ii & 31] = zx81_code(c);
}

void hal_panic(const char *msg)
{
    const char *p = msg;

    zx81_row = ZX81_TEXT_BOT;
    zx81_col = 0;
    while (*p)
        hal_putchar(*p++);
    hal_putchar('\n');
    for (;;) /* stay visible: no way back from a bad cassette */
        ;
}
