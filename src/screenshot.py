import mss
import numpy as np
import cv2
import os

class ScreenCapturer:
    """
    Handles capturing the screen for the AI Chess Assistant.
    Supports multiple monitor setups through mss.
    """
    def __init__(self, output_dir="screenshots"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def capture_screen(self, monitor_idx=0, save=True, filename="screenshot.png"):
        """
        Captures the screen.
        
        Args:
            monitor_idx (int): 0 for all monitors combined, 1 for primary monitor, etc.
            save (bool): Whether to save the captured image to disk.
            filename (str): The filename for the saved image.
            
        Returns:
            np.ndarray: The captured image as a NumPy array in BGR format.
        """
        with mss.mss() as sct:
            if monitor_idx >= len(sct.monitors):
                monitor_idx = 0
            
            monitor = sct.monitors[monitor_idx]
            sct_img = sct.grab(monitor)
            
            # mss returns BGRA, convert to BGR for standard OpenCV usage
            img = np.array(sct_img)
            img_bgr = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            
            if save:
                filepath = os.path.join(self.output_dir, filename)
                cv2.imwrite(filepath, img_bgr)
                
            return img_bgr

if __name__ == "__main__":
    capturer = ScreenCapturer()
    img = capturer.capture_screen()
    print(f"Screen captured successfully. Shape: {img.shape}")
