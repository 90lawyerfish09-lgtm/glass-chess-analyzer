# Glass Chess Analyzer — Android starter project

A custom glass-and-layered chess analysis app starter built with Kivy.

## Included in this first build
- Custom experimental chessboard
- Legal move input (tap a piece, then a destination)
- Move history
- PGN import by pasting PGN text
- Stockfish analysis interface (top 3 candidate moves)
- Experimental standout-move indicator

## Important: Stockfish is not bundled
This project does **not** include a Stockfish executable. To enable analysis on Android,
you must supply a legally obtained Stockfish binary built for Android ARM64 (aarch64).

1. Obtain/build a Stockfish Android ARM64 executable from the official Stockfish project:
   https://github.com/official-stockfish/Stockfish
2. Put the executable at `assets/stockfish-arm64`.
3. Ensure it is built for Android's ARM64 ABI and is executable.
4. Build the APK again. Depending on the python-for-android packaging setup, you may
   need to adjust asset packaging so the binary is copied into the app's private files
   directory and executable permissions are preserved. The starter looks for the file
   under `assets/` and in PATH; Android packaging may require a small path adjustment.

## Build on Linux
Use a Linux PC (Ubuntu is fine), not the Android phone itself, for the first APK build.

```bash
sudo apt update
sudo apt install -y python3-pip git zip unzip openjdk-17-jdk \
  build-essential autoconf libtool pkg-config zlib1g-dev \
  libncurses5-dev libncursesw5-dev libtinfo6 cmake
python3 -m pip install --user buildozer cython
```

From this project directory:

```bash
buildozer android debug
```

The first build downloads Android build dependencies and can take a while.
The APK should appear in `bin/`.

## Current limitations
- The evaluation display currently shows the engine's best-line score; the bar is a neutral placeholder.
- The “Brilliant” button currently reports standout engine candidates. It does not reproduce
  Chess.com's proprietary classification and is not a certified brilliant-move detector.
- PGN import currently accepts pasted PGN text. A native Android file picker can be added next.
- The first version is a starter project; test on a real ARM64 Android device before release.

## Project structure
- `main.py` — Kivy app and chess logic
- `buildozer.spec` — Android packaging configuration
- `assets/` — place the Android ARM64 Stockfish binary here
