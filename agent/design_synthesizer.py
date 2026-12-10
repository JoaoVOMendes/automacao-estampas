"""
Sintetizador Semântico de Design Streetwear:
Converte termos brutos minerados em conceitos gráficos de colecionador para vestuário de luxo.
Nunca gera fotografias de pessoas ou roupas genéricas. Foca em:
- Objetos mecânicos e aeronáuticos
- Anatomia, heráldica e flora exótica
- Mecha e robótica cyberpunk
- Geometria brutalista e arquitetura
"""

from typing import Dict, Any


class DesignSynthesizer:
    ARCHETYPES = [
        {
            "id": "motorsport",
            "keywords": ["f1", "racing", "carro", "corrida", "automotivo", "turbo", "motor", "gt", "monaco", "speed"],
            "concept": "Grand Prix Retro Racing",
            "subject": "vintage 1980s formula racing car, dynamic three quarter angle view, four wheels intact, clean crisp vector linework, screenprint poster art, isolated on pure white background, centered subject",
            "style": "box",
            "category": "MOTORSPORT ARCHIVE",
            "subtitle": "TURBOCHARGED V6 • RETRO MONACO SPEC",
            "specs": "CHASSIS: MP4/4 • ENGINE: 1.5L V6 TURBO • 12,500 RPM • BOOST: 4.0 BAR",
            "accent": (245, 60, 40)
        },
        {
            "id": "techwear_mech",
            "keywords": ["techwear", "cyber", "cyberpunk", "mecha", "robô", "droid", "futurista", "tactical", "exoskeleton"],
            "concept": "Cybernetic Division Mech",
            "subject": "futuristic cybernetic tactical mech helmet, neo tokyo techwear aesthetic, glowing cyan visor, clean crisp vector linework, high fashion streetwear apparel graphic, isolated on pure white background, centered subject",
            "style": "box",
            "category": "NEO TOKYO // TECHWEAR ARCHIVE",
            "subtitle": "CYAN VISOR // NEURAL HUD SYSTEM v2.0",
            "specs": "CHASSIS: EXOSKELETON MARK IV • CORE: NEURAL LINK • OVERCLOCK: 4.8 GHZ",
            "accent": (0, 220, 255)
        },
        {
            "id": "cyber_ronin",
            "keywords": ["samurai", "ronin", "oni", "japao", "japones", "tokyo", "katana", "ninja"],
            "concept": "Cyber Samurai Oni Tactical",
            "subject": "cyberpunk oni samurai helmet mask, aggressive sharp vector line art, horns and respirator mask, streetwear graphic, isolated on solid white background, centered subject",
            "style": "grunge",
            "category": "URBAN RONIN // STREET ARCHIVE",
            "subtitle": "CYBERNETIC BLADE • SECTOR 07 TOKYO",
            "specs": "ARMOR: REINFORCED COMPOSITE • ONI TACTICAL AI • COMBAT PROTOCOL ACTIVE",
            "accent": (255, 170, 0)
        },
        {
            "id": "cosmic_space",
            "keywords": ["astronauta", "space", "espaço", "nasa", "lunar", "apollo", "cosmic", "cosmos", "planeta"],
            "concept": "Apollo Lunar Odyssey",
            "subject": "vintage 1970s retro astronaut spacesuit helmet with reflective gold visor, aerospace telemetry gear, clean crisp vector lines, vintage NASA aesthetic, isolated on pure white background, centered subject",
            "style": "minimal",
            "category": "LUNAR ODYSSEY // COSMIC ARCHIVE",
            "subtitle": "APOLLO TELEMETRY • MISSION CONTROL 1971",
            "specs": "SUIT: A7L EXTRAVEHICULAR • OXYGEN: 4.0 PSI • MISSION DURATION: 142 HOURS",
            "accent": (255, 120, 30)
        },
        {
            "id": "botanical_dark",
            "keywords": ["botanical", "mushroom", "cogumelo", "flora", "plant", "natureza", "dark", "skull", "caveira"],
            "concept": "Botanical Specimen & Anatomy",
            "subject": "vintage 19th century botanical engraving of toxic mushroom with intricate gills and anatomical cross section, fine ink etching, isolated on pure white background, centered subject",
            "style": "minimal",
            "category": "HERBARIUM // DARK SPECIMEN",
            "subtitle": "CRYPTOGAMIC BOTANY • ARCHIVAL RECORD",
            "specs": "TAXONOMY: AMANITA SPECIMEN • COLLECTION: BOTANICAL HERBARIUM • 1884",
            "accent": (180, 220, 100)
        },
        {
            "id": "industrial_brutalist",
            "keywords": ["streetwear", "roupas", "dropper", "moda", "estilo", "marca", "oversized", "box", "urban", "heavyweight"],
            "concept": "Industrial Brutalist Atelier",
            "subject": "brutalist geometric eagle emblem with technical crosshairs, sharp architectural lines, luxury streetwear apparel graphic, isolated on pure white background, centered subject",
            "style": "box",
            "category": "ATELIER ARCHIVE // ESSENTIALS",
            "subtitle": "HEAVYWEIGHT 300 GSM • BRUTALIST SPORTS DIVISION",
            "specs": "FABRIC: 100% COMBED COTTON • OVERSIZED FIT • LIMITED RUN 001/300",
            "accent": (230, 230, 230)
        }
    ]

    @classmethod
    def synthesize(cls, term: str) -> Dict[str, Any]:
        """
        Recebe um termo de busca e retorna uma tese estética completa de luxo streetwear.
        """
        term_clean = term.lower().strip()

        # Busca por palavras-chave nos arquétipos mapeados
        for arch in cls.ARCHETYPES:
            if any(k in term_clean for k in arch["keywords"]):
                return {
                    "original_term": term,
                    "concept": arch["concept"],
                    "prompt": arch["subject"],
                    "negative_prompt": "photorealistic person, human face, model wearing clothes, clothing catalog photo, mockup, t-shirt outline, blurry, gradient noise, watermark, low quality, brand logos, messy text",
                    "style": arch["style"],
                    "category": arch["category"],
                    "subtitle": arch["subtitle"],
                    "specs": arch["specs"],
                    "accent": arch["accent"]
                }

        # Fallback inteligente: gera emblema de coleção limpo em vez de foto genérica
        title = " ".join(word.capitalize() for word in term_clean.split())
        return {
            "original_term": term,
            "concept": f"Streetwear Atelier // {title}",
            "prompt": f"luxury streetwear graphic emblem of {term_clean}, sharp vector lines, screenprint aesthetic, high contrast, isolated on solid white background, centered subject",
            "negative_prompt": "photorealistic person, model wearing clothes, photo, watermark, blurry",
            "style": "box",
            "category": "STREETWEAR ARCHIVE // DROP 01",
            "subtitle": "OFFICIAL LIMITED DROP • ATHLETIC ESSENTIALS",
            "specs": "PREMIUM HEAVYWEIGHT COTTON 30.1 • 300 GSM • LIMITED EDITION",
            "accent": (245, 60, 40)
        }
