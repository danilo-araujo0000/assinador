import base64
import io
from PIL import Image, ImageDraw, ImageFont

def create_pdf_icon():
    # Create a 32x32 image with transparency
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Draw a red document shape
    draw.rectangle([6, 2, 26, 30], fill="#D32F2F", outline="#B71C1C")
    
    # Draw "PDF" text (simplified as lines or just white rect)
    draw.rectangle([10, 8, 22, 10], fill="white")
    draw.rectangle([10, 14, 22, 16], fill="white")
    draw.rectangle([10, 20, 18, 22], fill="white")
    
    # Save to bytes
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    b64_str = base64.b64encode(buffer.getvalue()).decode('utf-8')
    print(b64_str)

if __name__ == "__main__":
    create_pdf_icon()
