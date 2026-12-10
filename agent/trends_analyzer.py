"""
Mineração e Análise de Tendências em Tempo Real (Fase 1 Reformulada):
- Filtro severo de marcas e marketplaces (Blacklist ampliada)
- Filtro semântico para eliminar buscas transacionais inúteis
- Conexão com Google Trends BR e Global
- Cálculo de Viabilidade Comercial Têxtil
- Integração com o DesignSynthesizer
"""

import json
from typing import List, Dict, Any
from live_trends import LiveTrendsEngine
from design_synthesizer import DesignSynthesizer


TRADEMARK_BLACKLIST = [
    # Marcas globais de calçados/vestuário
    "nike", "adidas", "gucci", "disney", "marvel", "star wars",
    "batman", "pokemon", "naruto", "supreme", "balenciaga", "prada",
    "louis vuitton", "chanel", "jordan", "playstation", "xbox", "nintendo",
    "stussy", "bape", "off-white", "off white", "palace", "kith", "versace",
    "dior", "fendi", "lacoste", "tommy hilfiger", "calvin klein",
    # Marketplaces e lojas de varejo
    "enjoei", "shopee", "mercado livre", "shein", "zara", "renner", "riachuelo",
    "c&a", "cea", "marisa", "dafiti", "aliexpress", "amazon"
]

STOP_WORDS_NOISE = [
    "comprar", "preco", "preço", "barato", "barata", "baratas", "baratos",
    "onde", "loja", "site", "promocao", "promoção", "cupom", "frete",
    "tamanho", "medidas", "tabela", "masculino", "feminino", "infantil",
    "bebe", "bebê", "kit", "lote", "atacado", "como", "qual", "usar"
]


class TrendsAnalyzer:
    def __init__(self, geo: str = "BR"):
        self.geo = geo

    def check_trademark_infringement(self, phrase: str) -> bool:
        """Verifica se há menção a marcas registradas para evitar violações de IP."""
        phrase_lower = phrase.lower()
        for brand in TRADEMARK_BLACKLIST:
            if brand in phrase_lower:
                return True
        return False

    def is_valid_apparel_subject(self, phrase: str) -> bool:
        """Filtra ruídos transacionais que não servem como tese estética de estampa."""
        phrase_lower = phrase.lower().strip()
        
        # Muito curto
        if len(phrase_lower) < 3:
            return False

        # Verifica se contém marcas registradas
        if self.check_trademark_infringement(phrase_lower):
            return False

        # Verifica se é apenas ruído de busca transacional
        words = phrase_lower.split()
        noise_matches = sum(1 for w in words if w in STOP_WORDS_NOISE)
        if noise_matches >= 2 or (len(words) <= 2 and noise_matches >= 1):
            return False

        return True

    def calculate_textile_score(self, growth_score: int, term: str) -> int:
        """
        Calcula o Score de Viabilidade Comercial (0 a 100):
        Score = (Crescimento Google Trends * 0.6) + (Afinidade de Moda Têxtil * 0.4)
        """
        norm_growth = min(100, max(10, int(growth_score / 500) if growth_score > 100 else growth_score))
        bonus = 20 if any(k in term.lower() for k in ["racing", "cyber", "samurai", "space", "vintage", "grunge", "atelier"]) else 0
        final_score = int((norm_growth * 0.6) + (bonus * 2.0))
        return min(98, max(45, final_score))

    def fetch_trending_terms(self) -> List[Dict[str, Any]]:
        """
        Coleta termos em ascensão no nicho de vestuário e cultura urbana.
        Tenta via LiveTrendsEngine (pytrends) com cluster resiliente de fallback.
        """
        terms = []
        try:
            engine = LiveTrendsEngine(geo=self.geo)
            live_results = engine.fetch_live_market_trends()
            for item in live_results:
                raw_t = item["term"]
                if self.is_valid_apparel_subject(raw_t):
                    score = self.calculate_textile_score(item.get("growth_score", 50), raw_t)
                    terms.append({
                        "term": raw_t,
                        "growth_score": item.get("growth_score", 50),
                        "score": score,
                        "origin": item.get("source", "GoogleTrends Live")
                    })
        except Exception as e:
            print(f"[!] Erro na conexão do Google Trends ({e}). Usando cluster curado.")

        curated_trends = [
            {"term": "formula 1 grand prix vintage", "growth_score": 8500, "origin": "FashionIntel Radar"},
            {"term": "japanese cyber samurai techwear", "growth_score": 7200, "origin": "FashionIntel Radar"},
            {"term": "neo tokyo cybernetic mecha helmet", "growth_score": 6800, "origin": "FashionIntel Radar"},
            {"term": "apollo 11 lunar astronaut telemetry", "growth_score": 5400, "origin": "FashionIntel Radar"},
            {"term": "dark botanical toxic flora specimen", "growth_score": 4900, "origin": "FashionIntel Radar"}
        ]

        if len(terms) < 3:
            for item in curated_trends:
                if not any(t["term"] == item["term"] for t in terms):
                    score = self.calculate_textile_score(item["growth_score"], item["term"])
                    terms.append({
                        "term": item["term"],
                        "growth_score": item["growth_score"],
                        "score": score,
                        "origin": item["origin"]
                    })

        terms.sort(key=lambda x: x["score"], reverse=True)
        return terms

    def select_best_niches(self, top_n: int = 3) -> List[Dict[str, Any]]:
        """Retorna os top nichos já sintetizados com tese de design completa."""
        trending = self.fetch_trending_terms()
        selected = trending[:top_n]

        results = []
        for item in selected:
            synthesis = DesignSynthesizer.synthesize(item["term"])
            merged = {**item, **synthesis}
            results.append(merged)

        return results

    def formulate_design_thesis(self, term_data: Dict[str, Any]) -> Dict[str, Any]:
        """Gera a tese completa via DesignSynthesizer."""
        return DesignSynthesizer.synthesize(term_data.get("term", ""))


if __name__ == "__main__":
    analyzer = TrendsAnalyzer()
    top = analyzer.select_best_niches(3)
    print("Top Nichos Minerados e Sintetizados:")
    print(json.dumps(top, indent=2, ensure_ascii=False))
