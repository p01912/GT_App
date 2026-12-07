# Building the Windows executable

This project is packaged as a PyInstaller **one-folder** application. The
build uses the project's `.venv`, includes the PI CSV file, and bundles the
FFmpeg executable used by MP4 export.

## Requirements

Build on Windows with Python and the project dependencies installed in `.venv`.
The current environment has PyInstaller and the application dependencies
installed. If creating a new environment, install the packages with:

```powershell
python -m pip install pandas PySide6 matplotlib requests imageio-ffmpeg pyinstaller
```

## Build from the project root

Open PowerShell in the folder containing `main.py`, then run:

```powershell
$python = ".\.venv\Scripts\python.exe"
$ffmpegPath = & $python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
if (-not $ffmpegPath) { throw "Could not locate FFmpeg." }

& $python -m PyInstaller `
  --clean `
  --noconfirm `
  --onedir `
  --name GT_App `
  --add-data "Data\PIData.csv;Data" `
  --add-binary "$ffmpegPath;imageio_ffmpeg\binaries" `
  main.py
```

The options mean:

- `--onedir`: create an executable alongside its supporting files.
- `--name GT_App`: name the output application.
- `--add-data`: copy `Data\PIData.csv` into the bundle's `Data` directory.
- `--add-binary`: copy FFmpeg into the package location expected by
  `imageio_ffmpeg`.
- `--clean`: clear PyInstaller's cached build files before packaging.
- `--noconfirm`: overwrite an existing output with the same name.

PyInstaller writes a `GT_App.spec` file in the project root when building from
the command line. It is generated build configuration; the command above is
the repeatable build procedure.

## Run and distribute

Run the app with:

```powershell
& .\dist\GT_App\GT_App.exe
```

The executable is `dist\GT_App\GT_App.exe`. Distribute the **entire**
`dist\GT_App` folder, not only the executable. Recent PyInstaller versions
place supporting files under `dist\GT_App\_internal`.

The app's `app_resource_path` helper in `main.py` resolves the CSV from the
source folder during development and from PyInstaller's bundle when frozen.
When verifying a build, check that the executable, CSV, and FFmpeg binary
exist. With the current output layout, the bundled resource paths are
typically:

```text
dist\GT_App\_internal\Data\PIData.csv
dist\GT_App\_internal\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe
```

Test the dashboard and MP4 export on the build machine before sharing the
folder. The initial build uses a console so startup errors remain visible.
Add `--windowed` to the PyInstaller command only after verifying the app; that
option hides the console.

## Current limitation

`main.py` currently writes its log to a hard-coded path under a specific
OneDrive project folder. That may not exist on another computer, so change the
logging path to a user-writable location before distributing the app broadly.
