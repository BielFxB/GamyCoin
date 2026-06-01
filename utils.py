import os
import sys
from PIL import Image, ImageDraw

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def redimensionar_imagem(caminho_imagem, largura, altura):
    try:
        img = Image.open(caminho_imagem)
        img = img.resize((largura, altura), Image.Resampling.LANCZOS)
        return img
    except Exception as e:
        print(f"Erro ao redimensionar imagem: {e}")
        return None

def tornar_circular(img_pil):
    try:
        img_pil = img_pil.convert("RGBA").resize((100, 100), Image.Resampling.LANCZOS)
        mask = Image.new("L", (100, 100), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, 100, 100), fill=255)

        output = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
        output.paste(img_pil, (0, 0), mask=mask)
        return output
    except:
        return None