from PIL import Image, ImageDraw
import base64
import io

def create_icon(name, draw_func, size=(32, 32), color="#FFFFFF"):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_func(draw, size, color)
    
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    b64_str = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return b64_str

def draw_print(draw, size, color):
    # Printer body
    draw.rectangle([4, 12, 28, 24], fill=color)
    # Paper input
    draw.rectangle([8, 4, 24, 12], outline=color, width=2)
    # Paper output
    draw.rectangle([8, 20, 24, 28], fill=color) # extend body
    draw.rectangle([10, 22, 22, 30], fill="white") # paper
    draw.rectangle([10, 22, 22, 30], outline=color, width=1)

def draw_save(draw, size, color):
    # Floppy disk
    draw.rectangle([4, 4, 28, 28], fill=color)
    draw.rectangle([10, 4, 22, 12], fill="#333333") # Shutter
    draw.rectangle([8, 18, 24, 28], fill="#333333") # Label area

def draw_prev(draw, size, color):
    # Left arrow
    draw.polygon([(24, 4), (8, 16), (24, 28)], fill=color)

def draw_next(draw, size, color):
    # Right arrow
    draw.polygon([(8, 4), (24, 16), (8, 28)], fill=color)

def draw_sign(draw, size, color):
    # Pen nib
    draw.polygon([(22, 4), (28, 10), (14, 24), (8, 18)], fill=color) # Body
    draw.polygon([(14, 24), (8, 18), (6, 26)], fill=color) # Tip

icons = {
    "ICON_PRINT": draw_print,
    "ICON_SAVE": draw_save,
    "ICON_PREV": draw_prev,
    "ICON_NEXT": draw_next,
    "ICON_SIGN": draw_sign
}

with open("icons.py", "w") as f:
    f.write("import base64\n")
    f.write("import io\n")
    f.write("from tkinter import PhotoImage\n\n")
    
    for name, func in icons.items():
        b64 = create_icon(name, func)
        f.write(f'{name} = "{b64}"\n')
    
    f.write("\ndef get_icon(b64_str):\n")
    f.write("    return PhotoImage(data=b64_str)\n")

print("icons.py generated successfully.")
