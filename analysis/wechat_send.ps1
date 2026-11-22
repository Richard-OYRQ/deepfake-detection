# One-shot WeChat send: activate -> search contact -> open chat -> attach file -> send.
# Usage: wechat_send.ps1 -Search 'OU-YANG' -Doc 'path.docx' -Frag 'fragment-to-verify'
param([string]$Search = '', [string]$Doc = '', [string]$Frag = '', [string]$TermFrag = '')
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WSend {
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool attach);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
  public static IntPtr FindByTitle(string part) {
    IntPtr found = IntPtr.Zero;
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      var sb = new StringBuilder(256);
      GetWindowText(h, sb, 256);
      if (sb.ToString().Contains(part)) { found = h; return false; }
      return true;
    }, IntPtr.Zero);
    return found;
  }
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Foundation, ContentType=WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}
function ClickAt($x, $y) {
    [WSend]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds 200
    [WSend]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 80
    [WSend]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 700
}
function ShotOcr($hwnd) {
    $r = New-Object WSend+RECT
    [WSend]::GetWindowRect($hwnd, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
    $tmp = Join-Path $env:TEMP 'wxsend.png'
    $bmp.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    $sf = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
    $stream = Await ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if (-not $engine) { return @{ RECT = $r; Lines = @() } }
    $res = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $lines = @()
    foreach ($ln in $res.Lines) {
        $bb = $ln.Words[0].BoundingRect
        $lines += , @{ Text = $ln.Text; X = $bb.X; Y = $bb.Y }
    }
    return @{ RECT = $r; Lines = $lines }
}
function GetTitle($hwnd) {
    $sb = New-Object System.Text.StringBuilder 256
    [WSend]::GetWindowText($hwnd, $sb, 256) | Out-Null
    return $sb.ToString()
}

$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output 'FAIL_NO_WECHAT'; exit 1 }
$hwnd = $proc.MainWindowHandle

# DPI: make this process DPI-aware so window rects / clicks / captures all use physical pixels
[WSend]::SetProcessDPIAware() | Out-Null

# 1) activate: minimize covering terminal, lift WeChat topmost, then foreground
if ($TermFrag) {
    $t = [WSend]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WSend]::ShowWindow($t, 6) | Out-Null; Start-Sleep -Milliseconds 500 }
}
[WSend]::SetWindowPos($hwnd, [IntPtr](-1), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null  # TOPMOST, keep size/pos
Start-Sleep -Milliseconds 300
$fg = [WSend]::GetForegroundWindow()
$p1 = 0; $p2 = 0
[WSend]::GetWindowThreadProcessId($fg, [ref]$p1) | Out-Null
[WSend]::GetWindowThreadProcessId($hwnd, [ref]$p2) | Out-Null
[WSend]::AttachThreadInput($p1, $p2, $true) | Out-Null
[WSend]::BringWindowToTop($hwnd) | Out-Null
[WSend]::ShowWindow($hwnd, 9) | Out-Null
[WSend]::SetForegroundWindow($hwnd) | Out-Null
[WSend]::AttachThreadInput($p1, $p2, $false) | Out-Null
Start-Sleep -Milliseconds 700

# 2) OCR -> locate search box adaptively -> click its center
$st0 = ShotOcr $hwnd
$box = $null
foreach ($ln in $st0.Lines) { if ($ln.Text -match '搜') { $box = $ln; break } }
if (-not $box) {
    Write-Output 'FAIL_NO_SEARCHBOX'
    foreach ($ln in $st0.Lines) { Write-Output ("OCR: " + $ln.Text) }
    exit 1
}
Write-Output ("SEARCHBOX: x=$($box.X) y=$($box.Y) | " + $box.Text)
$bx = @($box.X)[0]; $by = @($box.Y)[0]
ClickAt ($st0.RECT.Left + [double]$bx + 35) ($st0.RECT.Top + [double]$by + 10)
# 3) paste search term
if ($Search) { [System.Windows.Forms.Clipboard]::SetText($Search) }
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 1800

# 4) OCR: find first result row (nickname line)
$st = ShotOcr $hwnd
$matched = $null
foreach ($ln in $st.Lines) {
    if ($ln.Text -match '昵' -and ($ln.Text -match '陽' -or $ln.Text -match '阳')) { $matched = $ln; break }
}
if (-not $matched) {
    Write-Output 'FAIL_NO_RESULT_ROW'
    foreach ($ln in $st.Lines) { Write-Output ("OCR: " + $ln.Text) }
    exit 1
}
Write-Output ("RESULT_ROW: y=$($matched.Y) | " + $matched.Text)

# 5) click the result row
$my = @($matched.Y)[0]
ClickAt ($st.RECT.Left + 460) ($st.RECT.Top + [double]$my + 12)
Start-Sleep -Milliseconds 1200
$t1 = GetTitle $hwnd
Write-Output "TITLE_AFTER_OPEN: $t1"
if ($t1 -notmatch '陽|阳') {
    Write-Output 'FAIL_WRONG_CHAT'
    $st2 = ShotOcr $hwnd
    foreach ($ln in $st2.Lines) { Write-Output ("OCR2: " + $ln.Text) }
    exit 1
}

# 6) click input area and paste file
$st3 = ShotOcr $hwnd
ClickAt ($st3.RECT.Left + 671) ($st3.RECT.Bottom - 90)
if ($Doc) {
    $fc = New-Object System.Collections.Specialized.StringCollection
    $fc.Add($Doc) | Out-Null
    [System.Windows.Forms.Clipboard]::SetFileDropList($fc)
}
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 1800

# 7) verify file attached (fragment visible) then send
$st4 = ShotOcr $hwnd
$attached = $false
foreach ($ln in $st4.Lines) {
    if ($Frag -and $ln.Text -match $Frag) { $attached = $true }
    Write-Output ("OCR3: " + $ln.Text)
}
Write-Output ("ATTACHED: " + $attached)
[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
Start-Sleep -Milliseconds 1500
$st5 = ShotOcr $hwnd
$sent = $false
foreach ($ln in $st5.Lines) { if ($Frag -and $ln.Text -match $Frag) { $sent = $true } }
$t2 = GetTitle $hwnd
Write-Output ("SENT_CHECK: " + $sent + " | TITLE_FINAL: " + $t2)

# cleanup: restore WeChat to non-topmost, restore terminal if it was minimized
[WSend]::SetWindowPos($hwnd, [IntPtr](-2), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null  # NOTOPMOST
if ($TermFrag) {
    $t = [WSend]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WSend]::ShowWindow($t, 9) | Out-Null }
}
