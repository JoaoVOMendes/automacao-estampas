"""
Motor de Tipografia & Enquadramento de Precisão (Versão 4):
- Corrige matematicamente o enquadramento do carro em relação à moldura editorial
- Elimina o buraco de 1117px no fundo
- Cria uma moldura completa (Grid Reticular / Box Fechado ou Respiro Harmônico)
- Integra o carro perfeitamente entre Header e Footer
"""

import os
from PIL import Image, ImageDraw, ImageFont


class HighFashionTypographyEngineV4:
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
    def compose_perfect_framing(
        cls,
        illustration_path: str,
        output_path: str,
        category: str,
        hero_title: str,
        subtitle: str,
        specs_line: str,
        accent_color: tuple = (245, 60, 40),
        framing_mode: str = "balanced" # "balanced" or "framed_box"
    ) -> str:
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        font_hero = cls.get_font("impact", 280)
        font_sub = cls.get_font("arialbd", 75)
        font_badge = cls.get_font("arialbd", 60)
        font_micro = cls.get_font("arial", 42)
        font_large_num = cls.get_font("impact", 450)

        margin = 350
        content_width = 4500 - (margin * 2) # 3800px

        # 1. Carrega a ilustração e calcula dimensões
        with Image.open(illustration_path).convert("RGBA") as raw:
            bbox = raw.getbbox()
            if bbox:
                raw = raw.crop(bbox)
            
            raw_w, raw_h = raw.size
            aspect = raw_h / raw_w

        if framing_mode == "framed_box":
            # Estilo Moldura Técnica / Pôster Reticular:
            # Uma moldura elegante delimita a arte, com cruzamentos nos cantos
            # Header no topo
            draw.text((margin, 380), f"• {category.upper()} • OFFICIAL MERCH ARCHIVE", font=font_badge, fill=accent_color + (255,))
            draw.text((margin, 470), hero_title.upper(), font=font_hero, fill=(255, 255, 255, 255))
            draw.line([(margin, 800), (4500 - margin, 800)], fill=(255, 255, 255, 220), width=12)
            draw.text((margin, 850), subtitle.upper(), font=font_sub, fill=(210, 210, 210, 240))
            draw.text((3200, 850), "CHASSIS SPEC // 01", font=font_badge, fill=accent_color + (255,))

            # Caixa da Moldura do Carro
            box_top = 1050
            box_bottom = 4300
            box_height = box_bottom - box_top # 3250px

            # Moldura com linhas finas e cantos técnicos
            draw.rectangle([(margin, box_top), (4500 - margin, box_bottom)], outline=(255, 255, 255, 90), width=4)
            # Marcas de corte / cantos industriais [+]
            corner_len = 50
            for cx in [margin, 4500 - margin]:
                for cy in [box_top, box_bottom]:
                    draw.line([(cx - corner_len, cy), (cx + corner_len, cy)], fill=accent_color + (255,), width=6)
                    draw.line([(cx, cy - corner_len), (cx, cy + corner_len)], fill=accent_color + (255,), width=6)

            # Marca d'água técnica de fundo dentro da caixa (Número do Chassi / Grade)
            draw.text((margin + 120, box_top + 100), "01", font=font_large_num, fill=(255, 255, 255, 22))

            # Escala do Carro para preencher a moldura harmoniosamente
            # Carro com 3600px de largura
            target_w = 3600
            target_h = int(target_w * aspect)
            scaled_art = raw.resize((target_w, target_h), Image.Resampling.LANCZOS)

            # Centralização exata dentro da caixa delimitada
            art_x = (4500 - target_w) // 2
            art_y = box_top + (box_height - target_h) // 2

            canvas.paste(scaled_art, (art_x, art_y), mask=scaled_art)

            # Rodapé
            footer_top = 4500
            draw.line([(margin, footer_top), (4500 - margin, footer_top)], fill=(255, 255, 255, 140), width=8)
            draw.text((margin, footer_top + 45), specs_line.upper(), font=font_micro, fill=(180, 180, 180, 240))
            draw.text((margin, footer_top + 120), "HIGH PERFORMANCE RACING APPAREL • LIMITED DROP 001/500", font=font_micro, fill=(140, 140, 140, 220))
            draw.text((3200, footer_top + 45), "IDEAFORGE // APPAREL", font=font_badge, fill=(255, 255, 255, 255))
            draw.text((3200, footer_top + 125), "AUTHENTIC MERCHANDISE", font=font_micro, fill=accent_color + (255,))

        else:
            # framing_mode == "balanced" (Equilíbrio de Espaço Negativo Perfeito)
            # Reduz o abismo vertical entre o header e o footer
            # Header
            header_y = 500
            draw.text((margin, header_y), f"• {category.upper()} • OFFICIAL ARCHIVE", font=font_badge, fill=accent_color + (255,))
            draw.text((margin, header_y + 90), hero_title.upper(), font=font_hero, fill=(255, 255, 255, 255))
            draw.line([(margin, header_y + 430), (4500 - margin, header_y + 430)], fill=(255, 255, 255, 220), width=12)
            draw.text((margin, header_y + 470), subtitle.upper(), font=font_sub, fill=(210, 210, 210, 240))
            draw.text((3300, header_y + 470), "GRAND PRIX 1988", font=font_badge, fill=accent_color + (255,))

            header_bottom = header_y + 570 # ~1070px
            footer_top = 4350              # Puxado 300px para cima para fechar a composição

            # Área útil vertical: 4350 - 1070 = 3280px
            # Alocamos o carro com 3900px de largura
            target_w = 3900
            target_h = int(target_w * aspect) # ~2476px
            scaled_art = raw.resize((target_w, target_h), Image.Resampling.LANCZOS)

            # Centralização matemática no vão livre
            art_x = (4500 - target_w) // 2
            available_h = footer_top - header_bottom
            art_y = header_bottom + (available_h - target_h) // 2

            # Fundo técnico sutil de apoio (linhas de telemetria sutis)
            telemetry_y = art_y + target_h + 80
            draw.line([(margin, telemetry_y), (4500 - margin, telemetry_y)], fill=(255, 255, 255, 60), width=3)
            draw.text((margin, telemetry_y + 30), "TELEMETRY DATA // SECTOR 1: 27.4s • SECTOR 2: 31.8s • MAX SPEED: 338 KM/H", font=font_micro, fill=(150, 150, 150, 180))

            canvas.paste(scaled_art, (art_x, art_y), mask=scaled_art)

            # Rodapé
            draw.line([(margin, footer_top), (4500 - margin, footer_top)], fill=(255, 255, 255, 160), width=10)
            draw.text((margin, footer_top + 45), specs_line.upper(), font=font_micro, fill=(180, 180, 180, 240))
            draw.text((margin, footer_top + 120), "PREMIUM STREETWEAR 30.1 HEAVYWEIGHT • DROP 001/500", font=font_micro, fill=(140, 140, 140, 220))
            draw.text((3200, footer_top + 45), "IDEAFORGE // RACING", font=font_badge, fill=(255, 255, 255, 255))
            draw.text((3200, footer_top + 125), "ALL RIGHTS RESERVED", font=font_micro, fill=accent_color + (255,))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estampa gerada ({framing_mode}): {output_path}")
        return output_path
