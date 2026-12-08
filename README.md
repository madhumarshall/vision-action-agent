# Vision Action Agent

A safe local MVP for prompting about a camera scene and later connecting
approved actions. It uses one-frame analysis by default: the browser requests
camera permission, captures only when the user clicks, sends the JPEG only to
this local process, and does not save the image.

## What works

- Browser camera preview through `getUserMedia`
- Explicit one-frame capture and local YOLO object detection
- Object label, confidence and approximate frame position
- Prompt-aware detection filtering
- CLI analysis of a local image
- Explicit CLI one-frame camera capture
- Local JSONL audit events with no image storage
- Registered, inactive-by-default local HTTP action tools
- Dry-run validation and explicit approval
- Physical/destructive action categories are blocked by the MVP

## One-command start

The launcher automatically creates `.venv`, installs this project and starts the
app. You do not need to activate a virtual environment.

Windows:

```powershell
cd C:\Agents\VisionActionAgent
runManuallyUi.cmd
```

Git Bash:

```bash
cd /c/Agents/VisionActionAgent
./runManuallyUi.sh
```

Ubuntu/WSL:

```bash
cd /mnt/c/Agents/VisionActionAgent
./runManuallyUi.sh
```

If a copied filesystem removed executable permission:

```bash
bash ./runManuallyUi.sh
```

Python 3.11+ is the only prerequisite. The first run may install OpenCV,
Ultralytics and the local model dependencies from the package registry.

The first real model use downloads the selected Ultralytics model if it is not
already in the local cache. The UI launcher does not open the camera while
installing. To preload before opening the UI:

```powershell
python runManually.py preload
# Windows wrapper:
run.cmd preload
# Git Bash/Ubuntu:
./run.sh preload
```

You can instead place an approved YOLO `.pt` model in `models/`.

## Browser

```powershell
runManuallyUi.cmd
# Git Bash/Ubuntu:
./runManuallyUi.sh
```

Then:

1. Select **Grant camera access and preview**.
2. Allow camera permission in the browser.
3. Enter a prompt.
4. Select **Capture and analyze one frame**.
5. Select **Stop camera** when finished.

The server is bound to `127.0.0.1` and does not expose the camera outside the
local machine. This is a live local application, not a static mockup, and it
does not require Copilot CLI. The browser prompt is where you enter the visual
question; approved model/detector processing happens in the local Python app.

## CLI with an existing image

```powershell
python -m vision_agent analyze "What objects are visible? Give positions." --image C:\path\approved-photo.jpg
```

## CLI one-frame camera capture

```powershell
python -m vision_agent analyze "What is in front of me?" --camera --camera-index 0
```

This opens the camera only because `--camera` was explicitly supplied and closes
it immediately after one frame.

## Actions

Copy:

```powershell
Copy-Item config\actions.example.json config\actions.json
```

Actions are inactive until their `active` value is changed. The MVP only supports
loopback HTTP action URLs. Public endpoints are denied. Robot, move, unlock,
delete, purchase, transport and medical action types are blocked.

List:

```powershell
python -m vision_agent actions list
```

Validate without sending:

```powershell
python -m vision_agent actions run notify-local-app --approve
```

Actually sending requires both explicit flags:

```powershell
python -m vision_agent actions run notify-local-app --approve --execute
```

Do not enable hardware control until the device has independent limits,
emergency stop, safe-state startup, obstacle/force limits and human supervision.

## Privacy and safety

- Frames are not written to disk.
- Camera starts only after browser permission or explicit CLI `--camera`.
- Camera tracks are stopped on page unload or Stop Camera.
- Audit logs store labels/prompts/status only, not the image.
- Detection is probabilistic and is not sole evidence for safety decisions.
- Public network action URLs are blocked.
- Physical/destructive action categories are blocked.
- No cloud vision call is made.

## Architecture

- `camera/`: browser decode, approved file and one-frame camera input
- `vision/`: local YOLO provider
- `core/agent.py`: analysis orchestration
- `core/reporting.py`: object summary and prompt filtering
- `actions/`: inactive-by-default device/action contracts
- `server.py`: local browser API
- `static/`: permission-first UI
- `tests/`: synthetic image, policy and server tests

## Tests

```powershell
python -m unittest discover -s tests -v
```

Tests use synthetic frames and a fake detector; they do not open your camera or
download a model.
