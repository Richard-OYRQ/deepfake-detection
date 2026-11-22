# Search-only: minimize terminal, topmost WeChat, click search box, paste term,
# print all OCR lines with coordinates (DPI-aware). No result clicking.
param([string]$Search = '', [string]$TermFrag = '')
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WS5 {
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
    [WS5]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds 200
    [WS5]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 80
    [WS5]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 700
}
function ShotOcr($hwnd) {
    $r = New-Object WS5+RECT
    [WS5]::GetWindowRect($hwnd, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
    $tmp = Join-Path $env:TEMP 'wxsearch.png'
    $bmp.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    $sf = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
    $stream = Await ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    $res = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    return $r, $res
}

[WS5]::SetProcessDPIAware() | Out-Null
$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output 'FAIL_NO_WECHAT'; exit 1 }
$hwnd = $proc.MainWindowHandle
if ($TermFrag) {
    $t = [WS5]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WS5]::ShowWindow($t, 6) | Out-Null; Start-Sleep -Milliseconds 500 }
}
[WS5]::SetWindowPos($hwnd, [IntPtr](-1), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null
Start-Sleep -Milliseconds 400
[WS5]::SetForegroundWindow($hwnd) | Out-Null
Start-Sleep -Milliseconds 600

# locate + click search box
$r0, $res0 = ShotOcr $hwnd
$box = $null
foreach ($ln in $res0.Lines) { if ($ln.Text -match '搜') { $box = $ln; break } }
if (-not $box) { Write-Output 'FAIL_NO_SEARCHBOX'; exit 1 }
$bx = @($box.Words[0].BoundingRect.X)[0]; $by = @($box.Words[0].BoundingRect.Y)[0]
ClickAt ($r0.Left + [double]$bx + 35) ($r0.Top + [double]$by + 10)

# paste search term
if ($Search) { [System.Windows.Forms.Clipboard]::SetText($Search) }
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 1800

# print results with coordinates
$r1, $res1 = ShotOcr $hwnd
Write-Output "RECT: $($r1.Left),$($r1.Top)"
foreach ($ln in $res1.Lines) {
    $bb = $ln.Words[0].BoundingRect
    Write-Output ("x=$($bb.X) y=$($bb.Y) | " + $ln.Text)
}
