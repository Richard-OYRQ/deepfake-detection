# Dump UIA element tree of WeChat main window (name / type / automationId), depth-limited
param([int]$MaxDepth = 6)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$proc = Get-Process | Where-Object { $_.ProcessName -eq 'Weixin' -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $proc) { Write-Output "NO_WECHAT_WINDOW"; exit 1 }
$root = [System.Windows.Automation.AutomationElement]::FromHandle($proc.MainWindowHandle)
function Walk($el, $depth) {
    if ($depth -gt $MaxDepth) { return }
    $name = $el.Current.Name
    $type = $el.Current.ControlType.ProgrammaticName
    $aid = $el.Current.AutomationId
    if ($name -or $aid) {
        Write-Output ("{0}[{1}] name='{2}' id='{3}'" -f ('  ' * $depth), $type, $name, $aid)
    }
    $children = $el.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
    foreach ($c in $children) { Walk $c ($depth + 1) }
}
Walk $root 0
