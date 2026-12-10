"""
Motor Criativo de Engenharia de Prompts para Estamparia Premium:
Eleva o nível estético das artes para o padrão de marcas internacionais (Represent Clo, Off-White, Stüssy, Ed Hardy).
Aplica estilos profissionais de estamparia:
1. Japanese Ukiyo-e Woodblock Streetwear
2. Vintage Botanical & Occult Engraving (Estilo Gravura Século XIX)
3. Cyberpunk Mecha Neo-Tokyo (Linework de Alta Fidelidade)
4. Heavy Grunge Metal & Acid Graphic Tee
"""

import urllib.parse
import urllib.request
import time
import os

STYLES_PROMPT_MAP = {
    "streetwear_samurai": (
        "masterpiece high-end apparel graphic, japanese cyber samurai oni demon warrior, "
        "hyper-detailed fine ink linework, woodblock print texture, ukiyo-e neo-traditional style, "
        "intricate tattoo art, dynamic composition, dramatic lighting, muted luxury streetwear colors, "
        "subtle gold accents, screen printing aesthetic, isolated on pure solid white background, "
        "clean cut edges, 8k resolution vector perfection, no photorealistic humans, no mockup clothes"
    ),
    "vintage_botanical": (
        "masterpiece antique botanical and esoteric illustration, celestial mushroom and wild flora, "
        "19th century copperplate engraving style, vintage encyclopedia lithograph, meticulous stippling and hatching, "
        "sacred geometry accents, earthy dark academia color palette, isolated on pure white background, "
        "ultra-clean silhouette, museum quality linework, high fashion apparel print"
    ),
    "synthwave_retro": (
        "masterpiece retro-futuristic neo-tokyo synthwave aesthetic, 80s anime mecha cyber aesthetic, "
        "bold clean silkscreen vector art, vibrant neon duotone contrasts, crisp geometric borders, "
        "vintage risograph print texture, isolated on pure solid white background, high-end merch print"
    ),
    "heavy_grunge": (
        "masterpiece vintage heavy grunge streetwear graphic, gothic typography with roaring silver wolf and barbed wire, "
        "acid wash dark wear aesthetic, 90s vintage distressed screenprint, hand-drawn dark art illustration, "
        "isolated on pure solid white background, ultra-sharp vector details"
    )
}


class EnhancedPromptEngine:
    @staticmethod
    def enhance_prompt(user_concept: str) -> str:
        """
        Gera prompts limpos, diretos e afiados para estamparia sem sobrecarga de caracteres.
        """
        concept_lower = user_concept.lower()

        if any(w in concept_lower for w in ["f1", "formula", "carro", "race", "racing", "pilot"]):
            base_style = f"vintage 1980s formula 1 grand prix racing car, retro motorsport apparel vector graphic, isolated on solid white background"
        elif any(w in concept_lower for w in ["cyberpunk", "2077", "sci-fi", "mecha", "cyborg"]):
            base_style = f"cyberpunk 2077 night city cyborg samurai warrior, neon duotone streetwear vector art, isolated on solid white background"
        elif any(w in concept_lower for w in ["samurai", "ninja", "japao", "oni"]):
            base_style = f"japanese cyber samurai oni demon, ukiyo-e woodblock streetwear vector print, isolated on solid white background"
        elif any(w in concept_lower for w in ["cogumelo", "mushroom", "botanical"]):
            base_style = f"vintage antique botanical wild mushroom, 19th century copperplate engraving vector art, isolated on solid white background"
        else:
            base_style = f"luxury streetwear apparel vector graphic illustration of {user_concept}, bold lines, isolated on solid white background"

        negative_prompt = "photorealistic, human photo, tshirt mockup, gradient background"
        return base_style, negative_prompt


def generate_high_fashion_art(prompt: str, output_path: str) -> bool:
    """Gera arte usando motor de difusão de vestuário na rota pública estável."""
    enhanced_prompt, negative = EnhancedPromptEngine.enhance_prompt(prompt)
    print(f"[*] Prompt de Alta Fidelidade Têxtil Gerado:")
    print(f"    '{enhanced_prompt}'")

    encoded = urllib.parse.quote(enhanced_prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded}"

    for attempt in range(1, 4):
        try:
            time.sleep(1)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=35) as response:
                with open(output_path, "wb") as f:
                    f.write(response.read())
            print(f"[OK] Arte gerada com sucesso em: {output_path}")
            return True
        except Exception as e:
            print(f"[!] Tentativa {attempt}/3 falhou ({e}). Tentando novamente...")

    return False


if __name__ == "__main__":
    test_out = os.path.join(os.path.dirname(__file__), "..", "assets", "teste_flux_samurai.png")
    generate_high_fashion_art("japanese cyber samurai skull", test_out)
