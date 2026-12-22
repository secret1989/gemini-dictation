from pathlib import Path
from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent
ICON_PATH = BASE_DIR / "app_icon.ico"


def create_icon() -> None:
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer rounded badge
    draw.rounded_rectangle((16, 16, size - 16, size - 16), radius=64, fill="#0f172a", outline="#38bdf8", width=10)

    # Microphone capsule
    draw.rounded_rectangle((96, 56, 160, 148), radius=32, fill="#22c55e")
    # Subtle shine on mic
    draw.rounded_rectangle((108, 70, 122, 126), radius=7, fill="#86efac")

    # Mic cradle arc
    draw.arc((74, 86, 182, 174), start=0, end=180, fill="#f8fafc", width=12)

    # Mic stand
    draw.line((128, 174, 128, 202), fill="#f8fafc", width=12)
    draw.line((96, 202, 160, 202), fill="#f8fafc", width=12)

    img.save(
        ICON_PATH,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print(f"ICON_CREATED: {ICON_PATH}")


if __name__ == "__main__":
    create_icon()
