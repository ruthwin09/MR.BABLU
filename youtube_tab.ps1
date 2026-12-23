# Only navigate a selected browser tab after checking Chrome's own address bar.
$ErrorActionPreference = 'Stop'
$target = $env:BABLU_YOUTUBE_URL
$searchMode = ![string]::IsNullOrEmpty($env:BABLU_SEARCH_TEXT) -and !$target
if (!$searchMode -and $target -cnotmatch '^https://www\.youtube\.com/(results\?search_query=|watch\?v=)') { exit 2 }
$windows = @(Get-Process -Name chrome -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowHandle -ne 0 })
if (!$windows) { exit 10 }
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
        if ($kind -ne $types::Document -and $control.Current.ControlType -eq $types::Document) { return $false }
        if ($control.Current.ControlType -eq $kind) { $found = $true }
        if ([Windows.Automation.Automation]::Compare($control, $window)) { return $found }
        $control = $walker.GetParent($control)
    }
    return $false
}

function Start-Search {
    # Search only the page controls of the verified Chrome tab.
    [Windows.Forms.SendKeys]::SendWait('{ESC}')
    $name = [Windows.Automation.PropertyCondition]::new($element::NameProperty, 'Search')
    $field = $button = $null
    for ($attempt = 0; $attempt -lt 12; $attempt++) {
        if (!$selection.Current.IsSelected -or [BrowserWindow]::GetForegroundWindow() -ne $handle) { exit 3 }
        $field = $button = $null
        foreach ($item in $root.FindAll($scope::Descendants, $name)) {
            $c = $item.Current
            if ($c.IsOffscreen -or !$c.IsEnabled -or !(Test-BrowserControl $item $root $types::Document)) { continue }
            if ($c.ControlType -eq $types::Button) { $button = $item }
            if ($c.ControlType -in @($types::Edit, $types::ComboBox) -and !$c.IsPassword) {
                $pattern = $null
                if ($item.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern, [ref]$pattern) -and !$pattern.Current.IsReadOnly) {
                    $field = $item
                    $inputValue = $pattern
                }
            }
        }
        if ($field -and $button) { break }
        Start-Sleep -Milliseconds 250
    }
    if (!$field -or !$button) { exit 4 }
    $invoke = $button.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern)
    $box = $field.Current.BoundingRectangle
    $btn = $button.Current.BoundingRectangle
    if ($box.Width -lt 20 -or $box.Height -lt 5 -or [Math]::Abs($box.Top - $btn.Top) -gt $box.Height) { exit 4 }
    if (!$selection.Current.IsSelected -or [BrowserWindow]::GetForegroundWindow() -ne $handle) { exit 3 }
    $field.SetFocus()
    Start-Sleep -Milliseconds 100
    $original = $inputValue.Current.Value
    $url = $value.Current.Value
    $coords = @($handle.ToInt64(), $box.Left, $box.Top, $box.Width, $box.Height)
    [Console]::WriteLine(($coords | ConvertTo-Json -Compress))
    $previous = $original
    $query = $env:BABLU_SEARCH_TEXT
    $chars = [Globalization.StringInfo]::GetTextElementEnumerator($query)
    $prefix = ''
    while ([Console]::ReadLine() -eq 'next') {
        if ([BrowserWindow]::GetForegroundWindow() -ne $handle -or !$selection.Current.IsSelected -or
            $value.Current.Value -cne $url -or !$field.Current.HasKeyboardFocus -or
            $inputValue.Current.Value -cne $previous) { exit 3 }
        if (!$chars.MoveNext()) {
            if ($previous -cne $query -or !$button.Current.IsEnabled -or $button.Current.IsOffscreen) { exit 3 }
            $invoke.Invoke()
            [Console]::WriteLine('done')
            exit 0
        }
        $prefix += $chars.GetTextElement()
        $inputValue.SetValue($prefix)
        $previous = $prefix
        # A browser may not expose a Win32 caret. Measure the last rendered
        # character via UI Automation without reading any page text.
        $reply = 'typed'
        try {
            $pattern = $null
            if ($field.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$pattern)) {
                $range = $pattern.DocumentRange
                $ends = [Windows.Automation.Text.TextPatternRangeEndpoint]
                $range.MoveEndpointByRange($ends::Start,$range,$ends::End)
                [void]$range.MoveEndpointByUnit($ends::Start,[Windows.Automation.Text.TextUnit]::Character,-1)
                $rects = $range.GetBoundingRectangles()
                if ($rects.Length -gt 0) {
                    $last = $rects[-1]
                    $xy = @($last.Right, ($last.Top + $last.Height/2))
                    $reply = 'typed ' + ($xy | ConvertTo-Json -Compress)
                }
            }
        } catch { $reply = 'typed' }
        [Console]::WriteLine($reply)
    }
    exit 3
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
        if ($tab.Current.Name -notmatch '(^| - |^\(\d+\) )YouTube(\s*[-,].*)?$') { continue }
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
        if ($searchMode) { Start-Search }
        $value.SetValue($target)
        if ($value.Current.Value -cne $target -or !$bar.Current.HasKeyboardFocus -or !$selection.Current.IsSelected -or [BrowserWindow]::GetForegroundWindow() -ne $handle) { exit 1 }
        [Windows.Forms.SendKeys]::SendWait('{ENTER}')
        exit 0
    }
}
exit 10
