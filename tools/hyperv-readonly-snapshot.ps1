# Windows local-only ADP-16 collector. No remote session, arbitrary query,
# management command, credential, scheduling or transfer logic.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Profile)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$parts = $Profile.Split('@')
if ($parts.Count -ne 4 -or $parts[0] -cnotmatch '^[A-Z][A-Z0-9_]{0,31}$' -or
    $parts[1] -cnotin @('vm','host','node') -or $parts[3] -cnotmatch '^[A-Z0-9_]{1,24}$') {
    throw 'Invalid Hyper-V profile.'
}
$kind = $parts[1]
$resource = $parts[2]
$localName = [Environment]::MachineName.ToLowerInvariant()
if ($localName -cnotmatch '^[a-z0-9][a-z0-9.-]{0,127}$') { throw 'Invalid local name.' }
if ($kind -ne 'vm' -and $resource -cne $localName) { throw 'Local resource required.' }
$wall = [DateTimeOffset]::UtcNow
$timer = [Diagnostics.Stopwatch]::StartNew()
$values = [ordered]@{resource_state=$null;cpu_percent=$null;cpu_count=$null;memory_mib=$null}
switch -CaseSensitive ($kind) {
    'vm' {
        $id = [Guid]::Empty
        if (-not [Guid]::TryParseExact($resource,'D',[ref]$id) -or $id.ToString('D') -cne $resource) {
            throw 'Invalid VM identity.'
        }
        $rows = @(Hyper-V\Get-VM -Id $id -ErrorAction Stop)
        if ($rows.Count -ne 1 -or $rows[0].Id.ToString('D') -cne $resource) { throw 'VM identity mismatch.' }
        $vm = $rows[0]
        $state = [string]$vm.State
        if ($state -cnotin @('Running','Off','Paused','Saved','Critical')) { throw 'Unconfirmed VM state.' }
        $values.resource_state = $state
        if ($state -ceq 'Running' -and $null -ne $vm.CPUUsage) { $values.cpu_percent = [double]$vm.CPUUsage }
        if ($null -ne $vm.ProcessorCount) { $values.cpu_count = [int]$vm.ProcessorCount }
        if ($null -ne $vm.MemoryAssigned) { $values.memory_mib = [math]::Round(([double]$vm.MemoryAssigned / 1MB),3) }
    }
    'host' {
        $rows = @(Hyper-V\Get-VMHost -ErrorAction Stop)
        if ($rows.Count -ne 1) { throw 'Local Hyper-V host unavailable.' }
        $system = @(CimCmdlets\Get-CimInstance -ClassName Win32_ComputerSystem -ErrorAction Stop)
        if ($system.Count -ne 1 -or ([string]$system[0].Name).ToLowerInvariant() -cne $localName) {
            throw 'Local host identity mismatch.'
        }
        $values.resource_state = 'Available'
        $values.cpu_count = [int]$system[0].NumberOfLogicalProcessors
        $values.memory_mib = [math]::Round(([double]$system[0].TotalPhysicalMemory / 1MB),3)
    }
    'node' {
        $rows = @(FailoverClusters\Get-ClusterNode -Name $localName -ErrorAction Stop)
        if ($rows.Count -ne 1 -or ([string]$rows[0].Name).ToLowerInvariant() -cne $resource) {
            throw 'Local cluster node identity mismatch.'
        }
        $state = [string]$rows[0].State
        if ($state -cnotin @('Up','Down','Paused')) { throw 'Unconfirmed cluster node state.' }
        $values.resource_state = $state
    }
}
$timer.Stop()
$end = [DateTimeOffset]::UtcNow
$ms = $timer.Elapsed.TotalMilliseconds
if ($ms -gt 10000 -or [math]::Abs(($end-$wall).TotalMilliseconds-$ms) -gt 1000) {
    throw 'Query exceeded observation duration or clock consistency bound.'
}
# The caller must enforce a process deadline independently, check exit status,
# encode UTF-8 without BOM and publish atomically via its authorized handoff.
[ordered]@{
    host=$localName
    profile=$Profile
    observed_at=($end.ToUnixTimeMilliseconds()/1000.0)
    duration_ms=[math]::Round($ms,3)
    values=$values
} | ConvertTo-Json -Depth 4 -Compress
