# ♟️ AI Chess Assistant

An intelligent, AI-powered desktop application that captures board positions from your screen in real time, detects pieces using Computer Vision (OpenCV), converts the board state into Forsyth-Edwards Notation (FEN), and leverages the industry-leading **Stockfish** engine to suggest winning moves.

It also features an **AutoPlay** mode that automatically detects opponent moves and plays response moves directly on the screen using mouse control.

---

<p align="center">
  <img src="https://img.shields.io/badge/python-3.12%2B-blue.svg" alt="Python Version">
  <img src="https://img.shields.io/badge/GUI-PyQt6-darkgreen.svg" alt="PyQt6">
  <img src="https://img.shields.io/badge/CV-OpenCV_4.8%2B-red.svg" alt="OpenCV">
  <img src="https://img.shields.io/badge/Chess_Engine-Stockfish-orange.svg" alt="Stockfish">
  <img src="https://img.shields.io/badge/Platform-Windows-blue.svg" alt="Windows Support">
</p>

---

## 🚀 Key Features

*   **Real-time Screen Capturing:** Instantly grabs the screen state (supporting multi-monitor environments via `mss`).
*   **Computer Vision Board Localization:** Automatically isolates the boundaries of the chess board, correcting perspective skew, cropping, and aligning it to a standard size ($800 \times 800$px).
*   **Piece Template Matching:** Uses advanced grayscale template matching blended dynamically with estimated light/dark board square backgrounds to identify all 12 pieces.
*   **Engine Evaluation & Analysis:** Interfaces directly with Stockfish to calculate current position evaluation, best move, and top 3 continuation paths.
*   **Visual Move Overlays:** Draws color-coded best-move arrows (Green = Best, Blue/Red = Alternatives) directly on the GUI board rendering.
*   **Autoplay Engine:** Continuously captures the board, detects state changes, and automatically moves pieces on screen using mouse automation.
*   **History & PGN Export:** Saves analyzed games into PGN format for review, and logs raw FEN/evaluation data into JSON.

---

## 🛠️ How It Works (Pipeline Architecture)

The assistant operates as a sequential pipeline, mapping visual screen pixels to chess moves:

```mermaid
graph TD
    A[Screen Capturer] -->|Raw Screenshot| B[Board Detector]
    B -->|Perspective Warped 800x800 Chessboard| C[Piece Detector]
    C -->|Detected Piece Dictionary| D[FEN Generator]
    D -->|Standard FEN String| E[Stockfish Engine]
    E -->|Evaluation & Best Moves| F[PyQt6 Main GUI]
    F -->|Manual Arrow Drawings| G[User Action]
    E -->|Selected Move coords| H[AutoPlay Engine]
    H -->|PyAutoGUI Mouse Control| I[Target Chess Window]
```

### 1. Board Detection (`BoardDetector`)
*   Converts screenshots to grayscale and applies Gaussian blurring.
*   Uses Canny edge detection and identifies large quadrilaterals using contour approximation.
*   Applies a Perspective Warp to flatten, center, and crop the detected chessboard.

### 2. Piece Detection (`PieceDetector`)
*   Divides the board image into 64 uniform squares.
*   Estimates the global background gray values for both dark and light squares.
*   Blends transparent PNG piece templates with the estimated background, smoothing outlines to match standard web interfaces.
*   Uses Normalized Cross-Correlation (`cv2.matchTemplate`) and standard deviation filtering to accurately detect piece presence.

### 3. Move Analysis & Autoplay
*   Converts pieces to a FEN representation.
*   Runs Stockfish via the UCI protocol.
*   Optionally triggers a `PyAutoGUI` sequence to click, drag, and drop/click the target squares on your chess website/application.

---

## 📦 Downloads & Installation

### Option 1: Download Pre-built Executable (No Python Required)
For most users who just want to run the app without installing Python or setting up developer tools:
1. Go to the [Releases](../../releases) section on GitHub.
2. Download the latest `AI-Chess-Assistant-v1.0-Windows.zip`.
3. Extract the ZIP file to any folder on your computer.
4. Run `AI-Chess-Assistant.exe`.

---

### Option 2: Run from Source Code (For Developers)

#### Prerequisites
* Windows OS (optimized for UI automation and PyAutoGUI coordinate mapping)
* Python 3.12 or higher

#### 1. Clone & Install Dependencies
Clone the repository and install the required library packages:
```bash
git clone https://github.com/yourusername/AI-Chess-Assistant.git
cd AI-Chess-Assistant
pip install -r requirements.txt
```

#### 2. Configure Stockfish Engine
Place your Stockfish executable inside the `stockfish/` directory named `stockfish-windows-x86-64-avx2.exe`.

#### 3. Build Executable (`.exe`)
To build your own standalone `.exe` package and GitHub release ZIP:
```cmd
build.bat
```
This generates the standalone executable at `dist\AI-Chess-Assistant\AI-Chess-Assistant.exe` and packages it into `AI-Chess-Assistant-v1.0-Windows.zip`.

---

## 🎮 How to Use

Run the main application:
```bash
python src/main.py
```

### Manual Mode
1. Open your target chess site/app on screen.
2. Click **Manual Capture Screen** in the assistant GUI (the assistant window automatically hides, takes the screenshot, and returns).
3. The board is loaded, arrows are rendered showing the engine's suggested top moves, and evaluation scores are updated.

### AutoPlay Mode
1. Align your browser window side-by-side or on another monitor.
2. Choose your playing side using the **Playing As** dropdown (White or Black).
3. Set board perspective via **Perspective: White at Bottom** (toggle if Black is at the bottom).
4. Click **Start AutoPlay**.
5. The assistant will poll the screen, identify the board, wait for opponent moves, and make automatic responses using your mouse cursor. Click **Stop AutoPlay** at any time to regain mouse control.

---

## ⚙️ Technical Details

*   **PyQt6:** Drives the responsive control panel, board render, and the evaluation advantage bar.
*   **Stockfish Python wrapper:** Seamlessly updates positions and retrieves deep centipawn/mate calculations.
*   **Fail-Safe Engine Reloading:** `StockfishEngine` monitors engine processes and automatically re-initializes/heals if crashes or process timeouts occur.

---

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Disclaimer
This assistant is intended for offline analysis, research, and educational purposes. Using this software to play against real opponents on online chess platforms (e.g., Chess.com, Lichess) violates their Fair Play terms of service and will result in your account being banned.
