import sys
import os
import json
import cv2
import time
import pyautogui
from datetime import datetime
from PyQt6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PyQt6.QtCore import QTimer

from gui import MainWindow
from screenshot import ScreenCapturer
from board_detector import BoardDetector
from piece_detector import PieceDetector
from fen_generator import FENGenerator
from stockfish_engine import StockfishEngine

class ChessAssistantApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.window = MainWindow()
        
        # Determine the absolute paths for robust loading (handles source & PyInstaller bundle)
        if getattr(sys, 'frozen', False):
            base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(sys.executable)))
            exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            exe_dir = base_dir

        screenshots_dir = os.path.join(exe_dir, "screenshots")
        self.capturer = ScreenCapturer(output_dir=screenshots_dir)
        self.board_detector = BoardDetector()
        
        templates_dir = os.path.join(base_dir, "data", "piece_templates")
        if not os.path.exists(templates_dir):
            templates_dir = os.path.join(exe_dir, "data", "piece_templates")

        stockfish_exe_name = "stockfish-windows-x86-64-avx2.exe"
        possible_stockfish_paths = [
            os.path.join(base_dir, "stockfish", stockfish_exe_name),
            os.path.join(exe_dir, "stockfish", stockfish_exe_name),
            os.path.join(base_dir, stockfish_exe_name),
            os.path.join(exe_dir, stockfish_exe_name),
        ]
        stockfish_path = possible_stockfish_paths[0]
        for p in possible_stockfish_paths:
            if os.path.exists(p):
                stockfish_path = p
                break

        self.piece_detector = PieceDetector(templates_dir=templates_dir)
        self.fen_generator = FENGenerator()
        self.engine = StockfishEngine(stockfish_path=stockfish_path)
        
        self.history = []
        self.current_board_img = None
        self.current_fen = None
        self.turn = "w"
        self.is_white_bottom = True
        
        self.auto_play_enabled = False
        self.first_autoplay_run = False
        self.last_board_fen = None
        self.board_rect_coords = None
        self.autoplay_timer = QTimer()
        self.autoplay_timer.timeout.connect(self.auto_play_step)
        
        self._connect_signals()
        
    def _connect_signals(self):
        self.window.perspective_btn.clicked.connect(self.toggle_perspective)
        self.window.autoplay_btn.clicked.connect(self.toggle_autoplay)
        self.window.btn_capture.clicked.connect(self.capture_screen)
        
    def toggle_perspective(self):
        self.is_white_bottom = not self.is_white_bottom
        if self.is_white_bottom:
            self.window.perspective_btn.setText("Perspective: White at Bottom")
        else:
            self.window.perspective_btn.setText("Perspective: Black at Bottom")
        self.piece_detector.set_perspective(self.is_white_bottom)

    def toggle_autoplay(self):
        self.auto_play_enabled = not self.auto_play_enabled
        if self.auto_play_enabled:
            self.window.autoplay_btn.setText("Stop AutoPlay")
            self.window.autoplay_btn.setStyleSheet("background-color: #f44336; color: white; font-weight: bold;")
            self.last_board_fen = None
            self.first_autoplay_run = True
            self.autoplay_timer.start(1000) # Check every 1 second
            self.window.autoplay_status.setText("AutoPlay: ON (Initializing...)")
        else:
            self.window.autoplay_btn.setText("Start AutoPlay")
            self.window.autoplay_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
            self.autoplay_timer.stop()
            self.window.autoplay_status.setText("AutoPlay: OFF")

    def auto_play_step(self):
        if not self.auto_play_enabled:
            return
            
        full_img, ignore_rect = self._capture_screen_with_ignore()
        board_img, board_rect = self.board_detector.detect_board(full_img, ignore_rect=ignore_rect)
        
        if board_img is None:
            self.window.autoplay_status.setText("AutoPlay: Board not detected!")
            print("AutoPlay: Board not detected!")
            return # Cannot see board
            
        self.board_rect_coords = board_rect
        piece_dict = self.piece_detector.detect_pieces(board_img)
        # We just need the board layout part of FEN to check if pieces moved
        current_board_fen = self.fen_generator.generate_fen(piece_dict, turn="w").split()[0]
        
        # Always update display to show it's continuously capturing
        self.current_board_img = board_img
        self.window.display_image(board_img)
        
        force_move = False
        if self.last_board_fen is None or self.first_autoplay_run:
            print(f"AutoPlay: Initial FEN set to {current_board_fen}")
            self.last_board_fen = current_board_fen
            self.first_autoplay_run = False
            force_move = True
        elif current_board_fen != self.last_board_fen:
            print(f"AutoPlay: FEN changed from {self.last_board_fen} to {current_board_fen}")
            self.last_board_fen = current_board_fen
            force_move = True
            
        if force_move:
            playing_as = self.window.play_as_combo.currentText() # "White" or "Black"
            self.turn = "w" if playing_as == "White" else "b"
            
            self.window.autoplay_status.setText(f"AutoPlay: Calculating move for {playing_as}...")
            self.app.processEvents()
            
            # Analyze
            self.current_fen = self.fen_generator.generate_fen(piece_dict, turn=self.turn)
            analysis = self.engine.analyze_position(self.current_fen)
            best_move = analysis.get("best_move")
            
            if best_move:
                self.window.update_results(analysis['evaluation'], best_move, analysis['top_moves'])
                self.execute_move_on_screen(best_move)
                self.window.autoplay_status.setText("AutoPlay: ON (Waiting...)")
            else:
                eval_status = analysis.get("evaluation", "Unknown error")
                self.window.autoplay_status.setText(f"AutoPlay: No move found ({eval_status})")
                print(f"AutoPlay: No move found ({eval_status}) for FEN: {self.current_fen}")
        else:
            self.window.autoplay_status.setText("AutoPlay: ON (Waiting...)")

    def execute_move_on_screen(self, move_str):
        if self.board_rect_coords is None or not move_str or len(move_str) < 4:
            return
            
        start_sq = move_str[:2]
        end_sq = move_str[2:4]
        
        start_pt = self._get_sq_center_screen(start_sq)
        end_pt = self._get_sq_center_screen(end_sq)
        
        if start_pt and end_pt:
            orig_x, orig_y = pyautogui.position()
            
            # Click start square
            pyautogui.moveTo(start_pt[0], start_pt[1], duration=0.2)
            pyautogui.click()
            time.sleep(0.1)
            
            # Click end square
            pyautogui.moveTo(end_pt[0], end_pt[1], duration=0.2)
            pyautogui.click()
            
            # Move mouse back
            pyautogui.moveTo(orig_x, orig_y, duration=0.2)
            
            # Wait for animation and hover effects to clear completely
            time.sleep(1.0)
            
            # Recapture to avoid reacting to our own move
            full_img, ignore_rect = self._capture_screen_with_ignore()
            board_img, _ = self.board_detector.detect_board(full_img, ignore_rect=ignore_rect)
            if board_img is not None:
                piece_dict = self.piece_detector.detect_pieces(board_img)
                self.last_board_fen = self.fen_generator.generate_fen(piece_dict, turn="w").split()[0]
                
    def _capture_screen_with_ignore(self):
        """Captures the screen and returns the image and the app window's geometry to ignore."""
        full_img = self.capturer.capture_screen(save=False)
        geom = self.window.frameGeometry()
        x, y, w, h = geom.x(), geom.y(), geom.width(), geom.height()
        return full_img, (x, y, w, h)
                
    def _get_sq_center_screen(self, sq):
        if self.board_rect_coords is None:
            return None
            
        if self.is_white_bottom:
            files = "abcdefgh"
            ranks = "87654321"
        else:
            files = "hgfedcba"
            ranks = "12345678"
            
        try:
            col = files.find(sq[0].lower())
            row = ranks.find(sq[1])
            
            min_x = min([p[0] for p in self.board_rect_coords])
            max_x = max([p[0] for p in self.board_rect_coords])
            min_y = min([p[1] for p in self.board_rect_coords])
            max_y = max([p[1] for p in self.board_rect_coords])
            
            w = max_x - min_x
            h = max_y - min_y
            
            x = min_x + w * (col + 0.5) / 8.0
            y = min_y + h * (row + 0.5) / 8.0
            return int(x), int(y)
        except Exception as e:
            print(f"Error mapping square {sq}: {e}")
            return None

    def capture_screen(self):
        try:
            self.window.hide()
            self.app.processEvents()
            import time
            time.sleep(0.5)
            full_img = self.capturer.capture_screen()
            self.window.show()
            self.process_image(full_img)
        except Exception as e:
            self.window.show()
            QMessageBox.critical(self.window, "Error", f"Failed to capture screen: {e}")

    def load_image(self):
        file_name, _ = QFileDialog.getOpenFileName(self.window, "Open Image", "", "Image Files (*.png *.jpg *.bmp)")
        if file_name:
            img = cv2.imread(file_name)
            if img is not None:
                self.process_image(img)
            else:
                QMessageBox.critical(self.window, "Error", "Failed to load image.")

    def process_image(self, full_img):
        board_img, board_rect = self.board_detector.detect_board(full_img)
        if board_img is not None:
            self.current_board_img = board_img
            self.board_rect_coords = board_rect
            self.window.display_image(board_img)
            self.window.eval_label.setText("Evaluation: N/A")
            self.window.best_move_label.setText("Best Move: N/A")
            self.window.top_moves_label.setText("Top 3 Moves:\n1.\n2.\n3.")
        else:
            QMessageBox.warning(self.window, "Warning", "Could not detect a chessboard in the image.")

    def analyze_position(self):
        if self.current_board_img is None:
            QMessageBox.warning(self.window, "Warning", "No board image available to analyze.")
            return
            
        piece_dict = self.piece_detector.detect_pieces(self.current_board_img)
        self.current_fen = self.fen_generator.generate_fen(piece_dict, turn=self.turn)
        print(f"Generated FEN: {self.current_fen}")
        
        analysis = self.engine.analyze_position(self.current_fen)
        if not analysis.get("best_move"):
            QMessageBox.warning(self.window, "Warning", "Failed to analyze position. Is Stockfish loaded correctly?\nCheck if stockfish.exe is in the project root.")
            return
            
        self.window.update_results(analysis['evaluation'], analysis['best_move'], analysis['top_moves'])
        
        # Draw arrows on a copy of the board image
        annotated_img = self.current_board_img.copy()
        colors = [(0, 255, 0), (255, 0, 0), (0, 0, 255)] # Green, Blue, Red (BGR in OpenCV)
        
        for i, move_data in enumerate(analysis['top_moves']):
            if i >= 3: break
            move_str = move_data['move']
            self._draw_arrow(annotated_img, move_str, colors[i])
            
        self.window.display_image(annotated_img)
        
        # Add to history
        self.history.append({
            "timestamp": datetime.now().isoformat(),
            "fen": self.current_fen,
            "best_move": analysis['best_move'],
            "evaluation": analysis['evaluation']
        })

    def _draw_arrow(self, img, move_str, color):
        """Draws an arrow on the 800x800 board image corresponding to the move."""
        if not move_str or len(move_str) < 4: return
        start_sq = move_str[:2]
        end_sq = move_str[2:4]
        
        if self.is_white_bottom:
            files = "abcdefgh"
            ranks = "87654321"
        else:
            files = "hgfedcba"
            ranks = "12345678"
            
        try:
            start_col = files.find(start_sq[0].lower())
            start_row = ranks.find(start_sq[1])
            end_col = files.find(end_sq[0].lower())
            end_row = ranks.find(end_sq[1])
            
            sq_size = 100
            start_pt = (start_col * sq_size + sq_size//2, start_row * sq_size + sq_size//2)
            end_pt = (end_col * sq_size + sq_size//2, end_row * sq_size + sq_size//2)
            
            # Thick arrow for better visibility
            cv2.arrowedLine(img, start_pt, end_pt, color, 4, tipLength=0.05)
        except Exception as e:
            print(f"Error drawing arrow for move {move_str}: {e}")

    def save_analysis(self):
        if not self.history:
            QMessageBox.information(self.window, "Info", "No analysis history to save.")
            return
            
        if getattr(sys, 'frozen', False):
            exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        else:
            exe_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
        json_path = os.path.join(exe_dir, "history.json")
        pgn_path = os.path.join(exe_dir, "analysis.pgn")
        
        # Save JSON
        with open(json_path, "w") as f:
            json.dump(self.history, f, indent=4)
            
        # Save PGN
        with open(pgn_path, "w") as f:
            for entry in self.history:
                f.write(f'[Date "{entry["timestamp"][:10]}"]\n')
                f.write(f'[FEN "{entry["fen"]}"]\n')
                f.write(f'[Evaluation "{entry["evaluation"]}"]\n')
                f.write(f'\n* {entry["best_move"]}\n\n')
                
        QMessageBox.information(self.window, "Success", f"Analysis saved to:\n{json_path}\n{pgn_path}")

    def run(self):
        self.window.show()
        sys.exit(self.app.exec())

if __name__ == "__main__":
    app = ChessAssistantApp()
    app.run()
