# Run from the project root. Display-space measurements and contact sheets only.
param([string]$RunId = 'Noon28', [string]$OutputId = $RunId)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$folder = (Resolve-Path -LiteralPath 'Previews/Stage03').Path
$cache = (Resolve-Path -LiteralPath 'Cache/Stage03').Path
$outputs = @("$folder/${OutputId}_Details.png", "$folder/${OutputId}_Layers.png", "$cache/${OutputId}_Difference8x.png")
foreach ($path in $outputs) { if (Test-Path -LiteralPath $path) { throw "Already exists $path" } }
function Read-ProofFrame([string]$File) {
    return [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath $File).Path)
}
$full = Read-ProofFrame "$folder/${RunId}_Main.png"
$layers = Read-ProofFrame "$folder/${RunId}_Composite.png"
$previous = Read-ProofFrame 'Previews/Stage02/Relief20_Main.png'
$photo = Read-ProofFrame 'Reference/Kelingking_Original.jpg'
foreach ($img in @($full,$layers,$previous)) {
    if ($img.Width -ne 1920 -or $img.Height -ne 1080) { throw 'Check preview dimensions' }
}
$fmt = [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
$box = [System.Drawing.Rectangle]::new(0,0,1920,1080)
function Read-ProofRgb($Frame) {
    $bits = $Frame.LockBits($box,[System.Drawing.Imaging.ImageLockMode]::ReadOnly,$fmt)
    try {
        if ($bits.Stride -ne 7680) { throw 'Unexpected stride' }
        $bytes = [byte[]]::new(8294400)
        [System.Runtime.InteropServices.Marshal]::Copy($bits.Scan0,$bytes,0,$bytes.Length)
        return ,$bytes
    } finally { $Frame.UnlockBits($bits) }
}
if (-not ('NoonError' -as [type])) {
Add-Type -TypeDefinition @'
using System;
public static class NoonError {
    public static double[] Measure(byte[] a,byte[] b, byte[] heat, int x0,int y0,int w,int h) {
        double sum=0, sq=0, n=w*h*3.0;
        int max=0, hot=0, px=0,py=0;
        int[] hist = new int[256];
        for (int y=y0;y<y0+h;y++) for(int x=x0;x<x0+w;x++){
            int off=(y*1920+x)*4;
            int delta=0;
            for(int k=0;k<3;k++){
                int d=Math.Abs(a[off+k]-b[off+k]);
                hist[d]++; sum+=d; sq+=d*d;
                if (d>max){max=d;px=x;py=y;}
                if (d>delta)delta=d;
                heat[off+k]=(byte)Math.Min(255,8*d);
            }
            heat[off+3]=255;
            if(delta>10)hot++;
        }
        int p99=0; double c=0;
        while(p99<255 && (c+=hist[p99])<n*.99)p99++;
        return new double[]{sum/n,Math.Sqrt(sq/n),p99,max,px,py,100.0*hot/(w*h)};
    }
}
'@
}
$a = Read-ProofRgb $full
$b = Read-ProofRgb $layers
$h = [byte[]]::new($a.Length)
$regions = @(
    @('Full',0,0,1920,1080),@('Stack',342,614,264,212),@('Waterline',653,750,303,178),
    @('Leaves',606,921,415,159),@('Far coast',1520,371,400,187),@('Reflection',919,603,479,237)
)
foreach ($reg in $regions) {
    $m = [NoonError]::Measure($a,$b,$h,$reg[1],$reg[2],$reg[3],$reg[4])
    [PSCustomObject]@{ Area=$reg[0]; MAE=[Math]::Round($m[0],4); RMS=[Math]::Round($m[1],4); P99=$m[2]; Max=$m[3]; X=$m[4]; Y=$m[5]; Above10Percent=[Math]::Round($m[6],4) }
}
$heat = [System.Drawing.Bitmap]::new(1920,1080,$fmt)
$ptr = $heat.LockBits($box,[System.Drawing.Imaging.ImageLockMode]::WriteOnly,$fmt)
[System.Runtime.InteropServices.Marshal]::Copy($h,0,$ptr.Scan0,$h.Length)
$heat.UnlockBits($ptr)
$heat.Save($outputs[2],[System.Drawing.Imaging.ImageFormat]::Png)
function Write-ProofText($ctx,$str,$x,$y,$size,$color,$family='Microsoft YaHei UI',$weight='Regular') {
    $font=[System.Drawing.Font]::new($family,[single]$size,[System.Drawing.FontStyle]$weight,[System.Drawing.GraphicsUnit]::Pixel)
    $ink=[System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml($color))
    $ctx.DrawString($str,$font,$ink,[single]$x,[single]$y)
    $ink.Dispose()
    $font.Dispose()
}
function Write-ProofSheet($path,$title,$subtitle,$heads,$images,$rows,$isPhoto) {
    $w=480
    $hh=232
    $sheet=[System.Drawing.Bitmap]::new(1560,(174+292*$rows.Count))
    $ctx=[System.Drawing.Graphics]::FromImage($sheet)
    $ctx.Clear([System.Drawing.ColorTranslator]::FromHtml('#0D1D22'))
    $ctx.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    Write-ProofText $ctx 'KELINGKING    /    03     +     NOON' 40 25 17 '#71D3C3' 'Segoe UI Semibold'
    Write-ProofText $ctx $title 37 54 34 '#FAF9F2' 'Microsoft YaHei UI' 'Bold'
    Write-ProofText $ctx $subtitle 42 112 17 '#B5CAC9'
    for ($j=0;$j -lt 3;$j++) {
        Write-ProofText $ctx $heads[$j] (40+500*$j) 155 20 '#ECF0ED' 'Microsoft YaHei UI' 'Bold'
    }
    for ($i=0;$i -lt $rows.Count;$i++) {
        $item=$rows[$i]
        $y=193+292*$i
        for ($j=0;$j -lt 3;$j++) {
            $x=40+500*$j
            $rect=[System.Drawing.Rectangle]::new($x,$y,$w,$hh)
            if ($isPhoto -and $j -eq 0) {
                $ctx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
                $ctx.DrawImage($images[$j],$rect,[single](($item[1]-32)/1.08),[single](($item[2]+108)/1.08),[single]($w/1.08),[single]($hh/1.08),[System.Drawing.GraphicsUnit]::Pixel)
            } else {
                $source=[System.Drawing.Rectangle]::new($item[1],$item[2],$w,$hh)
                $ctx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::NearestNeighbor
                $ctx.PixelOffsetMode=[System.Drawing.Drawing2D.PixelOffsetMode]::Half
                $ctx.DrawImage($images[$j],$rect,$source,[System.Drawing.GraphicsUnit]::Pixel)
                $ctx.PixelOffsetMode=[System.Drawing.Drawing2D.PixelOffsetMode]::Default
            }
        }
        Write-ProofText $ctx ('0'+($i+1)) 41 ($y+242) 17 '#71D3C3' 'Segoe UI Semibold'
        Write-ProofText $ctx $item[0] 78 ($y+240) 17 '#CEDBD6'
    }
    $sheet.Save($path,[System.Drawing.Imaging.ImageFormat]::Png)
    $ctx.Dispose()
    $sheet.Dispose()
}
$details=@(
    @('孤岩与水道    /    迎浪面碎浪、背浪面湿岩',244,587),
    @('主崖    /    石灰岩层理、雨蚀沟槽与坡面灌丛',557,484),
    @('月牙湾    /    浅滩折射、深水过渡与沙面回流',641,772),
    @('前景    /    透光叶片与枝梢',1398,847),
    @('远岸    /    海平线、空气透视与海面细纹',1382,325)
)
$checks=@(
    @('孤岩水道与崖脚反射',252,590),@('崖下阴影、沙滩与浅水',621,743),
    @('前景细枝与沙面交界',588,848),@('远岸与海平线',1440,333)
)
Write-ProofSheet $outputs[0] '正午材质对照' '两版渲染均为原尺寸裁切。横幅照片按已确认的构图等比对齐，前景取景与原照略有不同。' @('参考照片','第二阶段    /    建模预览','第三阶段    /    正午材质') @($photo,$previous,$full) $details $true
Write-ProofSheet $outputs[1] '完整渲染与五层合成' '第 1 帧，主机位，1920 × 1080。右列为显示图像各色通道的绝对差值，放大 8 倍。黑色表示相同。' @('Cycles 完整渲染','Blender 五层合成','差值    × 8') @($full,$layers,$heat) $checks $false
foreach ($img in @($photo,$previous,$full,$layers,$heat)) { $img.Dispose() }
