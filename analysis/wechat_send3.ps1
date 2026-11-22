# One-shot WeChat send v3: minimize terminal -> topmost WeChat -> search contact ->
# click contact row -> verify chat (search page gone + name visible) -> paste file -> send.
param([string]$Search = '', [string]$Doc = '', [string]$Frag = '', [string]$TermFrag = '', [string]$HeaderFrag = '')
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WS3 {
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
    [WS3]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds 200
    [WS3]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 80
    [WS3]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 700
}
function ShotOcr($hwnd) {
    $r = New-Object WS3+RECT
    [WS3]::GetWindowRect($hwnd, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
    $tmp = Join-Path $env:TEMP 'wxsend3.png'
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

[WS3]::SetProcessDPIAware() | Out-Null
$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output 'FAIL_NO_WECHAT'; exit 1 }
$hwnd = $proc.MainWindowHandle

# 1) clear the field: minimize covering terminal, topmost WeChat, foreground
if ($TermFrag) {
    $t = [WS3]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WS3]::ShowWindow($t, 6) | Out-Null; Start-Sleep -Milliseconds 500 }
}
[WS3]::SetWindowPos($hwnd, [IntPtr](-1), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null
Start-Sleep -Milliseconds 300
$fg = [WS3]::GetForegroundWindow()
$p1 = 0; $p2 = 0
[WS3]::GetWindowThreadProcessId($fg, [ref]$p1) | Out-Null
[WS3]::GetWindowThreadProcessId($hwnd, [ref]$p2) | Out-Null
[WS3]::AttachThreadInput($p1, $p2, $true) | Out-Null
[WS3]::BringWindowToTop($hwnd) | Out-Null
[WS3]::ShowWindow($hwnd, 9) | Out-Null
[WS3]::SetForegroundWindow($hwnd) | Out-Null
[WS3]::AttachThreadInput($p1, $p2, $false) | Out-Null
Start-Sleep -Milliseconds 700

# 2) find search box via OCR and click it
$st0 = ShotOcr $hwnd
$box = $null
foreach ($ln in $st0.Lines) { if ($ln.Text -match '搜') { $box = $ln; break } }
if (-not $box) {
    Write-Output 'FAIL_NO_SEARCHBOX'
    foreach ($ln in $st0.Lines) { Write-Output ("OCR0: " + $ln.Text) }
    exit 1
}
$bx = @($box.X)[0]; $by = @($box.Y)[0]
ClickAt ($st0.RECT.Left + [double]$bx + 35) ($st0.RECT.Top + [double]$by + 10)

# 3) paste search term
if ($Search) { [System.Windows.Forms.Clipboard]::SetText($Search) }
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 1800

# 4) locate contact row: prefer the 'nickname' row, fallback any row containing search term
$st = ShotOcr $hwnd
$matched = $null
foreach ($ln in $st.Lines) { if ($ln.Text -match '昵') { $matched = $ln; break } }
if (-not $matched) {
    foreach ($ln in $st.Lines) {
        $yy = [double](@($ln.Y)[0])
        if ($yy -gt 120 -and $yy -lt 700 -and $Search -and $ln.Text -match $Search) { $matched = $ln; break }
    }
}
if (-not $matched) {
    Write-Output 'FAIL_NO_RESULT_ROW'
    foreach ($ln in $st.Lines) { Write-Output ("OCR1: " + $ln.Text) }
    exit 1
}
Write-Output ("RESULT_ROW: " + $matched.Text)
$ry = [double](@($matched.Y)[0]); $rx = [double](@($matched.X)[0])

# 5) click the contact row (retry once at a deeper offset if needed)
ClickAt ($st.RECT.Left + $rx + 40) ($st.RECT.Top + $ry + 12)
Start-Sleep -Milliseconds 1500
$st2 = ShotOcr $hwnd
$headerOk = $false
foreach ($ln in $st2.Lines) {
    $yy = [double](@($ln.Y)[0]); $xx = [double](@($ln.X)[0])
    if ($yy -gt 40 -and $yy -lt 220 -and $xx -gt 350 -and $HeaderFrag -and $ln.Text -match $HeaderFrag) { $headerOk = $true; break }
}
if (-not $headerOk) {
    Write-Output 'RETRY_ROW_CLICK'
    ClickAt ($st.RECT.Left + $rx + 150) ($st.RECT.Top + $ry + 12)
    Start-Sleep -Milliseconds 1500
    $st2 = ShotOcr $hwnd
    foreach ($ln in $st2.Lines) {
        $yy = [double](@($ln.Y)[0]); $xx = [double](@($ln.X)[0])
        if ($yy -gt 40 -and $yy -lt 220 -and $xx -gt 350 -and $HeaderFrag -and $ln.Text -match $HeaderFrag) { $headerOk = $true; break }
    }
}
Write-Output ("HEADER_OK: " + $headerOk)
if (-not $headerOk) {
    Write-Output 'FAIL_CHAT_NOT_CONFIRMED'
    foreach ($ln in $st2.Lines) { Write-Output ("OCR2: " + $ln.Text) }
    exit 1
}

# 7) click input area and paste file
ClickAt ($st2.RECT.Left + 1000) ($st2.RECT.Bottom - 130)
if ($Doc) {
    $fc = New-Object System.Collections.Specialized.StringCollection
    $fc.Add($Doc) | Out-Null
    [System.Windows.Forms.Clipboard]::SetFileDropList($fc)
}
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 2000

# 8) verify attached (fragment visible) then send with Enter
$st3 = ShotOcr $hwnd
$attached = $false
foreach ($ln in $st3.Lines) {
    if ($Frag -and $ln.Text -match $Frag) { $attached = $true }
    Write-Output ("OCR3: " + $ln.Text)
}
Write-Output ("ATTACHED: " + $attached)
[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
Start-Sleep -Milliseconds 1800

# 9) final verification: fragment still visible in chat area (sent bubble)
$st4 = ShotOcr $hwnd
$sent = $false
foreach ($ln in $st4.Lines) { if ($Frag -and $ln.Text -match $Frag) { $sent = $true } }
Write-Output ("SENT_CHECK: " + $sent)

# cleanup: restore window states
[WS3]::SetWindowPos($hwnd, [IntPtr](-2), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null
if ($TermFrag) {
    $t = [WS3]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WS3]::ShowWindow($t, 9) | Out-Null }
}
Write-Output 'DONE'
