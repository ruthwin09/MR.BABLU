# Only navigate a selected browser tab after checking Chrome's own address bar.
$ErrorActionPreference = 'Stop'
$target = $env:BABLU_YOUTUBE_URL
if ($target -cnotmatch '^https://www\.youtube\.com/(results\?search_query=|watch\?v=)') { exit 2 }
$windows = @(Get-Process -Name chrome -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowHandle -ne 0 })
if (!$windows) { exit 1 }
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Windows.Forms
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class BrowserWindow {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
"@
$element = [Windows.Automation.AutomationElement]
$scope = [Windows.Automation.TreeScope]
$types = [Windows.Automation.ControlType]
$tabCondition = [Windows.Automation.PropertyCondition]::new($element::ControlTypeProperty, $types::TabItem)
$walker = [Windows.Automation.TreeWalker]::ControlViewWalker

function Test-BrowserControl($control, $window, $kind) {
    $found = $false
    while ($null -ne $control) {
        if ($control.Current.ControlType -eq $types::Document) { return $false }
        if ($control.Current.ControlType -eq $kind) { $found = $true }
        if ([Windows.Automation.Automation]::Compare($control, $window)) { return $found }
        $control = $walker.GetParent($control)
    }
    return $false
}

# A Chrome process can own multiple windows. Prefer the foreground window.
$ids = @($windows | ForEach-Object { $_.Id })
$foreground = [BrowserWindow]::GetForegroundWindow()
$roots = $element::RootElement.FindAll($scope::Children, [Windows.Automation.Condition]::TrueCondition) |
    Where-Object { $_.Current.ProcessId -in $ids -and $_.Current.ClassName -eq 'Chrome_WidgetWin_1' } |
    Sort-Object { $_.Current.NativeWindowHandle -ne $foreground.ToInt64() }
foreach ($root in $roots) {
    $handle = [IntPtr]$root.Current.NativeWindowHandle
    $tabs = $root.FindAll($scope::Descendants, $tabCondition)
    foreach ($tab in $tabs) {
        if ($tab.Current.Name -notmatch '(^| - )YouTube(\s*[-,].*)?$') { continue }
        if (!(Test-BrowserControl $tab $root $types::Tab)) { continue }
        $window = $root.GetCurrentPattern([Windows.Automation.WindowPattern]::Pattern)
        if ($window.Current.WindowVisualState -eq 'Minimized') { $window.SetWindowVisualState('Normal') }
        [void][BrowserWindow]::SetForegroundWindow($handle)
        $selection = $tab.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern)
        $selection.Select()
        Start-Sleep -Milliseconds 140
        if (!$selection.Current.IsSelected -or [BrowserWindow]::GetForegroundWindow() -ne $handle) { continue }
        [Windows.Forms.SendKeys]::SendWait('^l')
        Start-Sleep -Milliseconds 100
        $bar = $element::FocusedElement
        if ($bar.Current.ControlType -ne $types::Edit -or !(Test-BrowserControl $bar $root $types::ToolBar)) { continue }
        $value = $bar.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern)
        if ($value.Current.Value -notmatch '^(https://)?(www\.|m\.)?youtube\.com(/|$)') { continue }
        if (!$selection.Current.IsSelected -or !$bar.Current.HasKeyboardFocus -or [BrowserWindow]::GetForegroundWindow() -ne $handle) { exit 1 }
        $value.SetValue($target)
        if ($value.Current.Value -cne $target -or !$bar.Current.HasKeyboardFocus -or !$selection.Current.IsSelected -or [BrowserWindow]::GetForegroundWindow() -ne $handle) { exit 1 }
        [Windows.Forms.SendKeys]::SendWait('{ENTER}')
        exit 0
    }
}
exit 1
