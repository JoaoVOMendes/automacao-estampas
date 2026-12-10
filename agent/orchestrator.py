"""
Orquestrador Mestre do Antigravity (Modo Coleção: 3 Estampas por Ciclo):
Integra todas as etapas em sequência autônoma para os TOP 3 NICHOS:
1. Mineração de Tendências & Seleção dos 3 Melhores Nichos
2. Geração Gráfica por IA Real para cada um dos 3 temas
3. Pipeline Gráfico Têxtil (Fundo Transparente, 300 DPI, 4500x5400 px)
4. Composição de Mockups Realistas (Feed & Stories) para cada estampa
5. Pré-cadastro dos 3 SKUs no ERP / Sincronização
"""

import os
import sys
import json
from PIL import Image, ImageDraw

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from trends_analyzer import TrendsAnalyzer
from image_generator import HybridImageGenerator
from precision_cutout import PrecisionCutout
from typography_engine_v4 import HighFashionTypographyEngineV4
from multi_style_engine import MultiStyleTypographyEngine
from mockup_engine import MockupEngine
from commerce_sync import CommerceSync
from product_builder import ProductBuilder


def ensure_template_exists(templates_dir: str):
    shirt_path = os.path.join(templates_dir, "tshirt_black_front.png")
    if not os.path.exists(shirt_path):
        shirt = Image.new("RGBA", (1200, 1500), (30, 30, 30, 255))
        draw = ImageDraw.Draw(shirt)
        draw.ellipse([450, 40, 750, 180], fill=(20, 20, 20, 255))
        shirt.save(shirt_path)
    return shirt_path


def run_autonomous_cycle(batch_size: int = 3):
    print("=" * 70)
    print(f"  INICIANDO CICLO AUTÔNOMO: COLEÇÃO DE {batch_size} ESTAMPAS POR RODADA")
    print("=" * 70)

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    templates_dir = os.path.join(base_dir, "assets", "templates")
    outputs_dir = os.path.join(base_dir, "assets", "outputs")
    ensure_template_exists(templates_dir)

    # 1. FASE 1: Seleciona os Top 3 Nichos
    print(f"\n--- [FASE 1: MINERAÇÃO DOS TOP {batch_size} NICHOS EM ALTA] ---")
    analyzer = TrendsAnalyzer()
    top_niches = analyzer.select_best_niches(top_n=batch_size)
    
    print(f"Nichos selecionados para a coleção da semana:")
    for idx, n in enumerate(top_niches, 1):
        print(f"  [{idx}/{batch_size}] '{n['term']}' (Score de Relevância: {n['score']})")

    image_gen = HybridImageGenerator()
    mockup_engine = MockupEngine(templates_dir, outputs_dir)
    commerce = CommerceSync()
    builder = ProductBuilder()

    created_products = []

    # 2. Executa a criação das 3 peças
    for idx, niche in enumerate(top_niches, 1):
        term = niche["term"]
        print(f"\n" + "-" * 70)
        print(f"  PROCESSANDO ESTAMPA [{idx}/{batch_size}]: '{term.upper()}'")
        print("-" * 70)

        thesis = analyzer.formulate_design_thesis(niche)
        slug_sku = "".join(c if c.isalnum() else "_" for c in term).upper()[:16]
        raw_art_path = os.path.join(base_dir, "assets", f"{slug_sku}_raw.png")
        cut_art_path = os.path.join(base_dir, "assets", f"{slug_sku}_cut.png")
        final_stamp_path = os.path.join(outputs_dir, f"{slug_sku}_final_300dpi.png")

        # 2.1 Geração por IA Real com Prompt Gráfico Autêntico
        print(f"[*] 1/4 Gerando arte gráfica de alta definição para '{thesis['concept']}'...")
        image_gen.generate(prompt=thesis["prompt_subject"], output_path=raw_art_path)

        # 2.2 Recorte cirúrgico U2-Net com alpha matting (zero halo)
        print(f"[*] 2/4 Aplicando recorte neural de precisão...")
        PrecisionCutout.clean_cutout(raw_art_path, cut_art_path)

        # 2.3 Composição Editorial de Alta Moda (4500x5400 @ 300 DPI)
        print(f"[*] 3/4 Renderizando tipografia de luxo e grid no estilo [{thesis['style_chosen'].upper()}]...")
        style = thesis["style_chosen"]
        if style == "grunge":
            MultiStyleTypographyEngine.compose_style_1_liquid_grunge(
                illustration_path=cut_art_path,
                output_path=final_stamp_path,
                title=thesis["concept"],
                subtitle=thesis["subtitle"],
                accent_color=thesis["accent"]
            )
        elif style == "minimal":
            MultiStyleTypographyEngine.compose_style_2_swiss_minimal(
                illustration_path=cut_art_path,
                output_path=final_stamp_path,
                catalog_no="N° 01 / ED. 2026",
                title=thesis["concept"].split()[-1].upper(),
                spec_text=thesis["specs"],
                accent_color=thesis["accent"]
            )
        elif style == "bootleg":
            MultiStyleTypographyEngine.compose_style_3_bootleg_tee(
                illustration_path=cut_art_path,
                output_path=final_stamp_path,
                hero_title=thesis["concept"].split()[-1].upper(),
                sub_title=thesis["subtitle"],
                accent_color=thesis["accent"]
            )
        else:
            HighFashionTypographyEngineV4.compose_perfect_framing(
                illustration_path=cut_art_path,
                output_path=final_stamp_path,
                category=thesis["category"],
                hero_title=thesis["concept"].upper(),
                subtitle=thesis["subtitle"],
                specs_line=thesis["specs"],
                accent_color=thesis["accent"],
                framing_mode="framed_box"
            )

        # 2.4 Geração dos Mockups de Camiseta com Enquadramento Real de Streetwear
        print(f"[*] 4/4 Gerando mockups de vitrine com caimento oversized premium...")
        mockup_file = mockup_engine.generate_mockup(
            print_path=final_stamp_path,
            template_name="tshirt_black_front.png",
            output_name=f"{slug_sku}_mockup_full.jpg",
            print_box=(450, 480, 1100, 1260), # Proporção correta de peito/ombros de streetwear
            blend_shadow=True
        )
        mockup_engine.generate_social_formats(mockup_file, prefix=slug_sku)

        # 2.4 Ficha de Produto e Pré-cadastro no ERP
        print(f"[*] 4/4 Gerando grade de tamanhos (P ao XGG) e calculando margem líquida...")
        pkg = builder.build_product_package(
            sku_base=f"TSHIRT-{slug_sku}",
            title=f"Camiseta Oversized {thesis['concept']}",
            sale_price=99.90
        )
        erp_res = commerce.register_product_bling({
            "title": pkg["titulo"],
            "sku": pkg["sku_pai"],
            "price": pkg["preco"],
            "description": pkg["descricao"]
        })
        created_products.append(pkg)
        print(f"[OK] Estampa #{idx} pronta! SKU: {pkg['sku_pai']} (Lucro Líquido: R$ {pkg['margens']['net_profit']}/peça)")

    print("\n" + "=" * 70)
    print(f"  [✓] COLEÇÃO COMPLETA DE {len(created_products)} ESTAMPAS GERADA COM SUCESSO!")
    print("      Todas as peças já estão disponíveis no seu painel web.")
    print("=" * 70)


if __name__ == "__main__":
    run_autonomous_cycle(batch_size=3)
