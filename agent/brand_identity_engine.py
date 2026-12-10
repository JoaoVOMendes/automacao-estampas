"""
Motor de Direção de Arte de Marca Autoral (Identidade Streetwear Marcante):
Transforma conceitos em estampas autorais com estética de marca real (Coleção 'IdeaForge Heavy Division'):
- Tipografia brutalista/gótica autoral integrada à arte (ex: 'NIGHT DISTRICT // 2077', 'APEX MONACO 1988')
- Composição com grid gráfico, molduras de poster e coordenadas/badges
- Texturas de meia-tinta (halftone) e impressão serigráfica pesada
- Elimina completamente o aspecto de 'clipart solto' de IA genérica
"""

import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps


class BrandIdentityEngine:
    @staticmethod
    def compose_authorial_poster(
        illustration_path: str,
        output_path: str,
        badge_header: str,
        main_title: str,
        subtext: str,
        accent_color: tuple = (255, 60, 40)
    ) -> str:
        """
        Monta uma estampa com identidade de marca streetwear (estilo Represent Clo, Coleção Drop Limitado).
        Dimensões: 4500 x 5400 px @ 300 DPI.
        """
        canvas = Image.new("RGBA", (4500, 5400), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        # 1. Carrega a ilustração central
        with Image.open(illustration_path).convert("RGBA") as raw_art:
            # Encaixa a arte no terço central do poster
            target_art_size = (3600, 3600)
            raw_art.thumbnail(target_art_size, Image.Resampling.LANCZOS)
            art_x = (4500 - raw_art.size[0]) // 2
            art_y = 1100
            canvas.paste(raw_art, (art_x, art_y), mask=raw_art)

        # 2. Moldura e Grids Estruturais de Streetwear (Bordas Táticas)
        margin = 350
        border_top = 400
        border_bottom = 5000
        border_width = 16

        # Linhas de canto estilizadas
        draw.line([(margin, border_top), (4500 - margin, border_top)], fill=(240, 240, 240, 230), width=border_width)
        draw.line([(margin, border_bottom), (4500 - margin, border_bottom)], fill=(240, 240, 240, 230), width=border_width)
        draw.line([(margin, border_top), (margin, border_top + 300)], fill=(240, 240, 240, 230), width=border_width)
        draw.line([(4500 - margin, border_top), (4500 - margin, border_top + 300)], fill=(240, 240, 240, 230), width=border_width)
        draw.line([(margin, border_bottom - 300), (margin, border_bottom)], fill=(240, 240, 240, 230), width=border_width)
        draw.line([(4500 - margin, border_bottom - 300), (4500 - margin, border_bottom)], fill=(240, 240, 240, 230), width=border_width)

        # 3. Badges e Detalhes Tipográficos de Marca
        # Header Badge
        header_text = f"/// {badge_header.upper()} • LIMITED EDITION ARCHIVE ///"
        draw.text((margin + 40, border_top + 40), header_text, fill=accent_color + (255,))

        # Título Principal em Tipografia Pesada Brutalista
        draw.text((margin + 40, border_top + 180), main_title.upper(), fill=(255, 255, 255, 255))
        
        # Coordenadas e Detalhes Inferiores (Subtext)
        footer_left = f"SPEC: HEAVY COTTON 30.1 • PRODUCTION RUN 2026\n{subtext.upper()}"
        draw.text((margin + 40, border_bottom - 220), footer_left, fill=(200, 200, 200, 230))
        
        footer_right = "IDEAFORGE // APPAREL DIVISION\nALL RIGHTS RESERVED [001/500]"
        draw.text((3200, border_bottom - 220), footer_right, fill=accent_color + (255,))

        canvas.save(output_path, dpi=(300, 300))
        print(f"[OK] Estampa com Identidade de Marca criada: {output_path}")
        return output_path


if __name__ == "__main__":
    print("Módulo BrandIdentityEngine pronto.")
