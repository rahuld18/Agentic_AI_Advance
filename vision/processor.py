import os
import logging
import warnings
from typing import Optional, List
from PIL import Image
from dotenv import load_dotenv

# Suppress Deprecation/Future Warnings from third-party SDKs (Topic 6: Clean CLI)
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", message=".*urllib3.*")

import google.generativeai as genai

# Topic 7: Configuration Setup
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")
if api_key:
    genai.configure(api_key=api_key)

logger = logging.getLogger("Sentinel.Vision")

class VisionProcessor:
    """
    Topic 7: Multi-Modal Agents.
    Enables the agent to process image inputs and integrate them into the reasoning path.
    """
    def __init__(self, model_name: str = "gemini-3-flash-preview"):
        self.model_name = model_name
        # Note: genai.GenerativeModel will use the configuration set above
        self.model = genai.GenerativeModel(model_name)

    def process_image(self, image_path: str, prompt: str = "Explain this image in detail for an AI agent to use in a task.") -> str:
        """
        Processes an image and returns a text description.
        """
        if not os.path.exists(image_path):
            return f"Error: Image file {image_path} not found."

        try:
            img = Image.open(image_path)
            # Topic 7: Vision + Text Agent
            response = self.model.generate_content([prompt, img])
            
            # Log usage for cost monitor (if integrated)
            # In a real system, we'd extract token counts from response.usage_metadata
            
            logger.info(f"Image processed successfully: {image_path}")
            return response.text
        except Exception as e:
            logger.error(f"Vision processing failed: {e}")
            return f"Error processing image: {str(e)}"

    def get_vision_tool(self):
        """
        Returns a function that can be used as a LangChain tool.
        """
        # This allows the agent to 'decide' to look at an image if a path is provided.
        from langchain.tools import tool
        
        @tool("analyze_image")
        def analyze_image(path: str, query: str = "What is in this image?") -> str:
            """Useful when you need to understand the contents of an image or screenshot."""
            return self.process_image(path, query)
        
        return analyze_image

# Global instance
vision_engine = VisionProcessor()

if __name__ == "__main__":
    # Test (requires image file)
    # print(vision_engine.process_image("sample.png", "What is the text in this image?"))
    pass
