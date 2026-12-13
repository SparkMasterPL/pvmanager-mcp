# Windows PowerShell, one read-only observation. No input from MCP.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$expected = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\IBC SOLAR AG\PV Manager\INT\Ibc.PVManager.Client.exe'
$apps = @(Get-Process -Name 'Ibc.PVManager.Client' -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowHandle -ne 0 -and $_.Path -eq $expected })
if ($apps.Count -ne 1) { throw 'Expected one installed PV Manager window.' }
$app = $apps[0]
$handle = $app.MainWindowHandle
$root = [System.Windows.Automation.AutomationElement]::FromHandle($handle)
if ($root.Current.ProcessId -ne $app.Id) { throw 'Window mismatch.' }
$cache = [System.Windows.Automation.CacheRequest]::new()
foreach ($key in @('ControlType','IsPassword','IsEnabled','IsOffscreen','ProcessId')) {
    $cache.Add([System.Windows.Automation.AutomationElement]::($key+'Property'))
}
$scope = $cache.Activate()
try {
    $items = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                           [System.Windows.Automation.Condition]::TrueCondition)
} finally { $scope.Dispose() }
if ($items.Count -gt 10000) { throw 'Too many controls.' }
$rows = foreach ($item in $items) {
    $c = $item.Cached
    if ($c.IsPassword -or $c.IsOffscreen -or $c.ProcessId -ne $app.Id) { continue }
    $kind = $c.ControlType.ProgrammaticName.Replace('ControlType.', '')
    if ($kind -notin @('Button','Edit','ComboBox','CheckBox','TabItem','DataItem','TreeItem','Text','RadioButton','Window')) { continue }
    $reading = ''
    if ($kind -ceq 'Text') {
        $label = $item.Current.Name
        if ($label -cmatch '^[-+]?[0-9]{1,9}([,.][0-9]{1,6})?\s{0,3}(kWp|Wp|kW|W|kWh|MWh|V|A|Hz|%)$') {
            $reading = $label -replace '\s',''
        }
    }
    @{kind=$kind;enabled=[bool]$c.IsEnabled;reading=$reading}
}
$app.Refresh()
if ($app.HasExited -or $app.MainWindowHandle -ne $handle) { throw 'Window changed.' }
@{rows=@($rows)} | ConvertTo-Json -Depth 4 -Compress
