"""
Gerador de Lote de Demonstração (2 Estampas de Alto Padrão Streetwear):
- Peça 1: "vintage botanical mushroom occult engraving" (Estilo Gravura Século XIX)
- Peça 2: "cyberpunk mecha dragon neo tokyo" (Estilo Tatuagem Oriental/Cibernética)
Executa todo o pipeline com FLUX + Recorte Cirúrgico + 300 DPI + Mockup de Camiseta Preta.
"""

import os
import sys
import time

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(BASE_DIR, "agent"))

from prompt_engine import generate_high_fashion_art
from precision_cutout import PrecisionCutout
from image_pipeline import GraphicPipeline
from mockup_engine import MockupEngine


DEMO_THEMES = [
    {
        "slug": "BOTANICAL_MUSHROOM",
        "prompt": "vintage antique botanical wild mushroom and flora, celestial sacred geometry, 19th century copperplate engraving style, museum quality linework",
        "title": "Vintage Botanical Mushroom"
    },
    {
        "slug": "CYBER_DRAGON",
        "prompt": "fierce japanese cyber dragon mecha serpentine creature, neo tokyo cyberpunk aesthetic, intricate scale linework, ukiyo-e woodblock style",
        "title": "Cyberpunk Mecha Dragon"
    }
]


def run_demo():
    print("=" * 65)
    print("  GERANDO 2 NOVAS ESTAMPAS DE ALTA FIDELIDADE (FLUX + CIRÚRGICO)")
    print("=" * 65)

    templates_dir = os.path.join(BASE_DIR, "assets", "templates")
    outputs_dir = os.path.join(BASE_DIR, "assets", "outputs")
    pipeline = GraphicPipeline()
    mockup_engine = MockupEngine(templates_dir, outputs_dir)

    for idx, item in enumerate(DEMO_THEMES, 1):
        slug = item["slug"]
        print(f"\n[{idx}/2] Criando: {item['title']}...")
        raw_path = os.path.join(BASE_DIR, "assets", f"{slug}_raw.png")
        cutout_path = os.path.join(BASE_DIR, "assets", f"{slug}_cutout.png")
        final_300dpi = os.path.join(outputs_dir, f"{slug}_final_300dpi.png")

        # 1. Geração com modelo FLUX
        generate_high_fashion_art(item["prompt"], raw_path)

        # 2. Recorte cirúrgico com alpha matting
        PrecisionCutout.clean_cutout(raw_path, cutout_path)

        # 3. 300 DPI Têxtil
        pipeline.process_complete(cutout_path, final_300dpi, target_size=(4500, 5400))

        # 4. Mockups (Feed e Stories)
        mockup_file = mockup_engine.generate_mockup(
            print_path=final_300dpi,
            template_name="tshirt_black_front.png",
            output_name=f"{slug}_mockup_full.jpg",
            print_box=(380, 420, 440, 600),
            blend_shadow=True
        )
        mockup_engine.generate_social_formats(mockup_file, prefix=slug)
        print(f"[OK] {item['title']} finalizado!")

    print("\n" + "=" * 65)
    print("  [✓] AS 2 NOVAS ESTAMPAS FORAM GERADAS COM SUCESSO!")
    print("=" * 65)


if __name__ == "__main__":
    run_demo()
