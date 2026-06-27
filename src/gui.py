import cv2
import numpy as np
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QProgressBar, QComboBox)
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtCore import Qt

class MainWindow(QMainWindow):
    """
    Main GUI Window for the AI Chess Assistant.
    Provides layout for image viewing, results display, and control buttons.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Chess Assistant")
        self.setGeometry(100, 100, 800, 600)
        
        self.current_image = None
        self._init_ui()

    def _init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout()
        main_widget.setLayout(main_layout)
        
        # Left Panel (Image)
        left_panel = QVBoxLayout()
        self.image_label = QLabel("No Image Loaded")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(400, 400)
        self.image_label.setStyleSheet("background-color: #2b2b2b; color: white;")
        left_panel.addWidget(self.image_label)
        
        # Right Panel (Controls & Results)
        right_panel = QVBoxLayout()
        
        # Evaluation Bar
        self.eval_bar = QProgressBar()
        self.eval_bar.setRange(-1000, 1000) # Range to represent -10.0 to +10.0 eval
        self.eval_bar.setValue(0)
        self.eval_bar.setTextVisible(False)
        self.eval_bar.setOrientation(Qt.Orientation.Horizontal)
        self.eval_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid grey;
                border-radius: 5px;
                text-align: center;
                background-color: black;
            }
            QProgressBar::chunk {
                background-color: white;
                width: 1px;
            }
        """) # Simplistic evaluation bar style
        
        right_panel.addWidget(QLabel("Evaluation Bar (White Advantage <---> Black Advantage):"))
        right_panel.addWidget(self.eval_bar)
        
        # Results Text
        self.eval_label = QLabel("Evaluation: N/A")
        self.eval_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.best_move_label = QLabel("Best Move: N/A")
        self.best_move_label.setStyleSheet("font-size: 18px; font-weight: bold; color: green;")
        self.top_moves_label = QLabel("Top 3 Moves:\n1.\n2.\n3.")
        self.top_moves_label.setStyleSheet("font-size: 14px;")
        
        right_panel.addWidget(self.eval_label)
        right_panel.addWidget(self.best_move_label)
        right_panel.addWidget(self.top_moves_label)
        
        right_panel.addStretch()
        
        # Perspective Toggle
        self.perspective_btn = QPushButton("Perspective: White at Bottom")
        right_panel.addWidget(self.perspective_btn)
        
        # AutoPlay Controls
        self.autoplay_btn = QPushButton("Start AutoPlay")
        self.autoplay_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        right_panel.addWidget(self.autoplay_btn)
        
        play_as_layout = QHBoxLayout()
        play_as_layout.addWidget(QLabel("Playing As:"))
        self.play_as_combo = QComboBox()
        self.play_as_combo.addItems(["White", "Black"])
        play_as_layout.addWidget(self.play_as_combo)
        right_panel.addLayout(play_as_layout)
        
        self.autoplay_status = QLabel("AutoPlay: OFF")
        self.autoplay_status.setStyleSheet("color: gray; font-weight: bold;")
        right_panel.addWidget(self.autoplay_status)
        
        # Manual Capture Button
        self.btn_capture = QPushButton("Manual Capture Screen")
        self.btn_capture.setMinimumHeight(40)
        self.btn_capture.setStyleSheet("font-size: 14px; font-weight: bold; background-color: #2196F3; color: white;")
        right_panel.addWidget(self.btn_capture)
        
        main_layout.addLayout(left_panel, stretch=2)
        main_layout.addLayout(right_panel, stretch=1)
        
    def display_image(self, cv_img):
        """Displays an OpenCV image on the QLabel."""
        self.current_image = cv_img.copy()
        height, width, channel = cv_img.shape
        bytes_per_line = 3 * width
        
        cv_img_rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        q_img = QImage(cv_img_rgb.data, width, height, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(q_img)
        
        scaled_pixmap = pixmap.scaled(self.image_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.image_label.setPixmap(scaled_pixmap)

    def update_results(self, eval_str, best_move, top_moves):
        """Updates the evaluation and best move UI elements."""
        self.eval_label.setText(f"Evaluation: {eval_str}")
        self.best_move_label.setText(f"Best Move: {best_move}")
        
        moves_text = "Top 3 Moves:\n"
        for i, move in enumerate(top_moves):
            moves_text += f"{i+1}. {move['move']} ({move['eval']})\n"
        self.top_moves_label.setText(moves_text)
        
        # Update evaluation bar (positive for white advantage)
        try:
            if 'M' in eval_str:
                val = 1000 if not eval_str.startswith('-') else -1000
            else:
                val = int(float(eval_str) * 100)
            
            val = max(-1000, min(1000, val))
            
            # If bar range is -1000 to 1000, 0 is center.
            # QProgressBar doesn't easily fill from center, but this sets the value.
            self.eval_bar.setValue(val)
        except ValueError:
            self.eval_bar.setValue(0)
