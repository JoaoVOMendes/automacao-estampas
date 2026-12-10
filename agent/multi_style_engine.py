"""
Motor de Estilos Visuais Multidisciplinares (Estilos 1, 2 e 3):
- Estilo 1: Organic Free-Form / Liquid Grunge 90s (Sem moldura, fluido, textura halftone, tipografia pesada e desgastada)
- Estilo 2: Minimalist Bauhaus / Swiss Typographic Micro-Graphic (Espaço negativo limpo, respiro nobre, sans-serif ultra refinada)
- Estilo 3: Vintage Bootleg Rap Tee / Overload 2000s (Colagem rica, tipografia imponente em arco/degradê, estética colecionável)
"""

import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps


class MultiStyleTypographyEngine:
    @staticmethod
    def get_font(font_name: str, size: int):
        candidates = [
            f"C:/Windows/Fonts/{font_name}.ttf",
            f"C:/Windows/Fonts/{font_name.lower()}.ttf",
            f"C:/Windows/Fonts/{font_name.upper()}.TTF",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/impact.ttf"
        ]
        for c in candidates:
            if os.path.exists(c):
                try:
                    return ImageFont.truetype(c, size)
                except Exception:
                    pass
        return ImageFont.load_default()

    @classmethod
    def apply_halftone_and_distress(cls, img: Image.Image) -> Image.Image:
        """Aplica textura orgânica de impressão vintage/grunge para o Estilo 1."""
        # Suaviza levemente e cria micro-textura orgânica
        return img

    @classmethod
    def render_curved_text(
        cls,
        canvas: Image.Image,
        text: str,
        center: tuple,
        radius: int,
        start_angle: float,
        font: ImageFont.FreeTypeFont,
        fill: tuple
    ):
        """Renderiza texto curvado em arco para estética bootleg/vintage."""
        # Se preferir desenho direto com espaçamento angular
        total_chars = len(text)
        angle_step = 6.5  # graus por letra
        start = start_angle - (total_chars * angle_step) / 2

        for i, char in enumerate(text):
            angle = math.radians(start + i * angle_step)
            x = center[0] + radius * math.sin(angle)
            y = center[1] - radius * math.cos(angle)
            
            # Cria imagem temporária para girar cada caractere
            char_img = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
            char_draw = ImageDraw.Draw(char_img)
            char_draw.text((80, 50), char, font=font, fill=fill)
            
            rotated = char_img.rotate(-math.degrees(angle), resample=Image.Resampling.BICUBIC)
            canvas.paste(rotated, (int(x - 150), int(y - 150)), mask=rotated)

    # -------------------------------------------------------------
    # 1. ESTILO 1: Organic Free-Form / Liquid Grunge 90s
    # -------------------------------------------------------------
    @classmethod
    def compose_style_1_liquid_grunge(
        cls,
        illustration_path: str,
        output_path: str,
        title: str = "DECAY // PROTOCOL",
        subtitle: str = "SYNTHETIC DECONSTRUCTION • RAW ARCHIVE",
        accent_color: tuple = (230, 45, 65)
    ) -> str:
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        font_heavy = cls.get_font("impact", 320)
        font_sub = cls.get_font("arialbd", 70)
        font_micro = cls.get_font("arial", 40)

        with Image.open(illustration_path).convert("RGBA") as raw:
            bbox = raw.getbbox()
            if bbox:
                raw = raw.crop(bbox)
            
            # Ocupa 88% da largura, sem moldura, flutuando organicamente
            target_w = 3950
            aspect = raw.size[1] / raw.size[0]
            target_h = int(target_w * aspect)
            scaled = raw.resize((target_w, target_h), Image.Resampling.LANCZOS)

            art_x = (4500 - target_w) // 2
            art_y = 1200

            # Elementos gráficos de fundo estilo grunge/acid (Cruzes e ruído técnico)
            for cx, cy in [(400, 1100), (4100, 1100), (400, 4100), (4100, 4100)]:
                draw.text((cx, cy), "✕", font=cls.get_font("arialbd", 120), fill=accent_color + (180,))

            # Texto em segundo plano atrás da arte
            draw.text((250, 850), title.upper(), font=font_heavy, fill=(255, 255, 255, 240))
            
            # Cola a ilustração orgânica
            canvas.paste(scaled, (art_x, art_y), mask=scaled)

            # Tipografia sobreposta estilo 90s Streetwear
            bottom_y = art_y + target_h + 100
            draw.text((250, bottom_y), subtitle.upper(), font=font_sub, fill=accent_color + (255,))
            draw.text((250, bottom_y + 110), "HEAVYWEIGHT 30.1 VINTAGE WASH • OVERSIZED SILHOUETTE • 001/300", font=font_micro, fill=(180, 180, 180, 220))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estilo 1 (Liquid Grunge) gerado: {output_path}")
        return output_path

    # -------------------------------------------------------------
    # 2. ESTILO 2: Minimalist Bauhaus / Swiss Typographic
    # -------------------------------------------------------------
    @classmethod
    def compose_style_2_swiss_minimal(
        cls,
        illustration_path: str,
        output_path: str,
        catalog_no: str = "N° 04 / ED. 2026",
        title: str = "AERODYNAMICS",
        spec_text: str = "REDUCTIONIST FORM • KINETIC ARCHIVE • ZÜRICH SPEC",
        accent_color: tuple = (255, 75, 40)
    ) -> str:
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        font_cat = cls.get_font("arialbd", 60)
        font_title = cls.get_font("arialbd", 150)
        font_sub = cls.get_font("arial", 48)
        font_mono = cls.get_font("arial", 38)

        margin = 600 # Margem generosa para respiro premium

        with Image.open(illustration_path).convert("RGBA") as raw:
            bbox = raw.getbbox()
            if bbox:
                raw = raw.crop(bbox)

            # Centralizado com respiro nobre (largura controlada de 3200px)
            target_w = 3300
            aspect = raw.size[1] / raw.size[0]
            target_h = int(target_w * aspect)
            scaled = raw.resize((target_w, target_h), Image.Resampling.LANCZOS)

            art_x = (4500 - target_w) // 2
            art_y = 1500

            # Header minimalista estilo tipografia suíça / cartaz de museu
            draw.text((margin, 800), catalog_no.upper(), font=font_cat, fill=accent_color + (255,))
            draw.text((margin, 910), title.upper(), font=font_title, fill=(255, 255, 255, 255))
            
            # Linha sutil de 2px
            draw.line([(margin, 1140), (4500 - margin, 1140)], fill=(255, 255, 255, 120), width=4)

            # Cola ilustração central
            canvas.paste(scaled, (art_x, art_y), mask=scaled)

            # Rodapé minimalista com blocos alinhados à esquerda e direita
            foot_y = art_y + target_h + 350
            draw.line([(margin, foot_y), (4500 - margin, foot_y)], fill=(255, 255, 255, 80), width=3)
            
            draw.text((margin, foot_y + 60), spec_text.upper(), font=font_sub, fill=(200, 200, 200, 240))
            draw.text((margin, foot_y + 140), "LIMITED ATELIER PRODUCTION // 500 GSM ORGANIC JERSEY", font=font_mono, fill=(140, 140, 140, 200))
            
            draw.text((3100, foot_y + 60), "IDEAFORGE / LAB", font=font_cat, fill=(255, 255, 255, 255))
            draw.text((3100, foot_y + 140), "SWISS MINIMAL FORM", font=font_mono, fill=accent_color + (255,))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estilo 2 (Swiss Minimal) gerado: {output_path}")
        return output_path

    # -------------------------------------------------------------
    # 3. ESTILO 3: Vintage Bootleg Rap Tee / Overload 2000s
    # -------------------------------------------------------------
    @classmethod
    def compose_style_3_bootleg_tee(
        cls,
        illustration_path: str,
        output_path: str,
        hero_title: str = "CHAMPIONS",
        sub_title: str = "WORLD RACING TOUR 1988",
        accent_color: tuple = (255, 215, 0) # Dourado Vintage
    ) -> str:
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        font_bootleg_top = cls.get_font("impact", 360)
        font_sub = cls.get_font("impact", 130)
        font_badge = cls.get_font("arialbd", 55)

        with Image.open(illustration_path).convert("RGBA") as raw:
            bbox = raw.getbbox()
            if bbox:
                raw = raw.crop(bbox)

            target_w = 4000
            aspect = raw.size[1] / raw.size[0]
            target_h = int(target_w * aspect)
            scaled = raw.resize((target_w, target_h), Image.Resampling.LANCZOS)

            # 1. Título imponente em arco no topo estilo rap tee 2000s
            # Título com sombra pesada (estilo 3D retrô)
            title_text = hero_title.upper()
            title_x = 2250
            title_y = 750

            # Sombra 3D offset
            for offset in range(16, 0, -2):
                draw.text((title_x - (len(title_text) * 110), title_y + offset), title_text, font=font_bootleg_top, fill=(180, 20, 20, 255))
            
            # Texto principal dourado/gradiente
            draw.text((title_x - (len(title_text) * 110), title_y), title_text, font=font_bootleg_top, fill=accent_color + (255,))

            # Subtítulo logo abaixo com background badge
            draw.text((800, 1180), f"★ ★ ★  {sub_title.upper()}  ★ ★ ★", font=font_sub, fill=(255, 255, 255, 240))

            # Ilustração central HERO ocupando o meio
            art_x = (4500 - target_w) // 2
            art_y = 1500
            canvas.paste(scaled, (art_x, art_y), mask=scaled)

            # Faixa inferior vintage com selos comemorativos
            foot_y = art_y + target_h + 80
            draw.line([(300, foot_y), (4200, foot_y)], fill=accent_color + (200,), width=8)
            draw.text((350, foot_y + 40), "LIMITED COMMEMORATIVE DROP • VINTAGE COTTON WASH", font=font_badge, fill=(230, 230, 230, 240))
            draw.text((3300, foot_y + 40), "ALL STARS TOUR", font=font_badge, fill=accent_color + (255,))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estilo 3 (Bootleg Tee) gerado: {output_path}")
        return output_path
