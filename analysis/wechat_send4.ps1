# Direct send to the currently open chat: verify header shows the target,
# click input, paste file, verify attachment, send.
param([string]$Doc = '', [string]$Frag = '', [string]$Header = '', [string]$TermFrag = '')
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WS4 {
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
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
    [WS4]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds 200
    [WS4]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 80
    [WS4]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 700
}
function ShotOcr($hwnd) {
    $r = New-Object WS4+RECT
    [WS4]::GetWindowRect($hwnd, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
    $tmp = Join-Path $env:TEMP 'wxsend4.png'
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

[WS4]::SetProcessDPIAware() | Out-Null
$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output 'FAIL_NO_WECHAT'; exit 1 }
$hwnd = $proc.MainWindowHandle

# clear the field
if ($TermFrag) {
    $t = [WS4]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WS4]::ShowWindow($t, 6) | Out-Null; Start-Sleep -Milliseconds 500 }
}
[WS4]::SetWindowPos($hwnd, [IntPtr](-1), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null
Start-Sleep -Milliseconds 400
[WS4]::SetForegroundWindow($hwnd) | Out-Null
Start-Sleep -Milliseconds 600

# 1) verify the open chat header matches the target
$st = ShotOcr $hwnd
$ok = $false
foreach ($ln in $st.Lines) {
    $yy = [double](@($ln.Y)[0]); $xx = [double](@($ln.X)[0])
    if ($yy -gt 40 -and $yy -lt 250 -and $xx -gt 350 -and $ln.Text -match $Header) { $ok = $true; break }
}
Write-Output ("HEADER_MATCH: " + $ok)
if (-not $ok) {
    Write-Output 'FAIL_HEADER'
    foreach ($ln in $st.Lines) { Write-Output ("OCR0: " + $ln.Text) }
    exit 1
}

# 2) click input area, paste file
ClickAt ($st.RECT.Left + 1000) ($st.RECT.Bottom - 130)
if ($Doc) {
    $fc = New-Object System.Collections.Specialized.StringCollection
    $fc.Add($Doc) | Out-Null
    [System.Windows.Forms.Clipboard]::SetFileDropList($fc)
}
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 2000

# 3) verify attachment
$st2 = ShotOcr $hwnd
$attached = $false
foreach ($ln in $st2.Lines) {
    if ($Frag -and $ln.Text -match $Frag) { $attached = $true }
    Write-Output ("OCR1: " + $ln.Text)
}
Write-Output ("ATTACHED: " + $attached)

# 4) send
[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
Start-Sleep -Milliseconds 1800

# 5) final verify: fragment visible in chat
$st3 = ShotOcr $hwnd
$sent = $false
foreach ($ln in $st3.Lines) { if ($Frag -and $ln.Text -match $Frag) { $sent = $true } }
Write-Output ("SENT_CHECK: " + $sent)

# cleanup
[WS4]::SetWindowPos($hwnd, [IntPtr](-2), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null
if ($TermFrag) {
    $t = [WS4]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WS4]::ShowWindow($t, 9) | Out-Null }
}
Write-Output 'DONE'
