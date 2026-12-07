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
& $python -m PyInstaller --clean --noconfirm GT_App.spec
```

The options mean:

- `--onedir`: create an executable alongside its supporting files.
- `--name GT_App`: name the output application.
- `--clean`: clear PyInstaller's cached build files before packaging.
- `--noconfirm`: overwrite an existing output with the same name.

The spec includes `Data\PIData.csv` and resolves FFmpeg from the active
environment at build time, rather than storing a path specific to the
developer's computer.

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
folder. The build uses a console so startup errors remain visible. To hide it,
change `console=True` to `console=False` in `GT_App.spec` after verifying the
app.

## File locations and permissions

The CSV is read from the PyInstaller bundle using `sys._MEIPASS`; this avoids
depending on the current working directory. Logs are written to `logs.log`
next to the executable. Keep the distributed `GT_App` folder in a location
where the user has permission to create or update that log file.
