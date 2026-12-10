"""
Motor de Tipografia & Poster de Luxo (Versão Expandida - Ilustração Gigante no Peito):
- Expande a ilustração central para ocupar 85% a 90% da largura total da camiseta
- Tipografia superior compactada e imponente (estilo póster esportivo internacional)
- Zero espaço vazio ocioso: a arte 'salta' aos olhos
"""

import os
from PIL import Image, ImageDraw, ImageFont


class HighFashionTypographyEngineV3:
    @staticmethod
    def get_font(font_name: str, size: int):
        font_paths = [
            f"C:/Windows/Fonts/{font_name}.ttf",
            f"C:/Windows/Fonts/{font_name.lower()}.ttf",
            "C:/Windows/Fonts/arialbd.ttf"
        ]
        for p in font_paths:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
        return ImageFont.load_default()

    @classmethod
    def compose_streetwear_drop(
        cls,
        illustration_path: str,
        output_path: str,
        category: str,
        hero_title: str,
        subtitle: str,
        specs_line: str,
        accent_color: tuple = (245, 60, 40)
    ) -> str:
        """
        Monta uma estampa com o carro GIGANTE ocupando o centro da moldura.
        Dimensões: 4500 x 5400 px @ 300 DPI.
        """
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        font_hero = cls.get_font("impact", 280)
        font_sub = cls.get_font("arialbd", 80)
        font_badge = cls.get_font("arialbd", 65)
        font_micro = cls.get_font("arial", 46)

        # 1. Carrega e expande a ilustração para tamanho HERO (Ocupando quase toda a largura)
        with Image.open(illustration_path).convert("RGBA") as raw:
            # Corta eventuais margens transparentes
            bbox = raw.getbbox()
            if bbox:
                raw = raw.crop(bbox)

            # Escala para preencher 3800px de largura (85% da estampa inteira)
            target_w = 3800
            aspect = raw.size[1] / raw.size[0]
            target_h = int(target_w * aspect)

            scaled_art = raw.resize((target_w, target_h), Image.Resampling.LANCZOS)
            art_x = (4500 - target_w) // 2
            art_y = 1120  # Posição logo abaixo do título

            canvas.paste(scaled_art, (art_x, art_y), mask=scaled_art)

        # 2. Tipografia Superior (Header)
        margin = 350
        header_tag = f"• {category.upper()} • OFFICIAL MERCH ARCHIVE"
        draw.text((margin, 380), header_tag, font=font_badge, fill=accent_color + (255,))

        draw.text((margin, 480), hero_title.upper(), font=font_hero, fill=(255, 255, 255, 255))
        draw.line([(margin, 820), (4500 - margin, 820)], fill=(255, 255, 255, 200), width=14)
        draw.text((margin, 870), subtitle.upper(), font=font_sub, fill=(210, 210, 210, 240))

        # 3. Rodapé Editorial
        footer_top = 4650
        draw.line([(margin, footer_top), (4500 - margin, footer_top)], fill=(255, 255, 255, 140), width=10)
        draw.text((margin, footer_top + 50), specs_line.upper(), font=font_micro, fill=(180, 180, 180, 240))
        draw.text((margin, footer_top + 130), "PREMIUM HEAVYWEIGHT COTTON 30.1 • RETRO RACING DROP", font=font_micro, fill=(140, 140, 140, 220))

        draw.text((3150, footer_top + 50), "IDEAFORGE // APPAREL", font=font_badge, fill=(255, 255, 255, 255))
        draw.text((3150, footer_top + 140), "LIMITED DROP: 001/500", font=font_micro, fill=accent_color + (255,))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estampa com Carro Gigante criada: {output_path}")
        return output_path


if __name__ == "__main__":
    print("Módulo HighFashionTypographyEngineV3 pronto.")
