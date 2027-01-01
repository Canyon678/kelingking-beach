# Run from the project root just before Queue.py. Read-only device and file telemetry.
param(
    [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9]+$')][string]$RunId,
    [Parameter(Mandatory)][int]$BlenderPid,
    [Parameter(Mandatory)][string]$SessionTemp,
    [ValidatePattern('^[A-Za-z0-9]+$')][string]$Segment
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path './Cache/Stage07').Path
$events = Join-Path $root "$RunId/samples.jsonl"
$prefix = if ($Segment) { "$RunId.$Segment" } else { $RunId }
$gpu = Join-Path $root "$prefix.gpu.csv"
$proc = Join-Path $root "$prefix.memory.csv"
$before = if (Test-Path $events) { (Get-Item $events).Length } else { 0 }
if ((Test-Path $gpu) -or (Test-Path $proc)) { throw 'Use a new segment or run name' }
if ((Get-Process -Id $BlenderPid).ProcessName -ne 'blender') { throw 'Check process' }
if (-not (Test-Path (Split-Path -Parent $SessionTemp.TrimEnd('\')) -PathType Container)) { throw 'Check temp volume' }
$monitor = Start-Process -FilePath (Get-Command nvidia-smi.exe).Source -WindowStyle Hidden -PassThru -ArgumentList @(
    '--query-gpu=timestamp,memory.used,memory.total,utilization.gpu','--format=csv,noheader,nounits','-lms','200'
) -RedirectStandardOutput $gpu
$counter = "\GPU Process Memory(pid_${BlenderPid}_*)\Dedicated Usage"
$writer = [IO.StreamWriter]::new($proc,$false)
$writer.AutoFlush = $true
try {
    $writer.WriteLine('epoch_ms,dedicated_bytes,temp_bytes,free_c,free_d,working_set,private_bytes')
    Get-Counter -Counter $counter -SampleInterval 1 -MaxSamples 3600 | ForEach-Object {
        $now = [DateTimeOffset]::Now.ToUnixTimeMilliseconds()
        $dedicated = ($_.CounterSamples | Measure-Object -Property CookedValue -Maximum).Maximum
        $bytes = 0
        if (Test-Path -LiteralPath $SessionTemp -PathType Container) {
            $bytes = (Get-ChildItem -LiteralPath $SessionTemp -Recurse -File -ErrorAction SilentlyContinue |
                Measure-Object -Property Length -Sum).Sum
        }
        $app = Get-Process -Id $BlenderPid
        $writer.WriteLine((@($now,[long]$dedicated,[long]$bytes,[IO.DriveInfo]::new('C').AvailableFreeSpace,
            [IO.DriveInfo]::new('D').AvailableFreeSpace,$app.WorkingSet64,$app.PrivateMemorySize64) -join ','))
        if ((Test-Path $events) -and ((Get-Item $events).Length -gt $before) -and
            ((Get-Content -LiteralPath $events -Tail 1) -match '"event": "(done|error|paused)"')) {
            $true
        }
    } | Select-Object -First 1 | Out-Null
} finally {
    $writer.Dispose()
    if (-not $monitor.HasExited) { $monitor.Kill() }
}
Get-Item $gpu,$proc | Select-Object Name,Length
