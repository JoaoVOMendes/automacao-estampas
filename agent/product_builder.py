"""
Gerador de Produtos Comerciais (Matriz de Tamanhos e Engenharia de Preços):
- Grade padrão de tamanhos têxteis: P, M, G, GG, XGG
- Ficha técnica completa (Algodão 100%, NCM 6109.10.00, Tabela de Medidas)
- Cálculo dinâmico de margem de lucro líquido (Custo POD + Taxas Shopee)
- Formatação de payload padrão para o ERP Bling / Shopee
"""

from typing import Dict, Any, List


TAMANHOS_GRADE = [
    {"tamanho": "P", "largura_cm": 50, "comprimento_cm": 70, "manga_cm": 22},
    {"tamanho": "M", "largura_cm": 53, "comprimento_cm": 72, "manga_cm": 23},
    {"tamanho": "G", "largura_cm": 56, "comprimento_cm": 75, "manga_cm": 24},
    {"tamanho": "GG", "largura_cm": 59, "comprimento_cm": 78, "manga_cm": 25},
    {"tamanho": "XGG", "largura_cm": 62, "comprimento_cm": 81, "manga_cm": 26},
]


class ProductBuilder:
    def __init__(self, default_cost: float = 42.0, shopee_fee_percent: float = 14.0):
        self.default_cost = default_cost
        self.shopee_fee_percent = shopee_fee_percent

    def calculate_margins(self, sale_price: float) -> Dict[str, float]:
        """Calcula impostos, comissão da Shopee e lucro líquido por unidade."""
        shopee_fee = round(sale_price * (self.shopee_fee_percent / 100.0), 2)
        taxes_simples = round(sale_price * 0.04, 2)  # Simples Nacional estimado ~4%
        net_profit = round(sale_price - self.default_cost - shopee_fee - taxes_simples, 2)
        margin_percent = round((net_profit / sale_price) * 100.0, 1) if sale_price > 0 else 0.0

        return {
            "sale_price": sale_price,
            "production_cost": self.default_cost,
            "shopee_fee": shopee_fee,
            "taxes": taxes_simples,
            "net_profit": net_profit,
            "margin_percent": margin_percent
        }

    def build_product_package(
        self,
        sku_base: str,
        title: str,
        sale_price: float = 99.90,
        mockup_url: str = "",
        print_300dpi_url: str = ""
    ) -> Dict[str, Any]:
        """Monta a estrutura de dados completa para cadastro no ERP Bling e Shopee."""
        margins = self.calculate_margins(sale_price)

        variations = []
        for item in TAMANHOS_GRADE:
            tam = item["tamanho"]
            variations.append({
                "sku": f"{sku_base}-{tam}",
                "nome": f"{title} - Tamanho {tam}",
                "tamanho": tam,
                "preco": sale_price,
                "estoque": 99,  # Produção sob demanda (POD virtual)
                "largura_cm": item["largura_cm"],
                "comprimento_cm": item["comprimento_cm"]
            })

        tabela_medidas_txt = "\n".join(
            [f"• {t['tamanho']}: {t['largura_cm']}cm largura x {t['comprimento_cm']}cm altura" for t in TAMANHOS_GRADE]
        )

        descricao = (
            f"Camiseta Oversized Streetwear Premium - Estampa Autoral\n\n"
            f"✨ Tecido: 100% Algodão Penteado Fio 30.1 com toque peletizado macio.\n"
            f"🎨 Impressão: Tecnologia Têxtil Digital HD (300 DPI) com toque zero e alta durabilidade.\n"
            f"👕 Modelagem: Caimento Streetwear confortável e moderno.\n\n"
            f"TABELA DE MEDIDAS (cm):\n{tabela_medidas_txt}\n\n"
            f"Cuidados: Lavar do avesso, não usar alvejante, secar à sombra."
        )

        return {
            "sku_pai": sku_base,
            "titulo": title,
            "preco": sale_price,
            "ncm": "6109.10.00",  # NCM oficial de camisetas de algodão
            "descricao": descricao,
            "variacoes": variations,
            "margens": margins,
            "mockup_url": mockup_url,
            "print_300dpi_url": print_300dpi_url,
            "status": "ready_for_publish"
        }


if __name__ == "__main__":
    builder = ProductBuilder()
    pkg = builder.build_product_package("TSHIRT-CYBER_SAMURAI", "Camiseta Cyber Samurai")
    print(f"Produto montado: {pkg['titulo']} (Preço: R$ {pkg['preco']})")
    print(f"Lucro Líquido por peça: R$ {pkg['margens']['net_profit']} ({pkg['margens']['margin_percent']}%)")
    print(f"Total de variações de tamanho: {len(pkg['variacoes'])}")
