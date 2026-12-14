# Runs the game in DOSBox Staging from game/ (or -GameDir) in a background window that never takes the focus: the
# window is placed off-screen, keys are posted to it as window messages (the real keyboard and mouse are not
# touched), screenshots are taken with PrintWindow and with DOSBox's own capture. Safe while someone uses the PC.
# Usage: powershell -File tools/run_test.ps1 [-Seconds 30] [-Shots "5 10"] [-Actions "8:key Enter;9:hold Right 1500"]
#        [-GameDir dist\LionKing] [-Set "cpu_cycles=20000;sbtype=none"] [-Command "INSTALL;mixer sb 0;LIONKING"] [-Visible] [-Launcher [-Lang it]]
# -Launcher starts LionKing.exe (settings from lionking.ini, DOSBox log in logs\dosbox.log) instead of dosbox.exe;
# -Lang en|it passes --lang (without it the launcher may show its language window).
# Actions: "<sec>:key <name>" (tap), "<sec>:hold <name> <ms>", "<sec>:down <name>", "<sec>:up <name>",
#          "<sec>:keys <text>" (types letters, digits and spaces), "<sec>:cap" (DOSBox screenshot, Ctrl+F5),
#          "<sec>:close"; "key ctrl+F6" presses a combination (Ctrl+F6 starts and stops a WAV recording, ctrl+F7 a video). Key names: letters, digits, Enter, Space, Esc, Tab, Backspace, Up, Down, Left, Right,
#          Ctrl, Alt, Shift, F1..F12, PageUp, PageDown, Insert, Delete, Home, End.
param([int]$Seconds = 30, [string]$Shots = "", [string]$Actions = "", [string]$GameDir = "", [string]$Set = "",
      [string]$Command = "", [switch]$Visible, [switch]$Launcher, [string]$Lang = "")

$root = Split-Path -Parent $PSScriptRoot
$game = if ($GameDir) { (Resolve-Path $GameDir).Path } else { Join-Path $root "game" }
$out = Join-Path $root "logs"
New-Item -ItemType Directory -Force $out | Out-Null
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class W {
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr c);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    public delegate bool CB(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumWindows(CB cb, IntPtr l);
    public static System.Collections.Generic.List<IntPtr> Visible(uint pid) {
        var o = new System.Collections.Generic.List<IntPtr>();
        EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h)) o.Add(h); return true; }, IntPtr.Zero);
        return o;
    }
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct SI {
        public int cb; public string r, desk, title; public int x, y, w, h, xc, yc, fill, flags; public short show, r2;
        public IntPtr r3, i, o, e; }
    [StructLayout(LayoutKind.Sequential)] struct PI { public IntPtr hp, ht; public int pid, tid; }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool CreateProcess(
        string app, System.Text.StringBuilder cmd, IntPtr pa, IntPtr ta, bool inherit, uint flags, IntPtr env,
        string dir, ref SI si, out PI pi);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    // CREATE_NO_WINDOW: dosbox.exe is a console program; no console window, no STARTF_USESHOWWINDOW
    public static int Start(string exe, string args, string dir) {
        var si = new SI(); si.cb = Marshal.SizeOf(si); PI pi;
        if (!CreateProcess(exe, new System.Text.StringBuilder("\"" + exe + "\" " + args), IntPtr.Zero, IntPtr.Zero,
                           false, 0x08000000, IntPtr.Zero, dir, ref si, out pi))
            throw new System.ComponentModel.Win32Exception();
        CloseHandle(pi.hp); CloseHandle(pi.ht); return pi.pid;
    }
}
"@
[W]::SetProcessDpiAwarenessContext([IntPtr]-4) | Out-Null

# set-1 scan codes (0x100 = extended) and virtual keys
$keys = @{ enter = @(0x1C, 0x0D); space = @(0x39, 0x20); esc = @(0x01, 0x1B); tab = @(0x0F, 0x09); backspace = @(0x0E, 0x08)
    up = @(0x148, 0x26); down = @(0x150, 0x28); left = @(0x14B, 0x25); right = @(0x14D, 0x27)
    ctrl = @(0x1D, 0x11); alt = @(0x38, 0x12); shift = @(0x2A, 0x10); pageup = @(0x149, 0x21); pagedown = @(0x151, 0x22)
    insert = @(0x152, 0x2D); delete = @(0x153, 0x2E); home = @(0x147, 0x24); end = @(0x14F, 0x23) }
$fsc = 0x3B, 0x3C, 0x3D, 0x3E, 0x3F, 0x40, 0x41, 0x42, 0x43, 0x44, 0x57, 0x58
for ($i = 1; $i -le 12; $i++) { $keys["f$i"] = @($fsc[$i - 1], 0x6F + $i) }
$row = "1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"; $base = 0x02, 0x10, 0x1E, 0x2C
for ($r = 0; $r -lt 4; $r++) { for ($c = 0; $c -lt $row[$r].Length; $c++) {
    $ch = $row[$r][$c]; $keys["$ch"] = @(($base[$r] + $c), [int][char]"$ch".ToUpper()) } }

$script:h = [IntPtr]::Zero
function Send-Key($name, [bool]$down) {
    $k = $keys[$name.ToLower()]; if (-not $k) { throw "unknown key $name" }
    $sc = $k[0] -band 0xFF; $ext = if ($k[0] -band 0x100) { 1 } else { 0 }
    $l = 1 -bor ($sc -shl 16) -bor ($ext -shl 24)
    if (-not $down) { $l = [int64]$l -bor 3221225472 }
    $msg = if ($down) { 0x100 } else { 0x101 }
    if ($name -eq "alt") { $msg += 4 }  # WM_SYSKEYDOWN / WM_SYSKEYUP
    [W]::PostMessage($script:h, $msg, [IntPtr]$k[1], [IntPtr][int64]$l) | Out-Null
}

$events = @()
foreach ($t in ($Shots -split "[, ]+" | Where-Object { $_ })) { $events += [pscustomobject]@{ At = [double]$t; Kind = "shot"; Arg = "" } }
foreach ($a in ($Actions -split ";" | Where-Object { $_.Trim() })) {
    $at, $rest = $a.Trim() -split ":", 2
    $kind, $arg = $rest.Trim() -split " ", 2
    $events += [pscustomobject]@{ At = [double]$at; Kind = $kind; Arg = $arg }
}
$events = $events | Sort-Object At

$log = Join-Path $out "dosbox.log"
$dosbox = Join-Path $game "dosbox"
# DOSBox refuses a window position outside the desktop (it falls back to "auto", a visible window): the window
# starts in the bottom-right corner of the desktop and is moved off-screen as soon as it appears.
Add-Type -AssemblyName System.Windows.Forms
$desk = [System.Windows.Forms.SystemInformation]::VirtualScreen
$sets = @("fullscreen=off", "window_position=$($desk.Right - 2),$($desk.Bottom - 2)", "window_size=960x720") + ($Set -split ";" | Where-Object { $_ })
if ($Visible) { $sets[1] = "window_position=auto" }
$cmdline = ($sets | ForEach-Object { "--set `"$_`"" }) -join " "
$conf = Join-Path $dosbox "lionking-run.conf"
if (Test-Path $conf) { $cmdline = "--conf dosbox-staging.conf --conf lionking-run.conf " + $cmdline }
if ($Command) {
    # several DOS commands separated by ";", e.g. "mixer sb 0;LIONKING.EXE"
    $cmdline += " --noautoexec -c `"mount c ..\lionking`" -c `"c:`""
    foreach ($c in ($Command -split ";" | Where-Object { $_ })) { $cmdline += " -c `"$c`"" }
}
$env:SDL_WINDOW_NO_ACTIVATION_WHEN_SHOWN = "1"
$env:SDL_WINDOWS_DPI_SCALING = "0"
$front = [W]::GetForegroundWindow()
$t0 = Get-Date
if ($Launcher) {
    $cmdline = "--log `"$log`" " + $(if ($Lang) { "--lang $Lang " } else { "" }) + (($sets | ForEach-Object { "--set `"$_`"" }) -join " ")
    $lp = Get-Process -Id ([W]::Start((Join-Path $game "LionKing.exe"), $cmdline, $game))
    $lp.WaitForExit(10000) | Out-Null
    $p = Get-Process dosbox -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$game*" } | Select-Object -First 1
    if (-not $p) { Write-Output "launcher exited (code $($lp.ExitCode)), no DOSBox"; exit 1 }
    $procId = $p.Id
} else {
    $procId = [W]::Start((Join-Path $dosbox "dosbox.exe"), $cmdline, $dosbox)
    $p = Get-Process -Id $procId
}
for ($i = 0; $i -lt 50 -and $script:h -eq [IntPtr]::Zero; $i++) {
    Start-Sleep -Milliseconds 100
    $v = [W]::Visible([uint32]$procId); if ($v.Count) { $script:h = $v[0] }
}
if ($script:h -eq [IntPtr]::Zero) { Write-Output "no window"; Stop-Process -Id $procId -Force; exit 1 }
if (-not $Visible) {
    # SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE
    [W]::SetWindowPos($script:h, [IntPtr]::Zero, $desk.Left - 3000, $desk.Top + 40, 0, 0, 0x15) | Out-Null
}
function Check-Front {
    $f = [W]::GetForegroundWindow()
    if ($f -ne $front) {
        $t = New-Object System.Text.StringBuilder 128; [W]::GetWindowText($f, $t, 128) | Out-Null
        $fp = 0; [W]::GetWindowThreadProcessId($f, [ref]$fp) | Out-Null
        Write-Output "note: foreground is now '$t' (pid $fp$(if ($fp -eq $procId) { ', the game!' }))"
        $script:front = $f
    }
}
Check-Front

function Wait-Until($sec) {
    $left = $sec * 1000 - ((Get-Date) - $t0).TotalMilliseconds
    if ($left -gt 0) { Start-Sleep -Milliseconds ([int]$left) }
}
foreach ($e in $events) {
    Wait-Until $e.At
    if ($p.HasExited) { break }
    switch ($e.Kind) {
        "shot" {
            $r = New-Object W+RECT; [W]::GetWindowRect($script:h, [ref]$r) | Out-Null
            $w = [Math]::Max(1, $r.R - $r.L); $hh = [Math]::Max(1, $r.B - $r.T)
            $bmp = New-Object System.Drawing.Bitmap $w, $hh
            $g = [System.Drawing.Graphics]::FromImage($bmp)
            $dc = $g.GetHdc(); [W]::PrintWindow($script:h, $dc, 2) | Out-Null; $g.ReleaseHdc($dc)
            $file = Join-Path $out ("shot_{0}.png" -f $e.At)
            $bmp.Save($file); $g.Dispose(); $bmp.Dispose()
            Write-Output "screenshot $file (${w}x$hh)"
        }
        "key" {
            # a key or a combination such as ctrl+F6
            $ks = $e.Arg -split "\+"
            foreach ($k in $ks) { Send-Key $k $true; Start-Sleep -Milliseconds 30 }
            Start-Sleep -Milliseconds 80
            [array]::Reverse($ks); foreach ($k in $ks) { Send-Key $k $false }
            Write-Output "key $($e.Arg)"
        }
        "hold" { $n, $ms = $e.Arg -split " "; Send-Key $n $true; Start-Sleep -Milliseconds ([int]$ms); Send-Key $n $false; Write-Output "hold $($e.Arg)" }
        "down" { Send-Key $e.Arg $true; Write-Output "down $($e.Arg)" }
        "up" { Send-Key $e.Arg $false; Write-Output "up $($e.Arg)" }
        "keys" {
            foreach ($ch in $e.Arg.ToCharArray()) {
                $n = if ($ch -eq ' ') { "space" } else { "$ch" }
                Send-Key $n $true; Start-Sleep -Milliseconds 60; Send-Key $n $false; Start-Sleep -Milliseconds 60
            }
            Write-Output "keys $($e.Arg)"
        }
        "cap" { Send-Key ctrl $true; Send-Key f5 $true; Start-Sleep -Milliseconds 80; Send-Key f5 $false; Send-Key ctrl $false; Write-Output "capture" }
        "close" { [W]::PostMessage($script:h, 0x10, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null; Write-Output "WM_CLOSE" }
    }
}
Wait-Until $Seconds
if ($p.HasExited) { Write-Output ("game exited after {0:n1}s" -f ((Get-Date) - $t0).TotalSeconds) }
else {
    Write-Output ("game still running after $Seconds s, CPU {0:n1} s: closing it" -f $p.TotalProcessorTime.TotalSeconds)
    [W]::PostMessage($script:h, 0x10, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
    if (-not $p.WaitForExit(3000)) { Stop-Process -Id $procId -Force; Write-Output "killed" }
}
Check-Front
