import cv2
import numpy as np
import os
import glob

class PieceDetector:
    """
    Splits the 800x800 board into 64 squares and identifies the piece on each square
    using template matching.
    """
    def __init__(self, templates_dir="data/piece_templates", square_size=100, threshold=0.42):
        self.square_size = square_size
        self.threshold = threshold
        self.templates = {}
        self._load_templates(templates_dir)
        
        # Standard chess columns (files) and rows (ranks)
        self.set_perspective(is_white_bottom=True)

    def set_perspective(self, is_white_bottom=True):
        if is_white_bottom:
            self.files = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
            self.ranks = ['8', '7', '6', '5', '4', '3', '2', '1'] # Top-down ordering
        else:
            self.files = ['H', 'G', 'F', 'E', 'D', 'C', 'B', 'A']
            self.ranks = ['1', '2', '3', '4', '5', '6', '7', '8'] # Reversed for Black at bottom

    def _load_templates(self, templates_dir):
        """Loads piece templates from the specified directory and resizes them to fit the squares."""
        if not os.path.exists(templates_dir):
            print(f"Warning: Template directory {templates_dir} does not exist.")
            return
            
        target_size = (self.square_size - 10, self.square_size - 10)
        
        for filepath in glob.glob(os.path.join(templates_dir, "*.png")):
            filename = os.path.basename(filepath)
            piece_name = os.path.splitext(filename)[0] # e.g. white_pawn
            
            img = cv2.imread(filepath, cv2.IMREAD_UNCHANGED)
            if img is not None:
                # Ensure it has an alpha channel
                if len(img.shape) == 3 and img.shape[2] == 4:
                    pass
                else:
                    if len(img.shape) == 2:
                        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                    h, w, c = img.shape
                    alpha = np.ones((h, w, 1), dtype=np.uint8) * 255
                    img = np.concatenate([img, alpha], axis=2)
                
                img_resized = cv2.resize(img, target_size)
                self.templates[piece_name] = img_resized

    def _blend_template(self, template_bgra, bg_gray_value):
        """Blends a BGRA template with a solid background gray value."""
        alpha = template_bgra[:, :, 3] / 255.0
        bgr = template_bgra[:, :, :3]
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        blended = alpha * gray + (1.0 - alpha) * bg_gray_value
        return blended.astype(np.uint8)

    def detect_pieces(self, board_image):
        """
        Splits the board into 64 squares and detects pieces.
        
        Args:
            board_image (np.ndarray): 800x800 BGR image of the board.
            
        Returns:
            dict: Mapping of square name to piece name (e.g., {"A1": "white_rook"})
        """
        gray_board = cv2.cvtColor(board_image, cv2.COLOR_BGR2GRAY)
        detection_results = {}
        
        # Collect border pixels for Group A (row+col even) and Group B (row+col odd)
        group_a_pixels = []
        group_b_pixels = []
        
        for row in range(8):
            for col in range(8):
                y_start = row * self.square_size
                y_end = (row + 1) * self.square_size
                x_start = col * self.square_size
                x_end = (col + 1) * self.square_size
                square_img = gray_board[y_start:y_end, x_start:x_end]
                
                # Get border pixels (outer 5-pixel frame)
                border = []
                border.extend(square_img[0:5, :].flatten())
                border.extend(square_img[-5:, :].flatten())
                border.extend(square_img[5:-5, 0:5].flatten())
                border.extend(square_img[5:-5, -5:].flatten())
                
                if (row + col) % 2 == 0:
                    group_a_pixels.extend(border)
                else:
                    group_b_pixels.extend(border)
                    
        # Compute global medians for light and dark squares
        median_a = np.median(group_a_pixels)
        median_b = np.median(group_b_pixels)
        
        for row in range(8):
            for col in range(8):
                square_name = f"{self.files[col]}{self.ranks[row]}"
                
                # Extract square
                y_start = row * self.square_size
                y_end = (row + 1) * self.square_size
                x_start = col * self.square_size
                x_end = (col + 1) * self.square_size
                
                square_img = gray_board[y_start:y_end, x_start:x_end]
                
                # Use the clean global background color for this square type
                bg_val = median_a if (row + col) % 2 == 0 else median_b
                
                # Extract the center 70% of the square to avoid grid lines and coordinate labels
                h, w = square_img.shape
                cy, cx = int(h * 0.15), int(w * 0.15)
                inner_square = square_img[cy:-cy, cx:-cx]
                std_dev = np.std(inner_square)
                
                best_match_piece = None
                best_match_val = -1
                
                # Template matching
                for piece_name, template_bgra in self.templates.items():
                    # Blend the template with the estimated background color of the square
                    template_blended = self._blend_template(template_bgra, bg_val)
                    
                    # Apply a mild Gaussian blur to smooth the thin outlines, making matching
                    # robust to slight warping, scaling, or shifting.
                    square_img_blurred = cv2.GaussianBlur(square_img, (5, 5), 0)
                    template_blended_blurred = cv2.GaussianBlur(template_blended, (5, 5), 0)
                        
                    res = cv2.matchTemplate(square_img_blurred, template_blended_blurred, cv2.TM_CCOEFF_NORMED)
                    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
                    
                    if max_val > best_match_val:
                        best_match_val = max_val
                        best_match_piece = piece_name
                        
                # Determine occupancy based on pixel variance and match quality.
                # Occupied squares have high contrast and variance (std_dev > 10.0).
                is_occupied = (std_dev > 10.0 and best_match_val > 0.35) or best_match_val > 0.60
                
                if best_match_piece and is_occupied:
                    print(f"  Square {square_name}: best={best_match_piece} ({best_match_val:.3f}), std={std_dev:.1f} -> DETECTED")
                    detection_results[square_name] = best_match_piece
                elif best_match_piece and best_match_val > 0.30:
                    print(f"  Square {square_name}: best={best_match_piece} ({best_match_val:.3f}), std={std_dev:.1f} -> IGNORED (Empty)")
                    
        return detection_results
