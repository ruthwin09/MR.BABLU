$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
function Wait-Result($operation,$type) {
    $method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1 } | Select-Object -First 1
    $task=$method.MakeGenericMethod($type).Invoke($null,@($operation))
    $task.GetAwaiter().GetResult()
}
$r=[Windows.Media.SpeechRecognition.SpeechRecognizer,Windows.Media.SpeechRecognition,ContentType=WindowsRuntime]::new()
$commands=[string[]]@('hey bablu','hey babloo','hey bub lu','hey bab loo','open chrome','open google chrome','open browser','open youtube','open google','open github','open gmail','open calculator','open notepad','open paint','go to sleep','cancel','confirm','quit bablu','what time is it','list reminders','help','type hello','type hello world','type thank you','read my screen','remind me in ten seconds to drink water','remind me in five minutes to study','remind me at three PM to study')
$commands += @('what is your name','what''s your name','who are you','tell me your name','hello','hi','how are you','what can you do','are you working','what is the capital of India','what is artificial intelligence','are you listening','which model are you using')
$commands += @('stop listening','stop listening bablu','pause listening','stop','sleep','hide bablu','hide','take a nap','exit bablu')
$commands += @('what day is it','what is the date','open youtube in chrome','open gmail in chrome','open github in chrome')
$commands += @('show ufo','test ufo','ufo demo','open dashboard','open bablu dashboard')
$commands += @('speech status','microphone status','vision status','click the search box','click the address bar','drag the slider to the right')
$commands += @('open chrome browser','open google chrome browser','open the browser','open the chrome browser','launch chrome','launch google chrome','start chrome','open up chrome','please open chrome','can you open chrome','could you open chrome','open chrome please','open chrome for me','open google chrome for me','open youtube please','launch youtube','start youtube','open a browser')
$commands += @('tell me the time','what is the time','what''s the time','tell me your name','what should I call you','what is today''s date')
foreach ($app in 'chrome','google chrome','youtube','gmail','google','github','notepad','calculator','paint') {
    foreach ($prefix in 'please open','can you open','could you open','launch','start','open up','can you please open') {
        $commands += "$prefix $app"
    }
}
$commands += @('I need to check my emails','check my inbox','show me my inbox','I want to take notes','I need a calculator','take a note','I need to check my mail','read my mail','can you check my email')
$commands += @('search for errors and fix it','check my code','fix my code','find bugs in my code','analyse my screen','explain my screen')
$commands += [string[]]@($commands[4..($commands.Length-1)] | ForEach-Object { "hey bablu $_" })
$commands += @('hey bob loo','hey bub loo','hey bab lu','hey bob lu','hey bubble')
$commands = [string[]]($commands | Select-Object -Unique)
$c=[Windows.Media.SpeechRecognition.SpeechRecognitionListConstraint,Windows.Media.SpeechRecognition,ContentType=WindowsRuntime]::new([string[]]$commands)
$interface=[Windows.Media.SpeechRecognition.ISpeechRecognitionConstraint,Windows.Media.SpeechRecognition,ContentType=WindowsRuntime]
$list=[System.Collections.Generic.ICollection[object]].GetGenericTypeDefinition().MakeGenericType($interface)
$list.GetMethod("Add").Invoke($r.Constraints,@($c))
$result=Wait-Result $r.CompileConstraintsAsync() ([Windows.Media.SpeechRecognition.SpeechRecognitionCompilationResult,Windows.Media.SpeechRecognition,ContentType=WindowsRuntime])
if ($result.Status -ne 'Success') { throw 'Speech grammar unavailable' }
[Console]::WriteLine('ready')
try {
$failures=0
while ($true) {
$answer=Wait-Result $r.RecognizeAsync() ([Windows.Media.SpeechRecognition.SpeechRecognitionResult,Windows.Media.SpeechRecognition,ContentType=WindowsRuntime])
if ($answer.Status.ToString() -in @('Unknown','AudioQualityFailure','UserCanceled')) {
    if ($answer.Status.ToString() -eq 'AudioQualityFailure') { [Console]::WriteLine('unclear') }
    $failures++
    if ($failures -ge 3) { throw 'Resetting Windows audio session' }
    Start-Sleep -Milliseconds 250
    continue
}
$failures=0
if ($answer.Status -eq 'Success' -and $answer.Text -match '^hey (bablu|babloo|bub lu|bab loo|bob loo|bub loo|bab lu|bob lu|bubble)$' -and $answer.Confidence.ToString() -ne 'Rejected') {
    [Console]::WriteLine('hey bablu')
} elseif ($answer.Status -eq 'Success' -and $answer.Text -and $answer.Confidence.ToString() -in @('High','Medium')) {
    [Console]::WriteLine($answer.Text)
} elseif ($answer.Status -eq 'Success') {
    [Console]::WriteLine('unclear')
} elseif ($answer.Status.ToString() -notin @('Success','TimeoutExceeded','UserCanceled')) {
    throw "Speech recognition stopped: $($answer.Status)"
}
}
} finally { $r.Dispose() }
