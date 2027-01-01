# Run from project root. Reuse the Stage05 loop padding and filtering for all angles of light.
param([Parameter(Mandatory)][string]$Ffmpeg,
      [ValidatePattern('^[A-Za-z0-9]+$')][string]$RunId='LoopA',
      [ValidateSet('01_Dawn','02_Sunrise','04_Sunset','05_Night','Review')][string[]]$Jobs=@('01_Dawn','02_Sunrise','04_Sunset','05_Night','Review'))
$ErrorActionPreference='Stop'
$root="Cache/Stage06/$RunId"
$review='Previews/Stage06'
$labels=@('01_Dawn','02_Sunrise','03_Noon','04_Sunset','05_Night')
foreach ($job in $Jobs) {
    $sources=@()
    $labelsToRead=if ($job -eq 'Review') { $labels } else { @($job) }
    $dest="$review/${job}_1080p_Preview_768x432_${RunId}.mp4"
    if ($job -eq 'Review') { $dest="$review/Review_${RunId}.mp4" }
    if (Test-Path -LiteralPath $dest) { throw "Already exists $dest" }
    $graph=''
    $streams=''
    $i=0
    foreach ($name in $labelsToRead) {
        $dir="$root/$name"
        $stem=$name
        if ($name -eq '03_Noon') { $dir='Cache/Stage05/LoopB'; $stem='Noon' }
        $pattern="$dir/${stem}_%04d.png"
        $list="$root/${job}_${name}.ffconcat"
        if (Test-Path -LiteralPath $list) { throw "Already exists $list" }
        $sequence=@('ffconcat version 1.0')
        foreach ($f in @(191,192)+(1..192)+@(1,2,193)) {
            $path=$pattern.Replace('%04d',('{0:D4}' -f $f))
            $stream=[IO.File]::OpenRead((Resolve-Path -LiteralPath $path).Path)
            try {
                $header=[byte[]]::new(26)
                if ($stream.Read($header,0,26) -ne 26 -or [BitConverter]::ToString($header,16,10) -ne '00-00-03-00-00-00-01-B0-08-02') {
                    throw "Check $path"
                }
            } finally { $stream.Dispose() }
            if ($f -ne 193) { $sequence+="file '../../../$path'" }
        }
        Set-Content -LiteralPath $list -Value $sequence -Encoding ascii
        $sources+=@('-threads','2','-r','24','-f','concat','-safe','0','-i',$list)
        $graph+="[$i`:v]settb=1/24,setpts=N,scale=in_range=pc:out_range=tv:out_color_matrix=bt709," +
                 "format=yuv444p,atadenoise=s=5:0a=.018:0b=.04,trim=start_frame=2:end_frame=194," +
                 "setpts=N,format=yuv420p[p$i];"
        $streams+="[p$i]"
        $i++
    }
    $graph+=if ($job -eq 'Review') { $streams+'hstack=inputs=5:shortest=1[out]' } else { $streams+'null[out]' }
    & $Ffmpeg -nostdin -n -loglevel error @sources -filter_complex_threads 3 -filter_complex $graph -map '[out]' `
        -an -r 24 -frames:v 192 -c:v h264_nvenc -rc constqp -qp 10 -preset p5 -g 24 -bf 0 `
        -force_key_frames 'expr:gte(n,0)' -forced-idr 1 -colorspace bt709 -color_primaries bt709 `
        -color_trc bt709 -movflags +faststart $dest
    if ($LASTEXITCODE -ne 0) { throw "Encoding failed $dest" }
    Get-Item -LiteralPath $dest | Select-Object Name,Length
}
