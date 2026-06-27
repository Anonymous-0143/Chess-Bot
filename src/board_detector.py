import cv2
import numpy as np

class BoardDetector:
    """
    Detects a chessboard in an image and applies perspective transformation
    to crop and resize it to a standard size.
    """
    def __init__(self, output_size=(800, 800)):
        self.output_size = output_size

    def detect_board(self, image, ignore_rect=None):
        """
        Detects the chessboard in the given image, applies perspective transform,
        and resizes it.
        
        Args:
            image (np.ndarray): The input BGR image.
            ignore_rect (tuple): Optional (x, y, w, h) bounding box to ignore.
            
        Returns:
            tuple: (np.ndarray, np.ndarray) The cropped and resized board image, and the 4 corner points.
                   Returns (None, None) if not found.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        
        contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        
        board_contour = None
        
        def _center_inside(r1, r2):
            x1, y1, w1, h1 = r1
            cx = x1 + w1 / 2.0
            cy = y1 + h1 / 2.0
            x2, y2, w2, h2 = r2
            return x2 <= cx <= x2 + w2 and y2 <= cy <= y2 + h2

        filtered_contours = []
        for contour in contours:
            if ignore_rect is not None:
                bx, by, bw, bh = cv2.boundingRect(contour)
                if _center_inside((bx, by, bw, bh), ignore_rect):
                    continue
            filtered_contours.append(contour)
            
        for contour in filtered_contours:
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
            
            # The board is a large square/rectangle (4 points)
            if len(approx) == 4:
                area = cv2.contourArea(approx)
                if area > 10000: # Minimum area threshold
                    board_contour = approx
                    break
                    
        if board_contour is None:
            # Fallback: if no clear 4-point contour is found, just use the largest contour's bounding box
            # This is a naive fallback but can work in clean screenshots
            if filtered_contours:
                x, y, w, h = cv2.boundingRect(filtered_contours[0])
                if w * h > 10000:
                    pts = np.array([
                        [x, y],
                        [x + w, y],
                        [x + w, y + h],
                        [x, y + h]
                    ])
                    return self._warp_perspective(image, pts), pts
            return None, None
            
        pts = board_contour.reshape(4, 2)
        return self._warp_perspective(image, board_contour), pts
        
    def _warp_perspective(self, image, contour):
        pts = contour.reshape(4, 2)
        rect = self._order_points(pts)
        
        dst = np.array([
            [0, 0],
            [self.output_size[0] - 1, 0],
            [self.output_size[0] - 1, self.output_size[1] - 1],
            [0, self.output_size[1] - 1]
        ], dtype="float32")
        
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, self.output_size)
        return warped
        
    def _order_points(self, pts):
        rect = np.zeros((4, 2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]
        
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]
        return rect
