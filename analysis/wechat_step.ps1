# One-shot WeChat step: activate -> (topmost/move) -> (click) -> (paste) -> (keys) -> screenshot -> OCR -> title.
# Usage: wechat_step.ps1 [-Keys '^f'] [-Paste 'text'] [-File 'path.docx'] [-ClickX 400 -ClickY 700] [-Topmost] [-MoveX 200 -MoveY 100] [-MinTerm 'titlepart'] [-RestoreTerm 'titlepart'] [-Sleep 1200]
param([string]$Keys = '', [string]$Paste = '', [string]$File = '', [int]$ClickX = -1, [int]$ClickY = -1, [int]$Click2X = -1, [int]$Click2Y = -1, [switch]$Topmost, [int]$MoveX = -1, [int]$MoveY = -1, [string]$MinTerm = '', [string]$RestoreTerm = '', [int]$Sleep = 1200)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WChat {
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

$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output 'NO_WECHAT'; exit 1 }
$hwnd = $proc.MainWindowHandle

# activate WeChat
$fg = [WChat]::GetForegroundWindow()
$p1 = 0; $p2 = 0
[WChat]::GetWindowThreadProcessId($fg, [ref]$p1) | Out-Null
[WChat]::GetWindowThreadProcessId($hwnd, [ref]$p2) | Out-Null
[WChat]::AttachThreadInput($p1, $p2, $true) | Out-Null
[WChat]::BringWindowToTop($hwnd) | Out-Null
[WChat]::ShowWindow($hwnd, 9) | Out-Null
[WChat]::SetForegroundWindow($hwnd) | Out-Null
[WChat]::AttachThreadInput($p1, $p2, $false) | Out-Null
Start-Sleep -Milliseconds 700

# optional: minimize / restore the fullscreen terminal by title fragment
if ($MinTerm) {
    $t = [WChat]::FindByTitle($MinTerm)
    if ($t -ne [IntPtr]::Zero) { [WChat]::ShowWindow($t, 6) | Out-Null; Start-Sleep -Milliseconds 500 }
}
if ($RestoreTerm) {
    $t = [WChat]::FindByTitle($RestoreTerm)
    if ($t -ne [IntPtr]::Zero) { [WChat]::ShowWindow($t, 9) | Out-Null }
}

# optional: lift WeChat above fullscreen terminal (HWND_TOPMOST) and/or move it
if ($Topmost) {
    $flags = 0x0001  # SWP_NOSIZE
    if ($MoveX -lt 0 -or $MoveY -lt 0) { $flags = $flags -bor 0x0002 }  # SWP_NOMOVE
    [WChat]::SetWindowPos($hwnd, [IntPtr](-1), [Math]::Max(0, $MoveX), [Math]::Max(0, $MoveY), 0, 0, $flags) | Out-Null
    Start-Sleep -Milliseconds 400
}

# mouse click to activate WeChat (reliable against background-process focus limits)
if ($ClickX -ge 0 -and $ClickY -ge 0) {
    [WChat]::SetCursorPos($ClickX, $ClickY) | Out-Null
    Start-Sleep -Milliseconds 200
    [WChat]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null  # LEFTDOWN
    Start-Sleep -Milliseconds 80
    [WChat]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null  # LEFTUP
    Start-Sleep -Milliseconds 600
}

# clipboard + keys
if ($File) {
    $fc = New-Object System.Collections.Specialized.StringCollection
    $fc.Add($File) | Out-Null
    [System.Windows.Forms.Clipboard]::SetFileDropList($fc)
}
if ($Paste) { [System.Windows.Forms.Clipboard]::SetText($Paste) }
if ($Keys) { [System.Windows.Forms.SendKeys]::SendWait($Keys) }
Start-Sleep -Milliseconds $Sleep

# optional second click (e.g. first search-result row) after keys
if ($Click2X -ge 0 -and $Click2Y -ge 0) {
    [WChat]::SetCursorPos($Click2X, $Click2Y) | Out-Null
    Start-Sleep -Milliseconds 200
    [WChat]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 80
    [WChat]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 1000
}

# screenshot window rect
$r = New-Object WChat+RECT
[WChat]::GetWindowRect($hwnd, [ref]$r) | Out-Null
$w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
$bmp = New-Object System.Drawing.Bitmap($w, $h)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
$tmp = Join-Path $env:TEMP 'wxshot.png'
$bmp.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# OCR
$sf = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
$stream = Await ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) { Write-Output 'NO_OCR'; exit 1 }
$res = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])

$sb2 = New-Object System.Text.StringBuilder 256
[WChat]::GetWindowText($hwnd, $sb2, 256) | Out-Null
Write-Output "TITLE: $($sb2.ToString())"
Write-Output "RECT: $($r.Left),$($r.Top) $w x $h"
Write-Output '--- OCR ---'
foreach ($line in $res.Lines) { Write-Output $line.Text }
