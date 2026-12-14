/* LionKing.exe: starts Disney's The Lion King (DOS, 1994) in the bundled DOSBox Staging with the settings of
   lionking.ini.

   LionKing.exe [--lang en|it] [--ask] [--log <file>] [--set <setting=value>...] [other DOSBox options...]

   First it asks the language (English, Italiano) in a small window, shown while [launcher] ask=1; its "don't ask
   again" box sets ask=0 (--ask shows it anyway; ask=1 in the ini brings it back). The choice is saved in [game]
   language (auto = Italian on an Italian Windows) and preselected next time; --lang skips the window.

   Before each start it writes:
     lionking\LIONKING.EXE, .EPF  the files of lang\en or lang\it ([game] language), only when they differ
     lionking\LIONKING.CFG        the sound setup of the original INSTALL program ([sound] sound)
     lionking\LIONKING.EXE        the default key table ([controls]), only when it changes
     dosbox\lionking-run.conf     display and speed settings, loaded after dosbox-staging.conf
   then runs dosbox\dosbox.exe (a console program) without a console window. Nothing is written outside the
   game folder and nothing goes to the registry: DOSBox Staging runs portable because dosbox-staging.conf sits
   next to dosbox.exe. --log saves DOSBox's log; other arguments are passed to DOSBox. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <commctrl.h>
#include <shellapi.h>
#include <stdio.h>
#include <string.h>

/* Default keys: 7 PC scan codes at this file offset of LIONKING.EXE (see set_keys). */
#define KEYS_OFFSET 0x8771E
#define KEY_COUNT 8
#define EXE_SIZE 673469

static char g_dir[MAX_PATH], g_ini[MAX_PATH];

static void ini_get(const char *section, const char *key, const char *def, char *out, DWORD size)
{
    GetPrivateProfileStringA(section, key, def, out, size, g_ini);
    char *c = strchr(out, ';');            /* allow "value ; comment" */
    if (c) *c = 0;
    for (size_t n = strlen(out); n && (out[n - 1] == ' ' || out[n - 1] == '\t'); n--) out[n - 1] = 0;
    char *s = out;
    while (*s == ' ' || *s == '\t') s++;
    memmove(out, s, strlen(s) + 1);
    CharLowerA(out);
}

static BOOL is_on(const char *v) { return !strcmp(v, "on") || !strcmp(v, "1") || !strcmp(v, "yes") || !strcmp(v, "true"); }

static void fail(const char *fmt, const char *arg)
{
    char msg[512];
    _snprintf(msg, sizeof msg, fmt, arg);
    MessageBoxA(NULL, msg, "Disney's The Lion King", MB_ICONERROR);
    ExitProcess(1);
}

static HANDLE open_file(const char *name, DWORD access, DWORD disposition)
{
    char path[MAX_PATH];
    wsprintfA(path, "%s\\%s", g_dir, name);
    HANDLE f = CreateFileA(path, access, 0, NULL, disposition, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) fail("Cannot open %s", path);
    return f;
}

static void write_file(const char *name, const void *data, DWORD size)
{
    HANDLE f = open_file(name, GENERIC_WRITE, CREATE_ALWAYS);
    DWORD done;
    if (!WriteFile(f, data, size, &done, NULL) || done != size) fail("Cannot write %s", name);
    CloseHandle(f);
}

static BOOL read_all(const char *path, char **data, DWORD *size)
{
    HANDLE f = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return FALSE;
    *size = GetFileSize(f, NULL);
    *data = HeapAlloc(GetProcessHeap(), 0, *size + 1);
    DWORD done;
    BOOL ok = ReadFile(f, *data, *size, &done, NULL) && done == *size;
    CloseHandle(f);
    return ok;
}

/* Equal size and bytes, ignoring the key table of LIONKING.EXE (set_keys rewrites it). */
static BOOL same_file(const char *a, const char *b)
{
    char *da = NULL, *db = NULL;
    DWORD na = 0, nb = 0;
    BOOL same = read_all(a, &da, &na) && read_all(b, &db, &nb) && na == nb;
    if (same && na == EXE_SIZE) memcpy(db + KEYS_OFFSET, da + KEYS_OFFSET, KEY_COUNT);
    same = same && !memcmp(da, db, na);
    if (da) HeapFree(GetProcessHeap(), 0, da);
    if (db) HeapFree(GetProcessHeap(), 0, db);
    return same;
}

/* --- language window ------------------------------------------------------------------------------------------ */
#define ID_LANG 100        /* + index in g_langs */
#define ID_DONT_ASK 120
#define BUTTON_W 130
#define WIDTH (ARRAYSIZE(g_langs) * (BUTTON_W + 10) + 30)

static const struct { const char *code; const wchar_t *name; } g_langs[] = { { "en", L"English" }, { "it", L"Italiano" } };
static int g_choice = -1;
static BOOL g_dont_ask;

static int lang_index(const char *code)
{
    for (int i = 0; i < ARRAYSIZE(g_langs); i++)
        if (!strcmp(code, g_langs[i].code)) return i;
    return -1;
}

static LRESULT CALLBACK wnd_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp)
{
    switch (msg) {
    case WM_COMMAND:
        if (LOWORD(wp) >= ID_LANG && LOWORD(wp) < ID_LANG + ARRAYSIZE(g_langs)) {
            g_choice = LOWORD(wp) - ID_LANG;
            g_dont_ask = IsDlgButtonChecked(hwnd, ID_DONT_ASK) == BST_CHECKED;
            DestroyWindow(hwnd);
        }
        return 0;
    case WM_CTLCOLORSTATIC:
        SetBkMode((HDC)wp, TRANSPARENT);
        return (LRESULT)GetSysColorBrush(COLOR_WINDOW);
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

static HWND child(HWND parent, const wchar_t *cls, const wchar_t *text, DWORD style, int x, int y, int w, int h, int id,
                  HFONT font, UINT dpi)
{
    HWND c = CreateWindowExW(0, cls, text, WS_CHILD | WS_VISIBLE | style, MulDiv(x, dpi, 96), MulDiv(y, dpi, 96),
                             MulDiv(w, dpi, 96), MulDiv(h, dpi, 96), parent, (HMENU)(INT_PTR)id, NULL, NULL);
    SendMessageW(c, WM_SETFONT, (WPARAM)font, FALSE);
    return c;
}

/* The window: title, a button for each language, "don't ask again". Returns the index, -1 if closed. */
static int ask(HINSTANCE inst, int last)
{
    INITCOMMONCONTROLSEX icc = { sizeof icc, ICC_STANDARD_CLASSES };
    InitCommonControlsEx(&icc);
    UINT dpi = GetDpiForSystem();
    NONCLIENTMETRICSW ncm = { sizeof ncm };
    SystemParametersInfoW(SPI_GETNONCLIENTMETRICS, sizeof ncm, &ncm, 0);
    ncm.lfMessageFont.lfHeight = -MulDiv(10, dpi, 72);
    HFONT font = CreateFontIndirectW(&ncm.lfMessageFont);
    ncm.lfMessageFont.lfWeight = FW_SEMIBOLD;
    ncm.lfMessageFont.lfHeight = -MulDiv(11, dpi, 72);
    HFONT title = CreateFontIndirectW(&ncm.lfMessageFont);
    ncm.lfMessageFont.lfHeight = -MulDiv(13, dpi, 72);
    HFONT big = CreateFontIndirectW(&ncm.lfMessageFont);

    HICON icon = LoadIconW(inst, MAKEINTRESOURCEW(1));
    WNDCLASSEXW wc = { sizeof wc, 0, wnd_proc, 0, 0, inst, icon, LoadCursor(NULL, IDC_ARROW),
                       GetSysColorBrush(COLOR_WINDOW), NULL, L"LionKingLauncher", icon };
    RegisterClassExW(&wc);
    DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    RECT r = { 0, 0, MulDiv(WIDTH, dpi, 96), MulDiv(176, dpi, 96) };
    AdjustWindowRectExForDpi(&r, style, FALSE, 0, dpi);
    int w = r.right - r.left, h = r.bottom - r.top;
    HWND hwnd = CreateWindowExW(0, wc.lpszClassName, L"Disney's The Lion King", style,
                                (GetSystemMetrics(SM_CXSCREEN) - w) / 2, (GetSystemMetrics(SM_CYSCREEN) - h) / 2, w, h,
                                NULL, NULL, inst, NULL);
    child(hwnd, L"STATIC", L"Lingua / Language", SS_CENTER, 10, 20, WIDTH - 20, 26, 0, title, dpi);
    for (int i = 0; i < ARRAYSIZE(g_langs); i++)
        child(hwnd, L"BUTTON", g_langs[i].name, (i == last ? BS_DEFPUSHBUTTON : BS_PUSHBUTTON) | WS_TABSTOP,
              20 + i * (BUTTON_W + 10), 60, BUTTON_W, 44, ID_LANG + i, big, dpi);
    child(hwnd, L"BUTTON", L"Non chiedere più / Don't ask again", BS_AUTOCHECKBOX | WS_TABSTOP, 20, 126, WIDTH - 40,
          24, ID_DONT_ASK, font, dpi);
    SetFocus(GetDlgItem(hwnd, ID_LANG + last));
    ShowWindow(hwnd, SW_SHOWNORMAL);
    SetForegroundWindow(hwnd);

    MSG m;
    while (GetMessageW(&m, NULL, 0, 0) > 0) {
        if (IsDialogMessageW(hwnd, &m)) continue;
        TranslateMessage(&m);
        DispatchMessageW(&m);
    }
    DeleteObject(font);
    DeleteObject(title);
    DeleteObject(big);
    return g_choice;
}

/* The language: --lang, else the window while [launcher] ask=1, else [game] language (auto = Italian on an Italian
   Windows). The choice is saved in [game] language. Returns -1 if the window was closed. */
static int choose_language(HINSTANCE inst, int lang, BOOL force_ask)
{
    char saved[16], asking[8];
    ini_get("game", "language", "auto", saved, sizeof saved);
    ini_get("launcher", "ask", "1", asking, sizeof asking);
    int last = lang_index(saved);
    if (last < 0) last = lang_index(PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_ITALIAN ? "it" : "en");
    if (lang < 0 && (force_ask || strcmp(asking, "0"))) {
        lang = ask(inst, last);
        if (lang < 0) return -1;
        if (g_dont_ask) WritePrivateProfileStringA("launcher", "ask", "0", g_ini);
    }
    if (lang < 0) lang = last;
    if (strcmp(saved, g_langs[lang].code)) WritePrivateProfileStringA("game", "language", g_langs[lang].code, g_ini);
    return lang;
}

/* lang\<code>\ holds the files that change with the language (LIONKING.EXE with the texts, LIONKING.EPF with the
   fonts, pictures and credits): copy the ones that differ into lionking\. Runs before set_keys, which patches the
   copied LIONKING.EXE. */
static void set_language(const char *lang)
{
    char pattern[MAX_PATH];
    wsprintfA(pattern, "%s\\lang\\%s\\*", g_dir, lang);
    WIN32_FIND_DATAA fd;
    HANDLE find = FindFirstFileA(pattern, &fd);
    if (find == INVALID_HANDLE_VALUE) fail("Missing folder lang\\%s", lang);
    do {
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
        char src[MAX_PATH], dst[MAX_PATH];
        wsprintfA(src, "%s\\lang\\%s\\%s", g_dir, lang, fd.cFileName);
        wsprintfA(dst, "%s\\lionking\\%s", g_dir, fd.cFileName);
        if (!same_file(src, dst) && !CopyFileA(src, dst, FALSE)) fail("Cannot write %s", dst);
    } while (FindNextFileA(find, &fd));
    FindClose(find);
}

/* LIONKING.CFG as INSTALL.EXE writes it: the chosen card on the first line (SB, PRO, PRO+, PRO16, WSS, ULTRA or
   NONE), the music and effects switches, then port, IRQ and DMA of every card it knows. As GOG's file: Sound Blaster
   at 220h, IRQ 7, DMA 1, which DOSBox emulates. */
static void write_lionking_cfg(BOOL sound)
{
    char cfg[256];
    int n = wsprintfA(cfg,
        "SOUND %s\r\n\r\nMUSIC 1\r\nEFFECTS 1\r\n\r\n"
        "SB 220 7 1\r\nPRO 220 7 1\r\nPRO+ 220 7 1\r\nPRO16 220 7 1\r\nWSS 220 5 1\r\nULTRA 220 11 1\r\n\r\n\r\n",
        sound ? "SB" : "NONE");
    write_file("lionking\\LIONKING.CFG", cfg, n);
}

/* Default keys: 8 PC scan codes (up, down, left, right, jump, slash, roar, maul) at file offset 8771Eh of
   LIONKING.EXE, the order of the game's "Define keyboard controls" screen. */
static int scan_code(const char *name)
{
    static const struct { const char *name; int code; } keys[] = {
        { "left", 0x4B }, { "right", 0x4D }, { "up", 0x48 }, { "down", 0x50 }, { "space", 0x39 },
        { "enter", 0x1C }, { "ctrl", 0x1D }, { "alt", 0x38 }, { "shift", 0x2A }, { "tab", 0x0F },
        { "comma", 0x33 }, { "period", 0x34 }, { "slash", 0x35 }, { "semicolon", 0x27 }, { "quote", 0x28 },
        { "minus", 0x0C }, { "equals", 0x0D }, { "home", 0x47 }, { "end", 0x4F }, { "insert", 0x52 },
        { "delete", 0x53 }, { "pageup", 0x49 }, { "pagedown", 0x51 },
    };
    static const char *rows[] = { "1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm" };
    static const int first[] = { 0x02, 0x10, 0x1E, 0x2C };
    for (size_t i = 0; i < sizeof keys / sizeof *keys; i++)
        if (!strcmp(name, keys[i].name)) return keys[i].code;
    if (name[0] && !name[1] && name[0] != 'p')
        for (int r = 0; r < 4; r++) {
            const char *c = strchr(rows[r], name[0]);
            if (c) return first[r] + (int)(c - rows[r]);
        }
    return -1;
}

static void set_keys(void)
{
    static const char *actions[KEY_COUNT] = { "up", "down", "left", "right", "jump", "slash", "roar", "maul" };
    static const char *defaults[KEY_COUNT] = { "up", "down", "left", "right", "space", "alt", "ctrl", "shift" };
    unsigned char want[KEY_COUNT], have[KEY_COUNT];
    for (int i = 0; i < KEY_COUNT; i++) {
        char name[32];
        ini_get("controls", actions[i], defaults[i], name, sizeof name);
        int code = scan_code(name);
        if (code < 0) fail("lionking.ini: [controls] unknown key \"%s\"", name);
        want[i] = (unsigned char)code;
    }
    HANDLE f = open_file("lionking\\LIONKING.EXE", GENERIC_READ | GENERIC_WRITE, OPEN_EXISTING);
    DWORD done;
    if (GetFileSize(f, NULL) != EXE_SIZE || SetFilePointer(f, KEYS_OFFSET, NULL, FILE_BEGIN) != KEYS_OFFSET ||
        !ReadFile(f, have, KEY_COUNT, &done, NULL) || done != KEY_COUNT)
        fail("%s", "lionking\\LIONKING.EXE is not the expected version");
    if (memcmp(want, have, KEY_COUNT)) {
        SetFilePointer(f, KEYS_OFFSET, NULL, FILE_BEGIN);
        if (!WriteFile(f, want, KEY_COUNT, &done, NULL) || done != KEY_COUNT) fail("Cannot write %s", "lionking\\LIONKING.EXE");
    }
    CloseHandle(f);
}

int WINAPI WinMain(HINSTANCE inst, HINSTANCE prev, LPSTR cmd, int show)
{
    (void)prev; (void)cmd; (void)show;
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    GetModuleFileNameA(NULL, g_dir, MAX_PATH);
    *strrchr(g_dir, '\\') = 0;
    wsprintfA(g_ini, "%s\\lionking.ini", g_dir);

    /* our own options, the rest goes to DOSBox */
    int argc;
    LPWSTR *argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    char log[MAX_PATH] = "";
    int lang = -1;
    BOOL force_ask = FALSE;
    static char line[8192];
    int len = wsprintfA(line, "\"%s\\dosbox\\dosbox.exe\" --conf dosbox-staging.conf --conf lionking-run.conf", g_dir);
    for (int i = 1; argv && i < argc; i++) {
        char a[1024];
        WideCharToMultiByte(CP_ACP, 0, argv[i], -1, a, sizeof a, NULL, NULL);
        if (!strcmp(a, "--log") && i + 1 < argc) {
            WideCharToMultiByte(CP_ACP, 0, argv[++i], -1, log, sizeof log, NULL, NULL);
        } else if (!strcmp(a, "--lang") && i + 1 < argc) {
            WideCharToMultiByte(CP_ACP, 0, argv[++i], -1, a, sizeof a, NULL, NULL);
            CharLowerA(a);
            if ((lang = lang_index(a)) < 0) fail("--lang: unknown language \"%s\" (en, it)", a);
        } else if (!strcmp(a, "--ask")) {
            force_ask = TRUE;
        } else if (len + (int)strlen(a) + 4 < (int)sizeof line) {
            len += wsprintfA(line + len, " \"%s\"", a);
        }
    }
    if (argv) LocalFree(argv);
    lang = choose_language(inst, lang, force_ask);
    if (lang < 0) return 0;

    char full[16], shader[64], aspect[16], cycles[32], sound[16];
    ini_get("display", "fullscreen", "on", full, sizeof full);
    ini_get("display", "shader", "sharp", shader, sizeof shader);
    ini_get("display", "aspect", "on", aspect, sizeof aspect);
    ini_get("sound", "sound", "on", sound, sizeof sound);
    ini_get("game", "cycles", "30000", cycles, sizeof cycles);

    set_language(g_langs[lang].code);
    write_lionking_cfg(is_on(sound));
    set_keys();

    /* shader: sharp (crisp pixels), crt (CRT monitor emulation), smooth (bilinear) or any DOSBox shader name */
    const char *glshader = shader, *adjust = "off";
    if (!strcmp(shader, "sharp")) glshader = "interpolation/sharp";
    else if (!strcmp(shader, "crt")) { glshader = "crt-auto"; adjust = "on"; }
    else if (!strcmp(shader, "smooth")) glshader = "interpolation/bilinear";

    char conf[1024];
    int n = wsprintfA(conf,
        "# Written by LionKing.exe from lionking.ini at every start: edit lionking.ini instead.\r\n"
        "[sdl]\r\nfullscreen = %s\r\n"
        "[render]\r\nshader = %s\r\nimage_adjustments = %s\r\naspect = %s\r\n"
        "[cpu]\r\ncpu_cycles = %s\r\ncpu_cycles_protected = %s\r\n"
        "[sblaster]\r\nsbtype = %s\r\n",
        is_on(full) ? "on" : "off", glshader, adjust, is_on(aspect) ? "on" : "off", cycles, cycles,
        is_on(sound) ? "sb16" : "none");
    write_file("dosbox\\lionking-run.conf", conf, n);

    char dosbox_dir[MAX_PATH];
    wsprintfA(dosbox_dir, "%s\\dosbox", g_dir);
    STARTUPINFOA si = { sizeof si };
    SECURITY_ATTRIBUTES sa = { sizeof sa, NULL, TRUE };
    HANDLE logf = INVALID_HANDLE_VALUE;
    if (*log) {
        logf = CreateFileA(log, GENERIC_WRITE, FILE_SHARE_READ, &sa, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (logf != INVALID_HANDLE_VALUE) {
            si.dwFlags = STARTF_USESTDHANDLES;
            si.hStdInput = CreateFileA("NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &sa, OPEN_EXISTING, 0, NULL);
            si.hStdOutput = si.hStdError = logf;
        }
    }
    PROCESS_INFORMATION pi;
    if (!CreateProcessA(NULL, line, NULL, NULL, logf != INVALID_HANDLE_VALUE, CREATE_NO_WINDOW, NULL, dosbox_dir,
                        &si, &pi))
        fail("Cannot start %s\\dosbox.exe", dosbox_dir);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    if (logf != INVALID_HANDLE_VALUE) CloseHandle(logf);
    return 0;
}
