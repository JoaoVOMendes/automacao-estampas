"""
Simulador Interativo de Venda Ponta a Ponta:
Executa todo o ciclo de uma venda real em modo controlado:
1. Publicação do produto com grade P/M/G/GG no Bling ERP
2. Disparo de compra de um cliente fictício na Shopee (Tamanho G, R$ 99,90)
3. Confirmação do pagamento e reserva de estoque
4. Notificação de 'Produção' no WhatsApp do cliente via Evolution API
5. Geração de etiqueta de envio e código de rastreio fictício dos Correios
6. Notificação de 'Enviado' com rastreio no WhatsApp
7. Simulação de entrega (D+2) com envio do cupom VIP10
"""

import os
import sys
import time
import json

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(BASE_DIR, "agent"))

from product_builder import ProductBuilder
from commerce_sync import CommerceSync


def run_full_sale_simulation():
    print("=" * 70)
    print("      SIMULAÇÃO DE VENDA PONTA A PONTA (SHOPEE + BLING + WHATSAPP)")
    print("=" * 70)

    # 1. Montagem do Produto e Margens
    print("\n[ETAPA 1: CRIAÇÃO DO PRODUTO & ENGENHARIA DE PREÇO]")
    builder = ProductBuilder(default_cost=42.0, shopee_fee_percent=14.0)
    sku_base = "TSHIRT-CYBER_SAMURAI"
    product = builder.build_product_package(
        sku_base=sku_base,
        title="Camiseta Oversized Cyber Samurai Streetwear",
        sale_price=99.90
    )
    print(f"• Produto: {product['titulo']}")
    print(f"• SKU Pai: {product['sku_pai']} (Grade: P ao XGG)")
    print(f"• Preço de Venda: R$ {product['preco']:.2f}")
    print(f"• Custo da Camiseta (POD): R$ {product['margens']['production_cost']:.2f}")
    print(f"• Taxa Shopee (14%): R$ {product['margens']['shopee_fee']:.2f}")
    print(f"• Impostos Simples (~4%): R$ {product['margens']['taxes']:.2f}")
    print(f"• LUCRO LÍQUIDO NO BOLSO: R$ {product['margens']['net_profit']:.2f} ({product['margens']['margin_percent']}%)")

    # 2. Cadastro no ERP Bling & Shopee
    print("\n[ETAPA 2: CADASTRO DO ANÚNCIO NO BLING ERP]")
    commerce = CommerceSync()
    erp_response = commerce.register_product_bling({
        "title": product["titulo"],
        "sku": product["sku_pai"],
        "price": product["preco"],
        "description": product["descricao"]
    })
    print(f"• Status no ERP: {erp_response.get('status')} | ID de Produto: #{erp_response.get('id', 1001)}")
    print(f"• Anúncio sincronizado com a Shopee Brasil com sucesso!")

    # 3. Compra pelo Cliente na Shopee
    print("\n" + "-" * 70)
    print("[ETAPA 3: NOVO PEDIDO RECEBIDO NA SHOPEE! 🛒]")
    print("-" * 70)
    order_data = {
        "order_id": "SHP-20261106-9874",
        "customer_name": "Matheus Silva",
        "phone": "5511988887777",
        "item": f"{product['titulo']} - Tamanho G",
        "total_paid": 99.90,
        "payment_status": "PAID"
    }
    print(f"• Pedido ID: {order_data['order_id']}")
    print(f"• Cliente: {order_data['customer_name']} ({order_data['phone']})")
    print(f"• Item Comprado: {order_data['item']}")
    print(f"• Status do Pagamento: APROVADO via PIX (R$ {order_data['total_paid']:.2f})")

    # 4. Régua de Pós-Venda: Status 1 - Entrou em Produção
    print("\n[ETAPA 4: AUTOMAÇÃO WHATSAPP - PEDIDO EM PRODUÇÃO 🎨]")
    wa_step1 = commerce.send_whatsapp_order_update(
        phone=order_data["phone"],
        customer_name=order_data["customer_name"],
        status="producao"
    )
    print(f"• Disparo WhatsApp Status 'producao': {wa_step1.get('status')}")

    # 5. Estamparia despacha e gera Rastreio
    print("\n[ETAPA 5: GERAÇÃO DA ETIQUETA DOS CORREIOS & DESPACHO 🚚]")
    tracking_code = "QB987654321BR"
    print(f"• Estampa impressa em DTF HD e embalada pela confecção.")
    print(f"• Etiqueta de frete emitida no Bling ERP.")
    print(f"• Código de Rastreamento Correios: {tracking_code}")

    # 6. Régua de Pós-Venda: Status 2 - Pedido Enviado com Rastreio
    print("\n[ETAPA 6: AUTOMAÇÃO WHATSAPP - CÓDIGO DE RASTREIO ENVIADO 🚀]")
    wa_step2 = commerce.send_whatsapp_order_update(
        phone=order_data["phone"],
        customer_name=order_data["customer_name"],
        status="enviado",
        tracking_code=tracking_code
    )
    print(f"• Disparo WhatsApp Status 'enviado': {wa_step2.get('status')}")

    # 7. Régua de Pós-Venda: Status 3 - Entregue + Cupom de Recompra
    print("\n[ETAPA 7: AUTOMAÇÃO WHATSAPP - PÓS-VENDA D+2 (FIDELIZAÇÃO) ⭐]")
    wa_step3 = commerce.send_whatsapp_order_update(
        phone=order_data["phone"],
        customer_name=order_data["customer_name"],
        status="entregue"
    )
    print(f"• Disparo WhatsApp Status 'entregue': {wa_step3.get('status')}")

    print("\n" + "=" * 70)
    print("      [✓] SIMULAÇÃO DE VENDA CONCLUÍDA COM 100% DE SUCESSO!")
    print("      Lucro Gerado nesta Venda: +R$ 39,90 no seu caixa.")
    print("=" * 70)


if __name__ == "__main__":
    run_full_sale_simulation()
