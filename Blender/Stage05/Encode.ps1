# Project root. Supply a local FFmpeg executable with NVENC. Exclude test frame 193.
param([Parameter(Mandatory)][string]$Ffmpeg,
      [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9]+$')][string]$RunId)
$ErrorActionPreference = 'Stop'
$inputFolder = "Cache/Stage05/$RunId"
$source = "$inputFolder/Noon_%04d.png"
$dest = "Previews/Stage05/03_Noon_1080p_Preview_768x432_${RunId}.mp4"
if (Test-Path $dest) { throw "Choose an unused destination, $dest already exists" }
foreach ($n in 1..193) {
    $path = Join-Path $inputFolder ('Noon_{0:D4}.png' -f $n)
    $stream = [IO.File]::OpenRead((Resolve-Path $path).Path)
    try {
        $header = [byte[]]::new(26)
        if ($stream.Read($header,0,26) -ne 26 -or [BitConverter]::ToString($header,16,10) -ne '00-00-03-00-00-00-01-B0-08-02') {
            throw "Expected 768x432 RGB8, check $path"
        }
    } finally { $stream.Dispose() }
}
# Mirror the looping timeline on both sides of the five-frame temporal filter.
# Reject high differences at moving edges. No interpolation or time remap.
$graph = '[0:v]trim=end_frame=2,setpts=PTS-STARTPTS[tail];' +
         '[1:v]trim=end_frame=192,setpts=PTS-STARTPTS[loop];' +
         '[2:v]trim=end_frame=2,setpts=PTS-STARTPTS[head];' +
         '[tail][loop][head]concat=n=3:v=1:a=0,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,' +
         'format=yuv444p,atadenoise=s=5:0a=.018:0b=.04,trim=start_frame=2:end_frame=194,' +
         'setpts=N/(24*TB),format=yuv420p[out]'
& $Ffmpeg -nostdin -n -loglevel warning -framerate 24 -start_number 191 -i $source `
    -framerate 24 -start_number 1 -i $source -framerate 24 -start_number 1 -i $source `
    -filter_complex $graph -map '[out]' -an -r 24 -frames:v 192 -c:v h264_nvenc -rc constqp `
    -qp 10 -preset p5 -g 24 -bf 0 -force_key_frames 'expr:gte(n,0)' -forced-idr 1 `
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 `
    -movflags +faststart $dest
if ($LASTEXITCODE -ne 0) { throw 'Encoding failed' }
Get-Item -LiteralPath $dest | Select-Object FullName,Length
