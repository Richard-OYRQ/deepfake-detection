# Multi-file WeChat send using PrintWindow OCR (works without desktop capture).
# Usage: wechat_send_multi.ps1 -Docs 'f1.docx,f2.docx' -Frags '摘要,汇报,消融' -RowMatch '谦' -HeaderMatch '爸'
param([string]$Docs = '', [string]$Frags = '', [string]$RowMatch = '', [string]$HeaderMatch = '', [string]$TermFrag = '')
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WPM {
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdc, uint flags);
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
    [WPM]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds 200
    [WPM]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 80
    [WPM]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 700
}
function PwOcr($hwnd) {
    $r = New-Object WPM+RECT
    [WPM]::GetWindowRect($hwnd, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    if ($w -le 0 -or $h -le 0) { return $null }
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    $ok = [WPM]::PrintWindow($hwnd, $hdc, 2)
    $g.ReleaseHdc($hdc)
    if (-not $ok) { $g.Dispose(); $bmp.Dispose(); return $null }
    $tmp = Join-Path $env:TEMP 'wxm.png'
    $bmp.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    $sf = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
    $stream = Await ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    $res = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $lines = @()
    foreach ($ln in $res.Lines) {
        $bb = $ln.Words[0].BoundingRect
        $lines += , @{ Text = $ln.Text; X = $bb.X; Y = $bb.Y }
    }
    return @{ RECT = $r; Lines = $lines }
}

[WPM]::SetProcessDPIAware() | Out-Null
$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output 'FAIL_NO_WECHAT'; exit 1 }
$hwnd = $proc.MainWindowHandle

if ($TermFrag) {
    $t = [WPM]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WPM]::ShowWindow($t, 6) | Out-Null; Start-Sleep -Milliseconds 400 }
}
[WPM]::ShowWindow($hwnd, 9) | Out-Null
[WPM]::SetWindowPos($hwnd, [IntPtr](-1), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null
Start-Sleep -Milliseconds 400
[WPM]::SetForegroundWindow($hwnd) | Out-Null
Start-Sleep -Milliseconds 600

# 1) find target row in list, click it
$st = PwOcr $hwnd
if (-not $st) { Write-Output 'FAIL_PW'; exit 1 }
$row = $null
foreach ($ln in $st.Lines) {
    $yy = [double](@($ln.Y)[0]); $xx = [double](@($ln.X)[0])
    if ($yy -gt 40 -and $yy -lt 120 -and $xx -gt 350 -and $ln.Text -match $RowMatch) { $row = $ln; break }
}
if (-not $row) {
    Write-Output 'FAIL_NO_ROW'
    foreach ($ln in $st.Lines) { Write-Output ("OCR0: " + $ln.Text) }
    exit 1
}
Write-Output ("ROW: " + $row.Text)
$ry = [double](@($row.Y)[0]); $rx = [double](@($row.X)[0])
ClickAt ($st.RECT.Left + $rx + 30) ($st.RECT.Top + $ry + 10)
Start-Sleep -Milliseconds 1500

# 2) verify chat header
$st2 = PwOcr $hwnd
$hdrOk = $false
foreach ($ln in $st2.Lines) {
    $yy = [double](@($ln.Y)[0]); $xx = [double](@($ln.X)[0])
    if ($yy -gt 30 -and $yy -lt 200 -and $xx -gt 350 -and $ln.Text -match $HeaderMatch) { $hdrOk = $true; break }
}
Write-Output ("HEADER_OK: " + $hdrOk)
if (-not $hdrOk) {
    Write-Output 'FAIL_HEADER'
    foreach ($ln in $st2.Lines) { Write-Output ("OCR1: " + $ln.Text) }
    exit 1
}

# 3) click input, paste files
ClickAt ($st2.RECT.Left + 1000) ($st2.RECT.Bottom - 130)
$fc = New-Object System.Collections.Specialized.StringCollection
foreach ($d in ($Docs -split ',')) { if ($d.Trim()) { $fc.Add($d.Trim()) | Out-Null } }
[System.Windows.Forms.Clipboard]::SetFileDropList($fc)
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 2500

# 4) verify attachments
$st3 = PwOcr $hwnd
$fragList = @($Frags -split ',')
$found = 0
foreach ($ln in $st3.Lines) {
    foreach ($f in $fragList) { if ($f.Trim() -and $ln.Text -match $f.Trim()) { $found++ } }
    Write-Output ("OCR2: " + $ln.Text)
}
Write-Output ("ATTACH_FOUND: " + $found + "/" + $fragList.Count)

# 5) send
[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
Start-Sleep -Milliseconds 2000

# 6) verify sent
$st4 = PwOcr $hwnd
$sent = 0
foreach ($ln in $st4.Lines) {
    foreach ($f in $fragList) { if ($f.Trim() -and $ln.Text -match $f.Trim()) { $sent++ } }
}
Write-Output ("SENT_CHECK: " + $sent)

# cleanup
[WPM]::SetWindowPos($hwnd, [IntPtr](-2), 0, 0, 0, 0, 0x0001 -bor 0x0002) | Out-Null
if ($TermFrag) {
    $t = [WPM]::FindByTitle($TermFrag)
    if ($t -ne [IntPtr]::Zero) { [WPM]::ShowWindow($t, 9) | Out-Null }
}
Write-Output 'DONE'
