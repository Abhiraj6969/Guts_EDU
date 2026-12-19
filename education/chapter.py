"""Build a readable chapter notebook and animate its process diagram locally."""
import base64
import io
import textwrap
from PIL import Image, ImageDraw, ImageFont


def chapter_diagram(steps):
    if not steps:
        return ""
    try:
        font = ImageFont.truetype("segoeui.ttf", 19)
    except OSError:
        font = ImageFont.load_default()
    labels = ["\n".join(textwrap.wrap(step, width=44)) for step in steps[:6]]
    heights = [32 + 25 * (label.count("\n") + 1) for label in labels]
    frames = []
    for active in range(len(labels)):
        frame = Image.new("RGB", (560, sum(heights) + 18), "#123c38")
        draw = ImageDraw.Draw(frame)
        y = 8
        for idx, (label, height) in enumerate(zip(labels, heights)):
            bottom = y + height - 14
            draw.rounded_rectangle((12, y, 548, bottom), radius=10,
                                   fill="#f3ce78" if idx == active else "#28564e")
            draw.multiline_text((26, y + 8), label, font=font,
                                fill="#182927" if idx == active else "white")
            if idx + 1 < len(labels):
                draw.line((280, bottom, 280, bottom+12), fill="white", width=2)
                draw.polygon([(276,bottom+8),(284,bottom+8),(280,bottom+13)],fill="white")
            y += height
        frames.append(frame)
    output = io.BytesIO()
    frames[0].save(output, format="GIF", save_all=True, append_images=frames[1:], duration=1100, loop=0)
    return "data:image/gif;base64," + base64.b64encode(output.getvalue()).decode("ascii")
