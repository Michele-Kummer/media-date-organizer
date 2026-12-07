<#
.SYNOPSIS
Reads the text in pictures with the OCR built into Windows.
.DESCRIPTION
Takes a UTF-8 file listing one picture path per line and writes one JSON line
per picture to standard output: {"path": ..., "text": ...} or
{"path": ..., "error": ...}. Runs entirely on this PC.
Needs Windows PowerShell 5.1 (powershell.exe), which can load WinRT types.
#>
param([Parameter(Mandatory)][string]$ListFile)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics, ContentType = WindowsRuntime]

$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1

function Wait-Async($op, [Type]$type) {
    $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
    $task.Wait() | Out-Null
    $task.Result
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) {
    [Console]::Error.WriteLine('No OCR language is installed in Windows.')
    exit 3
}
$max = [Windows.Media.Ocr.OcrEngine]::MaxImageDimension

foreach ($path in [IO.File]::ReadAllLines($ListFile, [Text.Encoding]::UTF8)) {
    if (-not $path) { continue }
    try {
        $file = Wait-Async ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
        $stream = Wait-Async ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
        try {
            $decoder = Wait-Async ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
            $w = $decoder.PixelWidth; $h = $decoder.PixelHeight
            if ($w -gt $max -or $h -gt $max) {
                # A tall phone screenshot is over the limit: scale it to fit
                $scale = [Math]::Min($max / $w, $max / $h)
                $transform = [Windows.Graphics.Imaging.BitmapTransform]::new()
                $transform.ScaledWidth = [uint32][Math]::Floor($w * $scale)
                $transform.ScaledHeight = [uint32][Math]::Floor($h * $scale)
                $bitmap = Wait-Async ($decoder.GetSoftwareBitmapAsync(
                    [Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8,
                    [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied, $transform,
                    [Windows.Graphics.Imaging.ExifOrientationMode]::RespectExifOrientation,
                    [Windows.Graphics.Imaging.ColorManagementMode]::DoNotColorManage)) ([Windows.Graphics.Imaging.SoftwareBitmap])
            } else {
                $bitmap = Wait-Async ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
            }
            $result = Wait-Async ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            $text = ($result.Lines | ForEach-Object { $_.Text }) -join "`n"
            [Console]::WriteLine((@{ path = $path; text = $text } | ConvertTo-Json -Compress))
        } finally {
            $stream.Dispose()
        }
    } catch {
        $e = $_.Exception
        while ($e.InnerException) { $e = $e.InnerException }
        $msg = "$($e.Message)".Trim()
        if ($e.HResult -eq 0x88982F50 -or $e.HResult -eq 0x88982F07) {
            # WINCODEC_ERR_COMPONENTNOTFOUND or WINCODEC_ERR_UNKNOWNIMAGEFORMAT
            $msg = 'Windows cannot open this as a picture (a HEIC or WebP needs the HEIF or WebP Image Extensions from the Microsoft Store)'
        }
        [Console]::WriteLine((@{ path = $path; error = $msg } | ConvertTo-Json -Compress))
    }
}
