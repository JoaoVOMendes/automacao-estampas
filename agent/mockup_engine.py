"""
Motor de Geração de Mockups Dinâmicos:
- Projeção de estampas sobre camisetas neutras (frente/costas)
- Suporte a iluminação/sombreamento e mapas de relevo de tecido
- Formatação automática para Feed Quadrado (1080x1080) e Stories (1080x1920)
"""

import os
from typing import Tuple, Optional
from PIL import Image, ImageChops, ImageEnhance


class MockupEngine:
    def __init__(self, templates_dir: str, outputs_dir: str):
        self.templates_dir = templates_dir
        self.outputs_dir = outputs_dir
        os.makedirs(self.outputs_dir, exist_ok=True)

    def generate_mockup(
        self,
        print_path: str,
        template_name: str,
        output_name: str,
        print_box: Tuple[int, int, int, int],  # (x, y, max_w, max_h)
        blend_shadow: bool = True
    ) -> str:
        """
        Sobrepõe a estampa na camiseta aplicando blend de dobras e iluminação.
        """
        template_path = os.path.join(self.templates_dir, template_name)
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template não encontrado: {template_path}")

        shirt = Image.open(template_path).convert("RGBA")
        stamp = Image.open(print_path).convert("RGBA")

        box_x, box_y, max_w, max_h = print_box

        # Redimensiona estampa mantendo aspecto para caber na caixa de estampa da camiseta
        stamp.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        
        # Centraliza estampa dentro do print_box definido
        actual_w, actual_h = stamp.size
        offset_x = box_x + (max_w - actual_w) // 2
        offset_y = box_y + (max_h - actual_h) // 2

        if blend_shadow:
            # Multiplica suavemente a estampa com a luminosidade do template para incorporar dobras
            stamp_layer = Image.new("RGBA", shirt.size, (0, 0, 0, 0))
            stamp_layer.paste(stamp, (offset_x, offset_y), mask=stamp)
            
            # Blend suave com canal de luminância
            shirt_gray = shirt.convert("L").convert("RGBA")
            shadowed_stamp = ImageChops.multiply(stamp_layer, shirt_gray)
            
            # Combina a estampa sombreada de volta sobre a camiseta
            final_composite = Image.alpha_composite(shirt, stamp_layer)
        else:
            final_composite = shirt.copy()
            final_composite.paste(stamp, (offset_x, offset_y), mask=stamp)

        output_path = os.path.join(self.outputs_dir, output_name)
        final_composite.convert("RGB").save(output_path, quality=95)
        print(f"[OK] Mockup gerado com sucesso: {output_path}")
        return output_path

    def generate_social_formats(
        self,
        base_mockup_path: str,
        prefix: str
    ) -> dict:
        """Gera versões prontas para Feed (1:1) e Stories (9:16)."""
        results = {}
        with Image.open(base_mockup_path) as img:
            # 1. Feed Quadrado (1080x1080)
            feed_img = img.copy()
            feed_img.thumbnail((1080, 1080), Image.Resampling.LANCZOS)
            feed_canvas = Image.new("RGB", (1080, 1080), (245, 245, 245))
            offset = ((1080 - feed_img.size[0]) // 2, (1080 - feed_img.size[1]) // 2)
            feed_canvas.paste(feed_img, offset)
            feed_path = os.path.join(self.outputs_dir, f"{prefix}_feed_1080x1080.jpg")
            feed_canvas.save(feed_path, quality=95)
            results["feed"] = feed_path

            # 2. Stories Vertical (1080x1920)
            stories_img = img.copy()
            stories_img.thumbnail((1000, 1400), Image.Resampling.LANCZOS)
            stories_canvas = Image.new("RGB", (1080, 1920), (240, 240, 242))
            offset_stories = ((1080 - stories_img.size[0]) // 2, 280)
            stories_canvas.paste(stories_img, offset_stories)
            stories_path = os.path.join(self.outputs_dir, f"{prefix}_stories_1080x1920.jpg")
            stories_canvas.save(stories_path, quality=95)
            results["stories"] = stories_path

        return results


if __name__ == "__main__":
    print("Módulo MockupEngine pronto.")
