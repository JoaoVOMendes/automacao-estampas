"""
Motor de Direção de Arte com 2 Modos Estéticos Profissionais:
1. MODO VINTAGE_ACID (Meia-tinta/Halftone, grão serigráfico, anos 80/90, desgaste sutil, fade no tecido)
2. MODO VECTOR_CLEAN (Linhas secas, hiper-nitidez, alto contraste brutalista, vetor puro sem ruído)
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps


class AestheticModeEngine:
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
    def apply_vintage_halftone(cls, image: Image.Image) -> Image.Image:
        """Aplica textura de meia-tinta serigráfica (halftone/grão têxtil vintage)."""
        r, g, b, a = image.split()
        rgb = Image.merge("RGB", (r, g, b))
        
        # Simula retícula de silkscreen clássica
        gray = rgb.convert("L")
        halftone = gray.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3))
        
        # Leve granulado orgânico
        arr = np.array(halftone).astype(np.float32)
        noise = np.random.normal(0, 12, arr.shape)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        grained = Image.fromarray(arr).convert("RGB")
        
        r2, g2, b2 = grained.split()
        return Image.merge("RGBA", (r2, g2, b2, a))

    @classmethod
    def apply_vector_clean(cls, image: Image.Image) -> Image.Image:
        """Aplica linhas secas, corte ultra afiado de alto contraste sem ruídos."""
        r, g, b, a = image.split()
        # Reforça bordas com nitidez pura (Sharp linework)
        sharp_rgb = Image.merge("RGB", (r, g, b)).filter(ImageFilter.SHARPEN).filter(ImageFilter.EDGE_ENHANCE_MORE)
        
        # Limpeza cirúrgica de transparência
        a_arr = np.array(a)
        a_arr[a_arr < 40] = 0
        a_arr[a_arr >= 40] = 255  # Linha seca binarizada para recorte perfeito
        clean_a = Image.fromarray(a_arr)
        
        r2, g2, b2 = sharp_rgb.split()
        return Image.merge("RGBA", (r2, g2, b2, clean_a))

    @classmethod
    def compose_drop(
        cls,
        illustration_path: str,
        output_path: str,
        style_mode: str,  # "vintage" ou "clean"
        category: str,
        hero_title: str,
        subtitle: str,
        specs_line: str,
        accent_color: tuple = (245, 60, 40)
    ) -> str:
        """
        Monta a estampa aplicando o acabamento escolhido (Vintage Halftone ou Vector Clean).
        Dimensões: 4500 x 5400 px @ 300 DPI.
        """
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        font_hero = cls.get_font("impact", 280)
        font_sub = cls.get_font("arialbd", 80)
        font_badge = cls.get_font("arialbd", 65)
        font_micro = cls.get_font("arial", 46)

        # 1. Carrega a ilustração e aplica o tratamento de estilo escolhido
        with Image.open(illustration_path).convert("RGBA") as raw:
            bbox = raw.getbbox()
            if bbox:
                raw = raw.crop(bbox)

            if style_mode.lower() == "vintage":
                processed_art = cls.apply_vintage_halftone(raw)
            else:
                processed_art = cls.apply_vector_clean(raw)

            # Escala HERO (85% da largura da camiseta)
            target_w = 3800
            aspect = processed_art.size[1] / processed_art.size[0]
            target_h = int(target_w * aspect)
            scaled = processed_art.resize((target_w, target_h), Image.Resampling.LANCZOS)

            # Efeito Overlap: arte central ultrapassa ligeiramente a linha do header
            art_x = (4500 - target_w) // 2
            art_y = 1050

            # Cola a arte
            canvas.paste(scaled, (art_x, art_y), mask=scaled)

        # 2. Header
        margin = 350
        mode_label = "VINTAGE SERIGRAPHY ARCHIVE" if style_mode.lower() == "vintage" else "PRECISION VECTOR LINEWORK"
        header_tag = f"• {category.upper()} • {mode_label}"
        draw.text((margin, 380), header_tag, font=font_badge, fill=accent_color + (255,))

        draw.text((margin, 480), hero_title.upper(), font=font_hero, fill=(255, 255, 255, 255))
        draw.line([(margin, 820), (4500 - margin, 820)], fill=(255, 255, 255, 210), width=14)
        draw.text((margin, 870), subtitle.upper(), font=font_sub, fill=(210, 210, 210, 240))

        # 3. Rodapé Editorial
        footer_top = 4650
        draw.line([(margin, footer_top), (4500 - margin, footer_top)], fill=(255, 255, 255, 140), width=10)
        draw.text((margin, footer_top + 50), specs_line.upper(), font=font_micro, fill=(180, 180, 180, 240))
        draw.text((margin, footer_top + 130), f"PREMIUM APPAREL 30.1 • STYLE MODE: {style_mode.upper()}", font=font_micro, fill=(140, 140, 140, 220))

        draw.text((3150, footer_top + 50), "IDEAFORGE // APPAREL", font=font_badge, fill=(255, 255, 255, 255))
        draw.text((3150, footer_top + 140), "SERIES ID: 001/500", font=font_micro, fill=accent_color + (255,))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estampa ({style_mode.upper()}) gerada em: {output_path}")
        return output_path


if __name__ == "__main__":
    print("Módulo AestheticModeEngine pronto.")
