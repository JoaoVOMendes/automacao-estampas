"""
Lote Especial de Alta Demanda:
1. Fórmula 1 Vintage Grand Prix Racing (Monaco / Senna aesthetic, sem violar marcas de escuderias)
2. Cyberpunk 2077 Night City Samurai Netrunner
Executa todo o pipeline com FLUX + Recorte Cirúrgico + 300 DPI Industrial + Mockups.
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(BASE_DIR, "agent"))

from prompt_engine import generate_high_fashion_art
from precision_cutout import PrecisionCutout
from image_pipeline import GraphicPipeline
from mockup_engine import MockupEngine


THEMES = [
    {
        "slug": "FORMULA1_RACING",
        "prompt": "vintage 1980s formula 1 grand prix racing car speeding, retro motorsport graphic tee, dynamic motion blur lines, monaco aesthetic, bold typography numbers, vintage screenprint lithograph, isolated on solid white background",
        "title": "Fórmula 1 Vintage Grand Prix"
    },
    {
        "slug": "CYBERPUNK_2077",
        "prompt": "cyberpunk 2077 night city netrunner cyborg character with glowing cyberware implants, samurai cyber katana, yellow and turquoise neon duotone, glitch aesthetic streetwear tee, isolated on pure solid white background",
        "title": "Cyberpunk 2077 Night City"
    }
]


def run_batch():
    templates_dir = os.path.join(BASE_DIR, "assets", "templates")
    outputs_dir = os.path.join(BASE_DIR, "assets", "outputs")
    pipeline = GraphicPipeline()
    mockup_engine = MockupEngine(templates_dir, outputs_dir)

    for idx, item in enumerate(THEMES, 1):
        slug = item["slug"]
        print(f"\n[{idx}/2] Criando: {item['title']}...")
        raw_path = os.path.join(BASE_DIR, "assets", f"{slug}_raw.png")
        cutout_path = os.path.join(BASE_DIR, "assets", f"{slug}_cutout.png")
        final_300dpi = os.path.join(outputs_dir, f"{slug}_final_300dpi.png")

        generate_high_fashion_art(item["prompt"], raw_path)
        PrecisionCutout.clean_cutout(raw_path, cutout_path)
        pipeline.process_complete(cutout_path, final_300dpi, target_size=(4500, 5400))

        mockup_file = mockup_engine.generate_mockup(
            print_path=final_300dpi,
            template_name="tshirt_black_front.png",
            output_name=f"{slug}_mockup_full.jpg",
            print_box=(380, 420, 440, 600),
            blend_shadow=True
        )
        mockup_engine.generate_social_formats(mockup_file, prefix=slug)
        print(f"[OK] {item['title']} concluído com sucesso!")


if __name__ == "__main__":
    run_batch()
