# MR. BABLU

Bablu is an animated pug that sits above the Windows taskbar. Say **“Hey Bablu”** to start a conversation, or click him to type a request. He can open Chrome, set reminders, type into a focused field and help review code.

[![Bablu watches Scout type into a notes field with a glowing cursor](docs/bablu-preview.jpg)](https://github.com/ruthwin09/MR.BABLU/raw/refs/heads/main/docs/bablu-demo.mp4)

**[Watch the demo](https://github.com/ruthwin09/MR.BABLU/raw/refs/heads/main/docs/bablu-demo.mp4)** · 13 seconds · 720p · Silent with captions

This scripted animation uses Bablu’s actual poses and Scout’s Blender renders. It illustrates a typing request in a sample notes field. It does not test live speech recognition.

## Web dashboard

Click Bablu on the desktop, then **Dashboard**, or say **Open Bablu dashboard** after waking him. Chrome opens the local controls. The dashboard starts on demand in the running desktop process. It needs no additional installation, browser microphone permission or cloud account.

[View a dashboard screenshot](docs/dashboard.jpg)

- **Overview and Conversation** send prompts through the same desktop command handler. Press Ctrl+K to focus the prompt. Activity shows the latest 100 entries in this session.
- **Commands** opens 21 shortcuts for apps, search, writing, screen analysis, code and visual actions. Watch for desktop prompts when reviewing a target, approving an action or choosing a file.
- **Scout** shows the current phase and position relative to the primary work area. Try a test flight or cancel an active flight.
- **Reminders** uses the same local schedule as speech commands. **AI models** checks the speech engine, cached chat model, Ollama and the two local visual services. Missing models still require setup.
- **Settings** syncs with the desktop controls. Restarting or quitting ends the web session. Reopen Dashboard from the current Bablu session to reconnect.

The server binds only to 127.0.0.1 on a temporary port. A private launch link authorizes controls on this laptop. Keep it private. Close the tab when finished. Desktop approvals still apply. No remote or phone access is enabled.

## Quick start on Windows

1. Install [Python 3.11 x64](https://www.python.org/downloads/windows/) with Tk and the Python launcher. Install Chrome for web commands.
2. Open PowerShell in the project folder and run the commands below. Setup downloads Whisper for local speech recognition. Allow desktop apps to use your microphone in Windows settings.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
.\Start-Bablu.cmd
~~~

3. Say **“Hey Bablu”**, wait for the listening pose and ask **“What time is it?”** Follow-up requests work without another wake phrase while continuous listening is enabled.
4. To try the demo, click inside a blank Notepad document. Say **“Type hello world”**, then **“Confirm”** when prompted. Keep the field focused while Scout types. Say **“Cancel”** to stop.

For [Qwen3 speech recognition](#qwen3-asr-06b-speech-setup), close Bablu and run `Install-Qwen-Speech.cmd`. To launch the seated pet automatically, [register the Windows sign-in shortcut](#start-at-windows-sign-in). If you already ran `Install-Bablu.cmd` successfully, it registered the shortcut for you.

## Restart Bablu

Click Bablu, then click **Restart** beside **Settings** at the top of the panel. The button stays visible in Settings too.

Alternatively, click the teal circular arrow **Restart BABLU** near the Windows clock. If Windows hides it, open the **^** menu and drag the icon beside the clock. You can also right-click Bablu and choose **Restart**. Restarting ends the current conversation and any active task. Saved settings and reminders stay in place.

The icon runs with Bablu. After **Quit** or a crash, use `Start-Bablu.cmd` or sign in again if startup is enabled.

## Controls and privacy

Double-click Bablu while he is speaking to stop the current reply and skip waiting speech. This works on the desktop and on the dashboard mascot. The written reply stays available, the microphone setting stays unchanged and new replies can speak normally. A single click on the desktop pet still opens the panel.

- Click Bablu to open the prompt panel. Press Enter to send or Escape to hide it. Settings include the microphone, text and spoken replies, continuous listening and wake beep.
- Say **“Go to sleep”** to end the conversation. Wake detection stays active. Disable the microphone for typed input only, or say **“Quit Bablu”** to exit. Bablu does not authenticate speakers.
- Preferences live in `%LOCALAPPDATA%\MrBablu\settings.json`. Conversation history stays in memory until cleared or closed.

### Built-in Windows voice mode

With Python, Tk and PyMuPDF installed, launch with **pythonw bablu.py**. If neither Qwen3-ASR nor Whisper is available, Bablu uses an offline Windows English command list. Try these exact phrases after waking.

- Open YouTube, open Google, open Gmail, open GitHub, open Calculator, open Notepad or open Paint
- What time is it, help, list reminders, go to sleep or quit Bablu
- Remind me in ten seconds to drink water, remind me in five minutes to study, or remind me at three PM to study
- Type hello, type hello world, or type thank you. Keep the destination focused and say confirm or cancel when prompted.
- Read my screen asks for confirmation and can fall back to Windows OCR.

### Full model setup

For local chat and coding, install and start [Ollama](https://ollama.com/download/windows), then run the following from the project folder with Bablu closed. See [screen reading and source repair](#screen-reading-and-source-repair) for vision setup.

~~~powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1 -AI
.\.venv\Scripts\python.exe bablu.py
~~~

Setup requires internet and several GB of free storage. Without Ollama, omit -AI for basic speech and desktop commands. For a typed preview with standard Python and Tk, run **python bablu.py --text**. Pasting still requires the setup dependencies.

## Try it

Run one copy at a time. Press **Home** anywhere to enable the microphone and wake Bablu, even when hidden. Press **Home** again while listening to turn the microphone off, including wake-word detection. Press Home to resume. Bablu saves the microphone setting across restarts. While Bablu runs, Home replaces normal line navigation. Ctrl+Home and Shift+Home still work. If Windows denies registration, Bablu checks for Home without blocking normal navigation. If another app reserves Home, enable the microphone in Settings and use **Ctrl+Alt+B** to wake Bablu. Some examples below require [optional models](#optional-models).

| Command | Result |
| --- | --- |
| Open YouTube | Opens YouTube in a new tab in the existing Chrome window, or starts Chrome if needed |
| Search for Raj Shamani and play first video in YouTube | Searches public YouTube results for Raj Shamani and opens the first regular video in Chrome. Rankings may differ from your account. If lookup fails, opens the search results. Chrome may require a click to play. |
| Search piano lessons in YouTube | Voice and panel prompts both select a YouTube tab in Chrome or open YouTube if missing. Scout flies to the search field, enters the title, presses Search and returns. Keep Chrome in front. The search stops if the English Search controls are unavailable or focus changes. |
| Open Notepad | Also supports Calculator, Paint, Google, Gmail and GitHub |
| Type Good morning | Focus the destination first, then confirm the text. Avoid terminals and sensitive fields. |
| Remind me at 3.00 to study | Chooses the next 3 AM or PM in local time. Check the displayed time. |
| Remind me in 10 minutes to call home | Stores a one-time reminder under %LOCALAPPDATA%\MrBablu. Overdue alerts appear on resume or next launch. |
| List reminders | Displays pending alerts |
| Fix my code, it fails for empty input | Use a UTF-8 source file up to 9 KB. Simple Python syntax fixes may be saved automatically. Review other proposed changes in the diff. A timestamped .bak is saved beside it. Python syntax is checked. Run your own project tests. |
| Explain my screen | Approve a primary display capture for the local vision model |
| Math 17 times 36 | Uses Phi or Qwen |
| Chat tell me a joke | Uses the first installed quick chat model |
| Code write a PowerShell script to list folders | Displays generated text only. No automatic shell execution. |
| Complete a Python function for sorting dates | Prefers the smaller coder |

## Optional models

Run setup again with the switches you need. Set environment variables in the same PowerShell window before launching.

- -AI pulls qwen3.5:4b and qwen2.5-coder:3b. -Extras also attempts smollm3:3b, lfm3:1.7b, qwen2.5-coder:1.5b, phi4-mini, gemma3:4b and moondream. Registry availability varies, especially LFM3. Check with ollama list and ollama show. Default tags do not guarantee Q4_K_M. Context is 4096 tokens or 8192 for repair. Models are requested on demand with a 90-second keep-alive.
- Whisper small INT8 transcribes sound above a volume threshold for wake matching. This uses more CPU than a dedicated wake model and can mishear speech. Adjust $env:BABLU_RMS='0.012' if needed. Lower values detect quieter sound. No speaker authentication. Use Stop mic for privacy.
- $env:BABLU_ASR='turbo' enables large-v3-turbo INT8 for separate follow-up utterances. With -QwenSpeech select '0.6B' or '1.7B' instead for Qwen3-ASR on CPU in float32. If loading runs out of memory, Bablu retries with BF16 weights. This can be slower on some CPUs. Larger models can use substantial memory and take time to download. SraVaani is not integrated.
- Windows speech is the default. With -Kokoro set $env:BABLU_TTS='kokoro' for English. With -Piper set $env:BABLU_TTS='piper' and $env:PIPER_MODEL to a downloaded voice .onnx with its matching .onnx.json alongside it.
- -Camera downloads both MediaPipe task assets. Click Camera off to enable. Hold an open palm to wake, a fist to hide or pinch to list reminders. Stop camera releases it.
- Audio and camera frames are processed in memory. Prompts, selected code and approved screen captures go to local Ollama. Browser searches go online. Reminders and backups are plain text or unencrypted local data. Check generated code before applying.

Run **python -m unittest -v** and **python bablu.py --text --smoke** for offline checks. Real model inference, audio, camera and cross-application typing require testing on your hardware.

## Animated taskbar companion

The seated 96 × 108 pug uses the SVG and Blender curves from [BABLU-model](https://github.com/ruthwin09/BABLU-model/tree/main/bubblu). Close the separate standalone pet before launching to avoid duplicates. No Blender installation is needed. Click the pet to enter a prompt, or right-click for Wake, Hide, Sleep, Restart and Quit. Sleep hides the panel but leaves wake detection enabled. Quit ends the listener.

The pet listens on wake and thinks during AI requests. Each command pairs one of seven body poses with a floating symbol. Brief command indicators remain visible during spoken confirmations.

| Try saying | What you see |
| --- | --- |
| Open YouTube | Red play button and a happy bounce |
| Open Google / Open Gmail | Magnifier / envelope |
| Open GitHub / Code a loop | Laptop with code brackets |
| Calculate 6 times 12 | Math symbols |
| Explain my screen | Scan marks after approval |
| Chat tell me a joke | Speech bubble |
| Type hello | Clipboard for review, then keyboard during typing |
| Fix my code | Review, coding laptop, then a proposed change for approval |
| Remind me at 3 PM to study | Clock when stored, swinging bell when due |
| Cancel | Gray cross during a pending review or typing request |

A green check means the repair was saved or the typing action finished. Bablu cannot confirm whether the destination accepted the text. A red exclamation indicates an error. Cancel cannot undo a completed action.

The app looks for Electron in the local node_modules or D:\BABLU-model\bubblu\node_modules. The bundled native renderer uses PyMuPDF with simplified colors when Electron is unavailable. To force native mode set $env:BABLU_NATIVE='1' in PowerShell. For a typed preview install pymupdf in the same Python environment first.

## Move an installed Windows copy to D

Quit Bablu and close any installers. Run **Move-Bablu-to-D.cmd** from the original MR.BABLU folder on C. This tool expects the per-user Python 3.11 installation, a local D drive with junction support, and an unused `D:\BABLU-COPILOT` path.

The tool copies and verifies the project including Git and the virtual environment, refreshes Python launchers, and moves local settings, reminders and supported Qwen/Whisper caches. Windows directory junctions keep the original data and model paths usable. Shared Python and Ollama installations remain where they are. Keep D available when using these models. The tool tests startup and updates the Windows sign-in shortcut.

Press Enter at the cleanup prompt to keep the original project and data backups. Typing **REMOVE** permanently deletes those originals, including the synced OneDrive project if applicable. Use the D copy for future changes.

## Start at Windows sign-in

From this folder, run **powershell.exe -NoProfile -File .\startup.ps1** once as your normal Windows user. Keep the folder in place. The script checks Python, prefers the project's virtual environment, creates MR.BABLU.lnk in the current user's Startup folder, and verifies the saved shortcut. To undo, open shell:startup and remove that shortcut.

The startup shortcut runs **pythonw bablu.py --standby** at Windows sign-in. Bablu appears seated with the panel closed. For a hidden start, use **pythonw bablu.py --hidden**. Say “Hey Bablu” or use Ctrl+Alt+B to reveal the pet. “Go to sleep” hides it again. The listener stays on. If microphone access is disabled in Bablu's settings, the pet starts visible so you can re-enable it.

Open YouTube and Open Google work with the built-in Windows grammar. Type “search Google for Python examples” or “search YouTube for piano lessons” for custom searches. Speaking arbitrary search terms needs Qwen3-ASR or Whisper. Only explicit searches send queries to the selected search site. Loading a page requires a working internet connection. Chat and AI tasks use local models.

Run **python check_models.py** in the same Python environment after setup. It tests installed Ollama models individually and unloads them after each check, so run it when no one else is using Ollama. For an existing cached Qwen2.5 Instruct checkpoint the optional local fallback needs torch and transformers in that environment. The 0.5B model is preferred for speed. This chat fallback does not provide vision or edit files.

### Continuous listening and browser troubleshooting

Restart with Start-Bablu.cmd after an update. Chrome is launched via the Windows shell using the installed executable or registered App Path, with direct process startup as a fallback. If the Windows speech fallback is active, its command vocabulary is limited to listen.ps1; install Qwen3-ASR or Whisper for open-ended voice input. Typed prompts remain available.

### Blender Scout UFO

Bablu pilots Scout from a miniature laptop. He taps the keys while the UFO emblem pulses from takeoff until Scout returns, even during spoken replies.

Scout fades in beside Bablu with a cyan ring and glints, lifts off, then flies to the target. After returning, Scout settles into the ring and fades away. Say **show UFO** to preview the flight. Its original editable Blender model and eight transparent rendered frames are in `assets/ufo`. BABLU's coordinated departure, working, and return poses are baked from Blender keyframes by `build_pet_mission_motion.py`. Blender is not needed when running BABLU.

- Say **Hey Bablu**, then **show UFO** to see a safe demonstration without opening anything.
- Click inside a text box in an application, say **type hello world**, then say **confirm**. Scout flies to the text box, tracks typing with a pulsing cyan glow and returns. When the app hides its caret, Scout estimates the position from text width and the field bounds. Keep the same field focused until it finishes; a missing or changed field aborts the action. Password and read-only fields are not supported.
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

Type a command in the panel, optionally prefixed by “showui” or “tars”. Focus the intended window within three seconds. Each request sends a primary-screen image, resized to fit 1280 × 720, to the selected local server. Close sensitive content first. Server logging depends on your setup. Check the marked preview before approving. Escape cancels. A drag follows a straight line between endpoints. Scout hovers near the start. Only one action runs per approval. Some apps and display scaling configurations may prevent targeting. Free-form spoken commands require Qwen3-ASR or Whisper.

### Qwen3-ASR-0.6B speech setup

Close BABLU and run Install-Qwen-Speech.cmd with internet access. It prepares the project environment, downloads the official Qwen/Qwen3-ASR-0.6B checkpoint, runs a silent audio inference check and verifies the default microphone format. Start-Bablu.cmd then uses the prepared environment. If you use sign-in startup, rerun startup.ps1 from this folder after installation so the shortcut uses this environment.

The default engine is Qwen3-ASR-0.6B for both wake phrases and commands. Normal launches use cached weights only. Without Qwen, BABLU tries cached Whisper small and then Windows speech with its limited vocabulary. Check the panel on launch for the active engine. BABLU_ASR=small explicitly selects Whisper. The Qwen engine runs locally on CPU with automatic language detection. Commands are still interpreted in English. Wait for spoken replies to finish before continuing.

### Screen reading and source repair

Run Setup-Vision.cmd once on a connected Windows laptop with Ollama installed. It downloads Gemma 3 4B and Qwen2.5-Coder 3B and tests both. "Read my screen" requests permission for one primary-display capture. If vision inference is unavailable, Windows OCR reads visible text locally. "Explain my screen" can use cached chat inference on that text.

Save the file before asking "check my code" or "search for errors and fix it". Select the intended file when prompted. A previous selection is reused only if the foreground title matches its full path. The checker supports UTF-8 Python and JavaScript up to 9 KB. JavaScript requires Node. It checks syntax without executing the source. A missing Python colon or unmatched final parenthesis may be saved automatically after a successful parse. Other proposals require diff review. A timestamped .bak beside the source retains the original. Syntax checks do not establish runtime correctness.
