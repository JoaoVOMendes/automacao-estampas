"""
Motor de Tipografia & Poster de Luxo (TrueType Vector Fonts):
- Renderiza tipografia editorial brutalista real com 'Impact' e 'Arial Bold' em alta resolução
- Alinhamento milimétrico, tracking de caracteres espaçados e contraste de alta costura
- Grid visual estruturado com caixas de texto limpas e legíveis
"""

import os
from PIL import Image, ImageDraw, ImageFont


class HighFashionTypographyEngine:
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
        Cria uma estampa editorial com fontes pesadas reais, grid equilibrado e presença de grife.
        Dimensões: 4500 x 5400 px @ 300 DPI.
        """
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        # Fontes Reais do Windows em Alta Definição
        font_hero = cls.get_font("impact", 260)        # Título principal impactante
        font_sub = cls.get_font("arialbd", 85)         # Subtítulo estilizado
        font_badge = cls.get_font("arialbd", 65)       # Badges técnicos
        font_micro = cls.get_font("arial", 48)         # Detalhes e especificações

        # 1. Carrega e redimensiona a ilustração central
        with Image.open(illustration_path).convert("RGBA") as raw:
            # Encaixa a arte no miolo sem invadir a área dos textos
            max_size = (3400, 3200)
            raw.thumbnail(max_size, Image.Resampling.LANCZOS)
            art_x = (4500 - raw.size[0]) // 2
            art_y = 1250
            canvas.paste(raw, (art_x, art_y), mask=raw)

        # 2. Tipografia Superior (Header)
        # Category Badge
        header_tag = f"• {category.upper()} • LIMITED EDITION ARCHIVE"
        draw.text((380, 420), header_tag, font=font_badge, fill=accent_color + (255,))

        # Título Principal Gigante (Hero Title)
        draw.text((380, 530), hero_title.upper(), font=font_hero, fill=(255, 255, 255, 255))

        # Linha Divisória de Alta Precisão
        draw.line([(380, 860), (4120, 860)], fill=(255, 255, 255, 180), width=12)

        # Subtítulo refinado abaixo da linha
        draw.text((380, 920), subtitle.upper(), font=font_sub, fill=(220, 220, 220, 240))

        # 3. Rodapé Editorial (Footer de Marca)
        footer_top = 4680
        draw.line([(380, footer_top), (4120, footer_top)], fill=(255, 255, 255, 140), width=8)

        # Especificações Técnicas Têxteis
        draw.text((380, footer_top + 60), specs_line.upper(), font=font_micro, fill=(180, 180, 180, 240))
        draw.text((380, footer_top + 140), "PREMIUM HEAVYWEIGHT COTTON 30.1 • ACID WASH COLLECTION", font=font_micro, fill=(140, 140, 140, 220))

        # Assinatura de Marca e Código de Série
        draw.text((3100, footer_top + 60), "IDEAFORGE // ARCHIVE", font=font_badge, fill=(255, 255, 255, 255))
        draw.text((3100, footer_top + 150), "SERIES ID: 001/500 • APPAREL DIV.", font=font_micro, fill=accent_color + (255,))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estampa Editorial Finalizada: {output_path}")
        return output_path


if __name__ == "__main__":
    print("Módulo HighFashionTypographyEngine pronto.")
