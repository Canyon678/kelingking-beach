# Run from the project root. Inspect the five display-referred previews, never change them.
param([ValidatePattern('^[A-Za-z0-9_-]+$')][string]$RunId='Review')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$folder = (Resolve-Path -LiteralPath 'Previews/Stage04').Path
$cache = (Resolve-Path -LiteralPath 'Cache/Stage04').Path
$sheetPath = "$folder/${RunId}.png"
$overlayPath = "$cache/${RunId}_Overlay.png"
foreach ($file in $sheetPath,$overlayPath) {
    if (Test-Path -LiteralPath $file) {throw "Output exists $file"}
}
if (-not ('LightProof' -as [type])) {
Add-Type -TypeDefinition @'
using System;
public static class LightProof {
    public static byte[] Gray(byte[] input, int[] sum) {
        byte[] gray=new byte[input.Length];
        for(int j=0;j<input.Length;j+=4) {
            int y=(int)Math.Round(.2126*input[j+2]+.7152*input[j+1]+.0722*input[j]);
            sum[j/4]+=y;
            gray[j]=gray[j+1]=gray[j+2]=(byte)y;
            gray[j+3]=255;
        }
        return gray;
    }
    public static byte[] Overlay(int[] sum) {
        byte[] mean=new byte[sum.Length*4];
        for(int j=0;j<sum.Length;j++){
            mean[4*j]=mean[4*j+1]=mean[4*j+2]=(byte)((sum[j]+2)/5);
            mean[4*j+3]=255;
        }
        return mean;
    }
    public static double Sample(byte[] g,int x0,int y0,int w,int h) {
        double v=0;
        for(int y=y0;y<y0+h;y++) for(int x=x0;x<x0+w;x++)
            v+=g[4*(y*1920+x)];
        return Math.Round(v/(w*h),1);
    }
}
'@
}
$rect = [System.Drawing.Rectangle]::new(0,0,1920,1080)
$fmt = [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
function New-CheckBitmap([byte[]]$Bytes) {
    $img=[System.Drawing.Bitmap]::new(1920,1080,$fmt)
    $lock=$img.LockBits($rect,[System.Drawing.Imaging.ImageLockMode]::WriteOnly,$fmt)
    try {[System.Runtime.InteropServices.Marshal]::Copy($Bytes,0,$lock.Scan0,$Bytes.Length)}
    finally {$img.UnlockBits($lock)}
    return $img
}
$sheet=[System.Drawing.Bitmap]::new(2320,1190)
$ctx=[System.Drawing.Graphics]::FromImage($sheet)
$ctx.Clear([System.Drawing.ColorTranslator]::FromHtml('#101517'))
$ctx.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$ctx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$ctx.PixelOffsetMode=[System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
function Write-Label($text,$x,$y,$size,$hex,$face='Microsoft YaHei UI',$style='Regular'){
    $font=[System.Drawing.Font]::new($face,[single]$size,$style,[System.Drawing.GraphicsUnit]::Pixel)
    $brush=[System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml($hex))
    $ctx.DrawString($text,$font,$brush,[single]$x,[single]$y)
    $font.Dispose()
    $brush.Dispose()
}
Write-Label '精灵坠崖' 44 24 40 '#F2F0E9' 'Microsoft YaHei UI' 'Bold'
Write-Label 'K E L I N G K I N G    B E A C H     /     0 4' 255 43 21 '#EBC68C' 'Segoe UI Semibold'
Write-Label '五时段光照对照      /      1920 × 1080      /      CYCLES' 1710 39 22 '#BBC8C7'
$names='Dawn','Sunrise','Noon','Sunset','Night'
$labels='黎明','日出','正午','日落','夜晚'
$sum=[int[]]::new(1920*1080)
$html=Get-Content -LiteralPath "$folder/index.html" -Raw -Encoding UTF8
$stats=for ($i=0;$i -lt 5;$i++){
    $name = '0'+($i+1)+'_'+$names[$i]+'.png'
    if (-not $html.Contains("'$name'")) {throw "Missing HTML reference $name"}
    $file = Join-Path $folder $name
    $header = [BitConverter]::ToString([IO.File]::ReadAllBytes($file),0,26)
    if ($header -ne '89-50-4E-47-0D-0A-1A-0A-00-00-00-0D-49-48-44-52-00-00-07-80-00-00-04-38-10-02') {throw "Invalid header $name"}
    $frame=[System.Drawing.Bitmap]::new($file)
    $lock=$frame.LockBits($rect,[System.Drawing.Imaging.ImageLockMode]::ReadOnly,$fmt)
    $buf=[byte[]]::new(8294400)
    try {
        if($lock.Stride -ne 7680){throw "Stride $name"}
        [System.Runtime.InteropServices.Marshal]::Copy($lock.Scan0,$buf,0,$buf.Length)
    } finally {$frame.UnlockBits($lock)}
    $gray=[LightProof]::Gray($buf,$sum)
    $x=48+448*$i
    $ctx.DrawImage($frame,[System.Drawing.Rectangle]::new($x,105,432,243))
    Write-Label ('0'+($i+1)) $x 371 20 '#98B9BA' 'Segoe UI Semibold'
    Write-Label $labels[$i] ($x+41) 361 28 '#ECEFE8' 'Microsoft YaHei UI' 'Bold'
    Write-Label $names[$i].ToUpperInvariant() ($x+126) 371 20 '#AAB7B6' 'Segoe UI'
    if ($i -eq 1 -or $i -eq 3) {
        $mono=New-CheckBitmap $gray
        $ctx.DrawImage($mono,[System.Drawing.Rectangle]::new((48+1120*(($i-1)/2)),490,1104,621))
        $mono.Dispose()
    }
    $frame.Dispose()
    [PSCustomObject]@{
        Period=$names[$i]
        Crown=[LightProof]::Sample($gray,731,530,55,45)
        Cliff=[LightProof]::Sample($gray,813,561,83,39)
        Beach=[LightProof]::Sample($gray,682,854,38,59)
        SunsetPath=[LightProof]::Sample($gray,1163,430,52,198)
        MoonPath=[LightProof]::Sample($gray,505,460,53,110)
        OpenSea=[LightProof]::Sample($gray,991,455,65,108)
    }
}
$stats | Format-Table -AutoSize
if ($stats[1].Cliff -le $stats[3].Cliff -or $stats[3].SunsetPath -le $stats[1].SunsetPath -or $stats[4].MoonPath -le $stats[4].OpenSea) {throw 'Inspect light directions'}
$line=[System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml('#354144'),1)
$ctx.DrawLine($line,48,422,2272,422)
$line.Dispose()
Write-Label '日出    /    崖顶受光，沙湾落在阴影里' 44 438 25 '#A7D2D4'
Write-Label '日落    /    山脊逆光，反光带落在开阔海面' 1164 438 25 '#EBC68C'
Write-Label '黑白对照      ·      两张图取自同一机位、同一帧，保留各自曝光。' 44 1132 21 '#A9B7B6'
Write-Label '19.96875 mm      /      168 m      /      FRAME  001' 1814 1134 20 '#A9B7B6' 'Segoe UI'
$overlay=New-CheckBitmap ([LightProof]::Overlay($sum))
$overlay.Save($overlayPath,[System.Drawing.Imaging.ImageFormat]::Png)
$overlay.Dispose()
$ctx.Dispose()
$sheet.Save($sheetPath,[System.Drawing.Imaging.ImageFormat]::Png)
$sheet.Dispose()
Get-Item -LiteralPath $sheetPath,$overlayPath | Select-Object Name,Length
