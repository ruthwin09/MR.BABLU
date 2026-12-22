"""Read visible text locally without storing a screenshot."""
import subprocess
import base64

SCRIPT = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
function Await-Result($op,$type) {
 $m=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1 } | Select-Object -First 1
 $m.MakeGenericMethod($type).Invoke($null,@($op)).GetAwaiter().GetResult()
}
$stream=[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]::new()
$writer=[Windows.Storage.Streams.DataWriter,Windows.Storage.Streams,ContentType=WindowsRuntime]::new($stream)
$writer.WriteBytes([Convert]::FromBase64String([Console]::In.ReadToEnd()))
[void](Await-Result $writer.StoreAsync() ([uint32]))
$stream.Seek(0)
$decoder=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$d=Await-Result ($decoder::CreateAsync($stream)) $decoder
$b=Await-Result ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
$engine=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]::TryCreateFromUserProfileLanguages()
$result=Await-Result ($engine.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
[Console]::OutputEncoding=[Text.Encoding]::UTF8
[Console]::WriteLine(($result.Lines | ForEach-Object {$_.Text}) -join [Environment]::NewLine)
"""


def read(png):
    result = subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",SCRIPT],
                            input=base64.b64encode(png),capture_output=True,timeout=20,
                            creationflags=0x08000000)
    if result.returncode:
        raise RuntimeError("Windows OCR unavailable. Run Setup-Vision.cmd.")
    return result.stdout.decode("utf-8-sig").strip()
