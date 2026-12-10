"""
Módulo de Gestão Remota via WhatsApp (Evolution API):
- Envia cartão de aprovação com mockups e detalhes da estampa gerada para o número do administrador
- Processa respostas do admin ('SIM', 'APROVAR', 'REJEITAR', 'RODAR CICLO')
- Executa ações no ERP / Shopee mediante confirmação remota
"""

import os
import requests
from typing import Dict, Any, Optional


class WhatsAppAdminManager:
    def __init__(
        self,
        admin_phone: Optional[str] = None,
        evolution_url: Optional[str] = None,
        evolution_key: Optional[str] = None,
        instance_name: Optional[str] = None
    ):
        self.admin_phone = admin_phone or os.getenv("ADMIN_WHATSAPP_PHONE", "5511999999999")
        self.evolution_url = evolution_url or os.getenv("EVOLUTION_API_URL", "http://localhost:8080")
        self.evolution_key = evolution_key or os.getenv("EVOLUTION_API_KEY", "")
        self.instance_name = instance_name or os.getenv("WHATSAPP_INSTANCE_NAME", "estampas_bot")

    def notify_approval_request(self, batch_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Envia mensagem formatada com foto ou resumo para aprovação do gestor.
        """
        sku = batch_info.get("sku", "TSHIRT-EXP")
        niche = batch_info.get("niche", "Streetwear")
        concept = batch_info.get("concept", "Design Autoral")
        price = batch_info.get("price", "99.90")

        text = (
            f"👕 *[ANTIGRAVITY] NOVA ESTAMPA PRONTA PARA APROVAÇÃO*\n\n"
            f"• *SKU:* `{sku}`\n"
            f"• *Nicho:* {niche}\n"
            f"• *Conceito:* {concept}\n"
            f"• *Preço Sugerido:* R$ {price}\n"
            f"• *Resolução:* 4500x5400 px @ 300 DPI\n\n"
            f"Responda com:\n"
            f"👉 *APROVAR {sku}* (para publicar na Shopee e Bling)\n"
            f"❌ *REJEITAR {sku}* (para descartar)"
        )

        url = f"{self.evolution_url}/message/sendText/{self.instance_name}"
        headers = {
            "apikey": self.evolution_key,
            "Content-Type": "application/json"
        }
        payload = {
            "number": self.admin_phone,
            "textMessage": {"text": text}
        }

        print(f"[*] Solicitando aprovação remota ao admin ({self.admin_phone})...")
        if not self.evolution_key or "sua_evolution" in self.evolution_key:
            print("[!] Modo Sandbox: Evolution API key não configurada. Notificação admin simulada:")
            print(f"{text}")
            return {"status": "success", "simulated": True}

        try:
            res = requests.post(url, json=payload, headers=headers, timeout=10)
            res.raise_for_status()
            return res.json()
        except Exception as e:
            print(f"[!] Erro ao notificar admin: {e}")
            return {"status": "error", "message": str(e)}

    def handle_incoming_admin_command(self, sender: str, message_text: str) -> Dict[str, Any]:
        """
        Processa comandos recebidos via Webhook da Evolution API do número do gestor.
        """
        clean_msg = message_text.strip().upper()
        print(f"[*] Comando recebido de {sender}: '{clean_msg}'")

        if "APROVAR" in clean_msg or clean_msg == "SIM":
            # Extrai o SKU ou pega o último gerado
            sku = clean_msg.replace("APROVAR", "").strip() or "ULTIMO_GERADO"
            return {
                "action": "publish_approved",
                "sku": sku,
                "reply": f"✅ Perfeito! Lançamento do SKU {sku} confirmado e enviado para o Bling ERP e Shopee!"
            }
        elif "REJEITAR" in clean_msg or clean_msg == "NAO" or clean_msg == "NÃO":
            sku = clean_msg.replace("REJEITAR", "").strip() or "ULTIMO_GERADO"
            return {
                "action": "reject",
                "sku": sku,
                "reply": f"🗑️ Estampa {sku} descartada do catálogo."
            }
        elif "RODAR CICLO" in clean_msg or clean_msg == "GERAR NOVO":
            return {
                "action": "trigger_new_cycle",
                "reply": "🚀 Iniciando novo ciclo de mineração e geração de estampas em background..."
            }
        else:
            return {
                "action": "unknown",
                "reply": "❓ Comando não reconhecido. Use: APROVAR [SKU], REJEITAR [SKU] ou RODAR CICLO."
            }


if __name__ == "__main__":
    manager = WhatsAppAdminManager()
    manager.notify_approval_request({
        "sku": "TSHIRT-CYBER_SAMURAI",
        "niche": "Japanese Cyber Samurai",
        "concept": "Streetwear com traço de xilogravura digital",
        "price": "99.90"
    })
