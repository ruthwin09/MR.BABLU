# MR. BABLU

Only the animated pug appears by default. Click Bablu to open the prompt panel. Press Enter to send a command or Escape to hide it. Settings controls the microphone, spoken and text replies, continuous listening, wake beep, single-command timeout and automatic dismissal. Preferences are saved in %LOCALAPPDATA%\MrBablu\settings.json. The conversation is kept in memory until cleared or closed. Turning off the microphone keeps typed commands available. Voice wake leaves the panel hidden. Say **Hey Bablu** once, wait for the listening pose, and speak commands such as **what is your name**, **open Chrome**, and **what time is it**. Continuous listening is enabled by default and stays active until you say **stop listening**, **go to sleep**, or disable the microphone. Say **quit Bablu** to stop the app and microphone. Sleep leaves wake detection active. Disable continuous listening in Settings for single-command mode. No speaker authentication is performed.

### Built-in Windows voice mode

With Python, Tk and PyMuPDF installed, launch with **pythonw bablu.py**. If Whisper fails to start, Bablu uses an offline Windows English command list. Try these exact phrases after waking.

- Open YouTube, open Google, open Gmail, open GitHub, open Calculator, open Notepad or open Paint
- What time is it, help, list reminders, go to sleep or quit Bablu
- Remind me in ten seconds to drink water, remind me in five minutes to study, or remind me at three PM to study
- Type hello, type hello world, or type thank you. Keep the destination focused and say confirm or cancel when prompted.
- Read my screen requires a local vision model and spoken confirmation.

### Full model setup

Free-form requests require Whisper. AI tasks additionally need the corresponding Ollama model. In voice mode set BABLU_SOURCE to a specific source file for repair requests. Small changes are read aloud before confirmation and larger changes are declined. Reminders are spoken without a pop-up. Use --text only for the legacy diagnostic panel.

 Install Python 3.11 x64 with the Python launcher and [Ollama](https://ollama.com/download/windows). Start Ollama, then open PowerShell in this repository.

~~~powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1 -AI
.\.venv\Scripts\python.exe bablu.py
~~~

Setup requires internet and several GB of free storage. Without Ollama, omit -AI for basic speech and desktop commands. For a typed preview with standard Python and Tk, run **python bablu.py --text**. Pasting still requires the setup dependencies.

## Try it

Allow desktop microphone access in Windows settings. Wait for Ready. Say **Hey Bablu**, pause for the listening pose, then speak. Follow-up commands do not require another wake phrase. Ctrl+Alt+B also opens it. In optional text mode, closing the panel hides it. Quit ends reminders and listening. Start Bablu again after reboot. Only run one copy.

| Command | Result |
| --- | --- |
| Open YouTube | Opens the default browser |
| Open YouTube piano lessons | Searches YouTube |
| Open Notepad | Also supports Calculator, Paint, Google, Gmail and GitHub |
| Type Good morning | Review, approve and click your destination within three seconds. Replaces the clipboard. Avoid terminals and sensitive fields. |
| Remind me at 3.00 to study | Chooses the next 3 AM or PM in local time. Check the displayed time. |
| Remind me in 10 minutes to call home | Stores a one-time reminder under %LOCALAPPDATA%\MrBablu. Overdue alerts appear on resume or next launch. |
| List reminders | Displays pending alerts |
| Fix my code, it fails for empty input | Use a UTF-8 source file up to 9 KB. Review the complete diff before applying. A timestamped .bak is saved beside it. Python syntax is checked. Run your own project tests. |
| Explain my screen | Approve a primary display capture for the local vision model |
| Math 17 times 36 | Uses Phi or Qwen |
| Chat tell me a joke | Uses the first installed quick chat model |
| Code write a PowerShell script to list folders | Displays generated text only. No automatic shell execution. |
| Complete a Python function for sorting dates | Prefers the smaller coder |

## Optional models

Run setup again with the switches you need. Set environment variables in the same PowerShell window before launching.

- -AI pulls qwen3.5:4b and qwen2.5-coder:3b. -Extras also attempts smollm3:3b, lfm3:1.7b, qwen2.5-coder:1.5b, phi4-mini, gemma3:4b and moondream. Registry availability varies, especially LFM3. Check with ollama list and ollama show. Default tags do not guarantee Q4_K_M. Context is 4096 tokens or 8192 for repair. Models are requested on demand with a 90-second keep-alive.
- Whisper small INT8 transcribes sound above a volume threshold for wake matching. This uses more CPU than a dedicated wake model and can mishear speech. Adjust $env:BABLU_RMS='0.012' if needed. Lower values detect quieter sound. No speaker authentication. Use Stop mic for privacy.
- $env:BABLU_ASR='turbo' enables large-v3-turbo INT8 for separate follow-up utterances. With -QwenSpeech select '0.6B' or '1.7B' instead for Qwen3-ASR on CPU in float32. Larger models can use substantial memory and take time to download. SraVaani is not integrated.
- Windows speech is the default. With -Kokoro set $env:BABLU_TTS='kokoro' for English. With -Piper set $env:BABLU_TTS='piper' and $env:PIPER_MODEL to a downloaded voice .onnx with its matching .onnx.json alongside it.
- -Camera downloads both MediaPipe task assets. Click Camera off to enable. Hold an open palm to wake, a fist to hide or pinch to list reminders. Stop camera releases it.
- Audio and camera frames are processed in memory. Prompts, selected code and approved screen captures go to local Ollama. Browser searches go online. Reminders and backups are plain text or unencrypted local data. Check generated code before applying.

Run **python -m unittest -v** and **python bablu.py --text --smoke** for offline checks. Real model inference, audio, camera and cross-application typing require testing on your hardware.

## Animated taskbar companion

The seated 96 × 108 pug uses the SVG and Blender curves from [BABLU-model](https://github.com/ruthwin09/BABLU-model/tree/main/bubblu). Close the separate standalone pet before launching to avoid duplicates. No Blender installation is needed. Click the pet to enter a prompt, or right-click for Wake, Hide, Sleep and Quit. Say “go to sleep” for closed eyes. Sleep hides the panel but leaves wake detection enabled. Quit ends the listener.

The pet listens on wake and thinks during AI requests. Each command pairs one of seven body poses with a floating symbol. Brief command indicators remain visible during spoken confirmations.

| Try saying | What you see |
| --- | --- |
| Open YouTube | Red play button and a happy bounce |
| Open Google / Open Gmail | Magnifier / envelope |
| Open GitHub / Code a loop | Laptop with code brackets |
| Calculate 6 times 12 | Math symbols |
| Explain my screen | Scan marks after approval |
| Chat tell me a joke | Speech bubble |
| Type hello | Clipboard for review, then keyboard during the three-second countdown |
| Fix my code | Review, coding laptop, then a proposed change for approval |
| Remind me at 3 PM to study | Clock when stored, swinging bell when due |
| Cancel | Gray cross during a pending review or paste countdown |

A green check means the repair was saved or the paste shortcut was sent. Bablu cannot confirm whether the destination accepted a paste. A red exclamation indicates an error. Cancel cannot undo a completed action.

The app looks for Electron in the local node_modules or D:\BABLU-model\bubblu\node_modules. The bundled native renderer uses PyMuPDF with simplified colors when Electron is unavailable. To force native mode set $env:BABLU_NATIVE='1' in PowerShell. For a typed preview install pymupdf in the same Python environment first.

## Start at Windows sign-in

From this folder, run **powershell.exe -NoProfile -File .\startup.ps1** once as your normal Windows user. Keep the folder in place. The script checks Python, prefers the project's virtual environment, creates MR.BABLU.lnk in the current user's Startup folder, and verifies the saved shortcut. To undo, open shell:startup and remove that shortcut.

The startup shortcut runs **pythonw bablu.py --standby** at Windows sign-in. Bablu appears seated with the panel closed. For a hidden start, use **pythonw bablu.py --hidden**. Say “Hey Bablu” or use Ctrl+Alt+B to reveal the pet. “Go to sleep” hides it again. The listener stays on. If microphone access is disabled in Bablu's settings, the pet starts visible so you can re-enable it.

Open YouTube and Open Google work with the built-in Windows grammar. Type “search Google for Python examples” or “search YouTube for piano lessons” for custom searches. Speaking arbitrary search terms needs Whisper. Only explicit searches send queries to the selected search site. Loading a page requires a working internet connection. Chat and AI tasks use local models.

Run **python check_models.py** in the same Python environment after setup. It tests installed Ollama models individually and unloads them after each check, so run it when no one else is using Ollama. For an existing cached Qwen2.5 Instruct checkpoint the optional local fallback needs torch and transformers in that environment. The 0.5B model is preferred for speed. This chat fallback does not provide vision or edit files.

### Continuous listening and browser troubleshooting

Restart with Start-Bablu.cmd after an update. Chrome is launched via the Windows shell using the installed executable or registered App Path, with direct process startup as a fallback. If the Windows speech fallback is active, its command vocabulary is limited to listen.ps1; install the configured Whisper speech packages for open-ended voice input. Typed prompts remain available.

### Blender Scout UFO

The silver Scout docks beside BABLU and flies along a smooth curved path when a desktop action runs. Its original editable Blender model and eight transparent rendered frames are in `assets/ufo`. BABLU's coordinated departure, working, and return poses are baked from Blender keyframes by `build_pet_mission_motion.py`. Blender is not needed when running BABLU.

- Say **Hey Bablu**, then **show UFO** to see a safe demonstration without opening anything.
- Click inside a text box in an application, say **type hello world**, then say **confirm**. Scout flies beside the focused caret or accessible edit field, types, and returns. Keep the same field focused until it finishes; a missing or changed field aborts the action. Password and read-only fields are not supported.
- Say **open Chrome** or **open Notepad**. Scout flies near the taskbar, invokes the Windows launch, and returns. Web searches also use this flight.
- Say **cancel** while Scout is travelling to prevent the action; during typing it stops before the next character where possible. Actions already completed cannot be undone.
- Disable **Show animated UFO helper** in BABLU Settings to keep the actions without the flight animation.

The helper is click-through and does not click arbitrary screen positions. It uses native caret geometry and Windows UI Automation edit-field metadata, not the contents of a document. If a program does not expose an editable field, click an accessible text field or use a supported editor.

### Local visual actions

These optional integrations require separate OpenAI-compatible vision servers with image input. BABLU does not download weights or configure quantization. The serving runtime must support the checkpoint, image processor and chat template. Check the model source and license before installation.

| Default command | Loopback port | Required served alias | Expected output |
| --- | --- | --- | --- |
| click the search box | 8091 | showui-2b | JSON [x,y] in 0–1 |
| drag the slider to the right | 8092 | ui-tars-2b-sft | drag(start_box='(x,y)', end_box='(x,y)') in 0–1000 |

Use a compatible 4-bit ShowUI deployment and a UI-TARS Q4_K_M GGUF deployment with a matching vision projector if available. Exact checkpoint availability, format compatibility and memory requirements have not been verified. Both servers must expose GET /v1/models and POST /v1/chat/completions. Run python visual.py or ask for “vision status” to check aliases. This checks connectivity only.

Type a command in the panel, optionally prefixed by “showui” or “tars”. Focus the intended window within three seconds. Each request sends a primary-screen image, resized to fit 1280 × 720, to the selected local server. Close sensitive content first. Server logging depends on your setup. Check the marked preview before approving. Escape cancels. A drag follows a straight line between endpoints. Scout hovers near the start. Only one action runs per approval. Some apps and display scaling configurations may prevent targeting. Free-form spoken commands require Whisper.

### Qwen3-ASR-0.6B speech setup

Close BABLU and run Install-Qwen-Speech.cmd with internet access. It prepares the project environment, downloads the official Qwen/Qwen3-ASR-0.6B checkpoint, runs a silent audio inference check and verifies the default microphone format. Start-Bablu.cmd then uses the prepared environment. If you use sign-in startup, rerun startup.ps1 from this folder after installation so the shortcut uses this environment.

The default engine is Qwen3-ASR-0.6B for both wake phrases and commands. Normal launches use cached weights only. Without Qwen, BABLU tries cached Whisper small and then Windows speech with its limited vocabulary. Check the panel on launch for the active engine. BABLU_ASR=small explicitly selects Whisper. The Qwen engine runs locally on CPU with automatic language detection. Commands are still interpreted in English. Wait for spoken replies to finish before continuing.

### Screen reading and source repair

Run Setup-Vision.cmd once on a connected Windows laptop with Ollama installed. It downloads Gemma 3 4B and Qwen2.5-Coder 3B and tests both. "Read my screen" requests permission for one primary-display capture. If vision inference is unavailable, Windows OCR reads visible text locally. "Explain my screen" can use cached chat inference on that text.

Save the file before asking "check my code" or "search for errors and fix it". Select the intended file when prompted. A previous selection is reused only if the foreground title matches its full path. The checker supports UTF-8 Python and JavaScript up to 9 KB. JavaScript requires Node. It checks syntax without executing the source. A missing Python colon or unmatched final parenthesis may be saved automatically after a successful parse. Other proposals require diff review. A timestamped .bak beside the source retains the original. Syntax checks do not establish runtime correctness.
