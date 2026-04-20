import os
import sys
import logging

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from vision.processor import vision_engine

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Test.Vision")

def test_vision_processing():
    """Tests the VisionProcessor with a sample image."""
    image_path = os.path.join(os.path.dirname(__file__), "data", "test_image.png")
    
    if not os.path.exists(image_path):
        print(f"[ERROR] Test image not found at {image_path}")
        return

    print(f"[INFO] Testing vision module with image: {image_path}")
    
    # Test 1: Describe the image
    print("\n--- Test 1: Image Description ---")
    description = vision_engine.process_image(image_path, "Describe this image in one sentence.")
    print(f"Result: {description}")
    
    # Test 2: Specific question
    print("\n--- Test 2: Specific Question ---")
    answer = vision_engine.process_image(image_path, "What colors are prominent in this image?")
    print(f"Result: {answer}")
    
    if "Error" in description or "Error" in answer:
        print("\n[FAIL] Vision module encountered errors.")
    else:
        print("\n[SUCCESS] Vision module processed images correctly.")

if __name__ == "__main__":
    test_vision_processing()
