"""
Template de Camiseta Têxtil Realista (Silhueta Streetwear Proporcional):
- Dimensões: 1500 x 1800 px
- Gola canelada, mangas caídas de modelagem oversized real
- Área nobre de impressão no peito perfeitamente calibrada (x=350, y=320, w=800, h=1050)
"""

from PIL import Image, ImageDraw, ImageFilter


def create_realistic_oversized_tshirt(output_path: str):
    canvas = Image.new("RGBA", (1500, 1800), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # 1. Corpo da Camiseta Oversized (Tonalidade carvão/preto premium #1a1a1a)
    shirt_color = (26, 26, 28, 255)
    shadow_color = (15, 15, 16, 255)

    # Polígono da silhueta da camiseta (ombros caídos, mangas largas)
    body_points = [
        (460, 180),  # Gola esquerda
        (250, 240),  # Ombro esquerdo caído
        (80, 520),   # Manga esquerda ponta inferior
        (260, 640),  # Abertura manga esquerda
        (320, 600),  # Axila esquerda
        (300, 1620), # Barra inferior esquerda
        (1200, 1620),# Barra inferior direita
        (1180, 600), # Axila direita
        (1240, 640), # Abertura manga direita
        (1420, 520), # Manga direita ponta inferior
        (1250, 240), # Ombro direito caído
        (1040, 180), # Gola direita
    ]
    draw.polygon(body_points, fill=shirt_color)

    # 2. Gola Canelada Realista
    draw.ellipse([540, 140, 960, 280], fill=shadow_color)
    draw.ellipse([560, 140, 940, 250], fill=(10, 10, 10, 255))
    draw.arc([540, 140, 960, 280], start=0, end=180, fill=(45, 45, 50, 255), width=16)

    # 3. Dobras sutis de tecido para iluminação
    draw.line([(320, 600), (450, 1100)], fill=(34, 34, 38, 255), width=24)
    draw.line([(1180, 600), (1050, 1100)], fill=(34, 34, 38, 255), width=24)

    # Suaviza as bordas do tecido
    blurred = canvas.filter(ImageFilter.GaussianBlur(radius=1))
    blurred.save(output_path)
    print(f"[OK] Template de camiseta realista criado em: {output_path}")
    return output_path


if __name__ == "__main__":
    from pathlib import Path
    default_out = Path(__file__).resolve().parent.parent / "assets" / "templates" / "tshirt_black_front.png"
    create_realistic_oversized_tshirt(str(default_out))
