# Follow-up: search page already open with results. Click contact row -> attach file -> send.
param([string]$Doc = '', [string]$Frag = '')
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WS2 {
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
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
    [WS2]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds 200
    [WS2]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 80
    [WS2]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero) | Out-Null
    Start-Sleep -Milliseconds 700
}
function ShotOcr($hwnd) {
    $r = New-Object WS2+RECT
    [WS2]::GetWindowRect($hwnd, [ref]$r) | Out-Null
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
    $tmp = Join-Path $env:TEMP 'wxsend2.png'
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
    [WS2]::GetWindowText($hwnd, $sb, 256) | Out-Null
    return $sb.ToString()
}

[WS2]::SetProcessDPIAware() | Out-Null
$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output 'FAIL_NO_WECHAT'; exit 1 }
$hwnd = $proc.MainWindowHandle
[WS2]::SetForegroundWindow($hwnd) | Out-Null
Start-Sleep -Milliseconds 500

# 1) OCR: find bare contact row (contains the name, below the input area y>100)
$st = ShotOcr $hwnd
$matched = $null
foreach ($ln in $st.Lines) {
    if ($ln.Text -match '陽' -and [double](@($ln.Y)[0]) -gt 100) { $matched = $ln; break }
}
if (-not $matched) {
    Write-Output 'FAIL_NO_ROW'
    foreach ($ln in $st.Lines) { Write-Output ("OCR: " + $ln.Text) }
    exit 1
}
Write-Output ("ROW: y=$($matched.Y) x=$($matched.X) | " + $matched.Text)
$ry = [double](@($matched.Y)[0]); $rx = [double](@($matched.X)[0])

# 2) click the contact row, verify title
ClickAt ($st.RECT.Left + $rx + 40) ($st.RECT.Top + $ry + 12)
Start-Sleep -Milliseconds 1500
$t1 = GetTitle $hwnd
Write-Output "TITLE_AFTER_OPEN: $t1"
if ($t1 -notmatch '陽|阳') {
    Write-Output 'FAIL_WRONG_CHAT'
    $st2 = ShotOcr $hwnd
    foreach ($ln in $st2.Lines) { Write-Output ("OCR2: " + $ln.Text) }
    exit 1
}

# 3) click input area, paste file
$st3 = ShotOcr $hwnd
ClickAt ($st3.RECT.Left + 1000) ($st3.RECT.Bottom - 130)
if ($Doc) {
    $fc = New-Object System.Collections.Specialized.StringCollection
    $fc.Add($Doc) | Out-Null
    [System.Windows.Forms.Clipboard]::SetFileDropList($fc)
}
[System.Windows.Forms.SendKeys]::SendWait('^v')
Start-Sleep -Milliseconds 2000

# 4) verify attached then send
$st4 = ShotOcr $hwnd
$attached = $false
foreach ($ln in $st4.Lines) {
    if ($Frag -and $ln.Text -match $Frag) { $attached = $true }
    Write-Output ("OCR3: " + $ln.Text)
}
Write-Output ("ATTACHED: " + $attached)
[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
Start-Sleep -Milliseconds 1800
$st5 = ShotOcr $hwnd
$sent = $false
foreach ($ln in $st5.Lines) { if ($Frag -and $ln.Text -match $Frag) { $sent = $true } }
$t2 = GetTitle $hwnd
Write-Output ("SENT_CHECK: " + $sent + " | TITLE_FINAL: " + $t2)
