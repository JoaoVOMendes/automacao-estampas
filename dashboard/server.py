"""
Servidor Web Independente da Central de Estampas (Completo com Sugestão de Temas):
- Sugestão personalizada de temas/prompts para a IA gerar sob demanda
- Upload de artes autorais (processamento automático para 300 DPI e Mockup)
- Exclusão, Favoritos e Mais Vendidas
- Publicação de Produtos na Loja / ERP Bling com grade de tamanhos e cálculo de margem
"""

import os
import sys
import json
import subprocess
from http.server import HTTPServer, SimpleHTTPRequestHandler
import urllib.parse
from PIL import Image

PORT = 5050
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PUBLIC_DIR = os.path.join(os.path.dirname(__file__), "public")
OUTPUTS_DIR = os.path.join(BASE_DIR, "assets", "outputs")
TEMPLATES_DIR = os.path.join(BASE_DIR, "assets", "templates")
METADATA_FILE = os.path.join(os.path.dirname(__file__), "metadata.json")
ORCHESTRATOR_SCRIPT = os.path.join(BASE_DIR, "agent", "orchestrator.py")
WEBHOOK_IDEMPOTENCY_STORE = {}

# Garante acesso aos módulos do agente
sys.path.append(os.path.join(BASE_DIR, "agent"))
from image_pipeline import GraphicPipeline
from mockup_engine import MockupEngine
from product_builder import ProductBuilder
from commerce_sync import CommerceSync, verify_shopify_hmac
from image_generator import HybridImageGenerator
from trends_analyzer import TrendsAnalyzer
from precision_cutout import PrecisionCutout
from typography_engine_v4 import HighFashionTypographyEngineV4
from multi_style_engine import MultiStyleTypographyEngine
from marketplace_connector import (
    DEFAULT_COGS,
    DEFAULT_MARKETPLACE_FEE_PERCENT,
    DEFAULT_SALE_PRICE,
    DEFAULT_TAX_PERCENT,
    summarize_metadata_costs,
)


def load_metadata():
    if not os.path.exists(METADATA_FILE):
        return {"favorites": [], "top_sellers": [], "published": []}
    try:
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"favorites": [], "top_sellers": [], "published": []}


def save_metadata(data):
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


class EstampasHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path.startswith("/outputs/"):
            rel_path = path[len("/outputs/"):]
            return os.path.join(OUTPUTS_DIR, urllib.parse.unquote(rel_path))
        clean_path = path.split("?")[0]
        if clean_path == "/":
            return os.path.join(PUBLIC_DIR, "index.html")
        return os.path.join(PUBLIC_DIR, clean_path.lstrip("/"))

    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_GET(self):
        if self.path.split("?")[0] == "/api/health":
            self.send_json({"status": "ok", "service": "automacao-estampas"})
            return

        if self.path.split("?")[0] == "/api/costs/summary":
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try:
                def _qfloat(key, default):
                    if key not in query:
                        return default
                    val = float(query[key][0])
                    if val < 0:
                        raise ValueError(key)
                    return val

                summary = summarize_metadata_costs(
                    load_metadata(),
                    default_price=_qfloat("default_price", DEFAULT_SALE_PRICE),
                    default_cogs=_qfloat("default_cogs", DEFAULT_COGS),
                    default_fee_percent=_qfloat("fee_percent", DEFAULT_MARKETPLACE_FEE_PERCENT),
                    default_tax_percent=_qfloat("tax_percent", DEFAULT_TAX_PERCENT),
                )
            except (TypeError, ValueError):
                self.send_json({"success": False, "error": "Parametros de custo invalidos"}, 400)
                return
            self.send_json({"success": True, **summary})
            return

        if self.path == "/api/outputs":
            meta = load_metadata()
            files = []
            if os.path.exists(OUTPUTS_DIR):
                for f in os.listdir(OUTPUTS_DIR):
                    fpath = os.path.join(OUTPUTS_DIR, f)
                    if os.path.isfile(fpath):
                        stat = os.stat(fpath)
                        files.append({
                            "name": f,
                            "url": f"/outputs/{f}",
                            "size": stat.st_size,
                            "updatedAt": stat.st_mtime,
                            "isFavorite": f in meta.get("favorites", []),
                            "isTopSeller": f in meta.get("top_sellers", []),
                            "isPublished": f in meta.get("published", [])
                        })
            files.sort(key=lambda x: x["updatedAt"], reverse=True)
            self.send_json({"files": files, "meta": meta})
            return

        # Relatório de Tendências em Tempo Real (Fase 1 Reformulada)
        if self.path == "/api/trends-report":
            try:
                analyzer = TrendsAnalyzer()
                niches = analyzer.select_best_niches(top_n=5)
                self.send_json({"success": True, "niches": niches})
            except Exception as e:
                self.send_json({"success": False, "error": str(e)}, 500)
            return

        super().do_GET()

    def do_POST(self):
        # 1. Gerar por Sugestão de Tema (Personalizado com Estilo Selecionável)
        if self.path == "/api/generate-theme":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            theme_input = body.get("theme", "").strip()
            style = body.get("style", "box")

            if not theme_input:
                self.send_json({"error": "Tema nao informado"}, 400)
                return

            analyzer = TrendsAnalyzer()
            if analyzer.check_trademark_infringement(theme_input):
                self.send_json({"error": "Aviso de IP: O tema digitado contem marcas registradas. Escolha um termo generico/livre."}, 400)
                return

            clean_slug = "".join(c if c.isalnum() else "_" for c in theme_input).upper()[:16]
            raw_path = os.path.join(BASE_DIR, "assets", f"{clean_slug}_raw.png")
            cut_path = os.path.join(BASE_DIR, "assets", f"{clean_slug}_cut.png")
            final_stamp = os.path.join(OUTPUTS_DIR, f"{clean_slug}_final_300dpi.png")

            # Geração com IA
            gen = HybridImageGenerator()
            gen.generate(prompt=theme_input, output_path=raw_path)

            # Recorte cirúrgico de precisão sem halos
            PrecisionCutout.clean_cutout(raw_path, cut_path)

            # Aplica o motor de composição do estilo selecionado
            if style == "grunge":
                MultiStyleTypographyEngine.compose_style_1_liquid_grunge(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    title=clean_slug.replace("_", " "),
                    subtitle="RAW ARCHIVE // DECONSTRUCTION"
                )
            elif style == "minimal":
                MultiStyleTypographyEngine.compose_style_2_swiss_minimal(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    catalog_no="N° 09 / ATELIER",
                    title=clean_slug.replace("_", " "),
                    spec_text="SWISS MINIMAL FORM • REDUCTIONIST ARCHIVE"
                )
            elif style == "bootleg":
                MultiStyleTypographyEngine.compose_style_3_bootleg_tee(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    hero_title=clean_slug.replace("_", " "),
                    sub_title="WORLD TOUR 2026"
                )
            else:
                # Estilo padrão: Box Reticular
                HighFashionTypographyEngineV4.compose_perfect_framing(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    category="STREETWEAR ARCHIVE",
                    hero_title=clean_slug.replace("_", " "),
                    subtitle="EDITORIAL SERIES // DROP 01",
                    specs_line="HEAVYWEIGHT COTTON 30.1 • 500 GSM • AUTHENTIC MERCH",
                    framing_mode="framed_box"
                )

            # Mockups
            mockup_engine = MockupEngine(TEMPLATES_DIR, OUTPUTS_DIR)
            mockup_file = mockup_engine.generate_mockup(
                print_path=final_stamp,
                template_name="tshirt_black_front.png",
                output_name=f"{clean_slug}_mockup_full.jpg",
                print_box=(450, 480, 1100, 1260),
                blend_shadow=True
            )
            mockup_engine.generate_social_formats(mockup_file, prefix=clean_slug)

            self.send_json({"success": True, "slug": clean_slug, "theme": theme_input, "style": style})
            return

        # 2. Upload de arte autoral
        if self.path == "/api/upload":
            content_type = self.headers.get("Content-Type", "")
            if not content_type.startswith("multipart/form-data"):
                self.send_json({"error": "Content-Type invalido"}, 400)
                return

            length = int(self.headers.get("Content-Length", 0))
            body_bytes = self.rfile.read(length)

            # Extração multipart limpa e compatível com Python 3.13/3.14 (sem cgi obsoleto)
            boundary = content_type.split("boundary=")[-1].strip().encode()
            parts = body_bytes.split(b"--" + boundary)
            
            art_name = "AUTORAL"
            style = "box"
            file_data = None

            for part in parts:
                if b'name="artName"' in part:
                    art_name = part.split(b"\r\n\r\n")[1].split(b"\r\n")[0].decode("utf-8").strip()
                elif b'name="style"' in part:
                    style = part.split(b"\r\n\r\n")[1].split(b"\r\n")[0].decode("utf-8").strip()
                elif b'name="artFile"' in part and b"\r\n\r\n" in part:
                    file_data = part.split(b"\r\n\r\n")[1].rstrip(b"\r\n--")

            if not file_data:
                self.send_json({"error": "Arquivo nao enviado"}, 400)
                return

            clean_slug = "".join(c if c.isalnum() else "_" for c in art_name).upper()[:20]
            raw_path = os.path.join(BASE_DIR, "assets", f"{clean_slug}_raw.png")
            cut_path = os.path.join(BASE_DIR, "assets", f"{clean_slug}_cut.png")
            final_stamp = os.path.join(OUTPUTS_DIR, f"{clean_slug}_final_300dpi.png")
            
            with open(raw_path, "wb") as f:
                f.write(file_data)

            PrecisionCutout.clean_cutout(raw_path, cut_path)

            if style == "grunge":
                MultiStyleTypographyEngine.compose_style_1_liquid_grunge(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    title=clean_slug.replace("_", " "),
                    subtitle="RAW ARCHIVE // DECONSTRUCTION"
                )
            elif style == "minimal":
                MultiStyleTypographyEngine.compose_style_2_swiss_minimal(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    catalog_no="N° 09 / ATELIER",
                    title=clean_slug.replace("_", " "),
                    spec_text="SWISS MINIMAL FORM • REDUCTIONIST ARCHIVE"
                )
            elif style == "bootleg":
                MultiStyleTypographyEngine.compose_style_3_bootleg_tee(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    hero_title=clean_slug.replace("_", " "),
                    sub_title="WORLD TOUR 2026"
                )
            else:
                HighFashionTypographyEngineV4.compose_perfect_framing(
                    illustration_path=cut_path,
                    output_path=final_stamp,
                    category="STREETWEAR ARCHIVE",
                    hero_title=clean_slug.replace("_", " "),
                    subtitle="EDITORIAL SERIES // DROP 01",
                    specs_line="HEAVYWEIGHT COTTON 30.1 • 500 GSM • AUTHENTIC MERCH",
                    framing_mode="framed_box"
                )

            mockup_engine = MockupEngine(TEMPLATES_DIR, OUTPUTS_DIR)
            mockup_file = mockup_engine.generate_mockup(
                print_path=final_stamp,
                template_name="tshirt_black_front.png",
                output_name=f"{clean_slug}_mockup_full.jpg",
                print_box=(450, 480, 1100, 1260),
                blend_shadow=True
            )
            mockup_engine.generate_social_formats(mockup_file, prefix=clean_slug)

            self.send_json({"success": True, "slug": clean_slug, "style": style})
            return

        # 3. Rodar Ciclo Autônomo (Mineração de Tendências)
        if self.path == "/api/run-cycle":
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "utf-8"
            proc = subprocess.run([sys.executable, ORCHESTRATOR_SCRIPT], capture_output=True, text=True, env=env)
            self.send_json({
                "success": proc.returncode == 0,
                "output": proc.stdout,
                "error": proc.stderr if proc.returncode != 0 else None
            })
            return

        # 4. Publicar Produto na Loja / ERP (Fase 2)
        if self.path == "/api/publish-product":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            filename = body.get("filename")
            sale_price = float(body.get("price", 99.90))

            sku_slug = filename.split("_")[0]
            builder = ProductBuilder()
            pkg = builder.build_product_package(
                sku_base=f"TSHIRT-{sku_slug}",
                title=f"Camiseta Streetwear {sku_slug}",
                sale_price=sale_price
            )

            commerce = CommerceSync()
            erp_result = commerce.register_product_bling({
                "title": pkg["titulo"],
                "sku": pkg["sku_pai"],
                "price": pkg["preco"],
                "description": pkg["descricao"]
            })

            meta = load_metadata()
            published = meta.get("published", [])
            if filename not in published:
                published.append(filename)
            meta["published"] = published
            save_metadata(meta)

            self.send_json({
                "success": True,
                "product": pkg,
                "erp_result": erp_result
            })
            return

        # 5. Toggle Favorito
        if self.path == "/api/toggle-favorite":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            filename = body.get("filename")
            meta = load_metadata()
            favs = meta.get("favorites", [])
            if filename in favs:
                favs.remove(filename)
                status = False
            else:
                favs.append(filename)
                status = True
            meta["favorites"] = favs
            save_metadata(meta)
            self.send_json({"success": True, "isFavorite": status})
            return

        # 6. Toggle Mais Vendida (Top Seller)
        if self.path == "/api/toggle-topseller":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            filename = body.get("filename")
            meta = load_metadata()
            tops = meta.get("top_sellers", [])
            if filename in tops:
                tops.remove(filename)
                status = False
            else:
                tops.append(filename)
                status = True
            meta["top_sellers"] = tops
            save_metadata(meta)
            self.send_json({"success": True, "isTopSeller": status})
            return

        # 7. Excluir Arquivo
        if self.path == "/api/delete":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            filename = body.get("filename")
            target = os.path.join(OUTPUTS_DIR, filename)
            if os.path.exists(target) and os.path.isfile(target):
                os.remove(target)
                meta = load_metadata()
                meta["favorites"] = [f for f in meta.get("favorites", []) if f != filename]
                meta["top_sellers"] = [f for f in meta.get("top_sellers", []) if f != filename]
                meta["published"] = [f for f in meta.get("published", []) if f != filename]
                save_metadata(meta)
                self.send_json({"success": True})
            else:
                self.send_json({"error": "Arquivo nao encontrado"}, 404)
            return

        # 8. Aprovar / Reprovar Produto
        if self.path.split("?")[0] == "/api/products/approve":
            length = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            except Exception:
                self.send_json({"error": "JSON invalido"}, 400)
                return

            filename = body.get("filename")
            if (
                not isinstance(filename, str)
                or not filename.strip()
                or "/" in filename
                or "\\" in filename
                or ".." in filename
            ):
                self.send_json({"error": "filename invalido"}, 400)
                return

            filename = filename.strip()
            approved = bool(body.get("approved", True))
            meta = load_metadata()
            approved_list = meta.get("approved", [])
            if approved and filename not in approved_list:
                approved_list.append(filename)
            elif not approved and filename in approved_list:
                approved_list.remove(filename)
            meta["approved"] = approved_list
            save_metadata(meta)
            self.send_json({
                "success": True,
                "filename": filename,
                "approved": approved,
                "approved_count": len(approved_list),
            })
            return

        # 9. Webhook de Pedidos POD / Fulfillment (HMAC Shopify + Idempotencia)
        if self.path.split("?")[0] == "/api/webhooks/orders":
            length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(length) if length > 0 else b""
            hmac_header = self.headers.get("X-Shopify-Hmac-Sha256")
            if not verify_shopify_hmac(raw_body, hmac_header):
                self.send_json({"success": False, "error": "Invalid webhook signature"}, 401)
                return

            try:
                body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
                if not isinstance(body, dict):
                    raise ValueError("Webhook body must be a JSON object")
            except Exception:
                self.send_json({"success": False, "error": "JSON invalido"}, 400)
                return

            event_id = self.headers.get("X-Shopify-Webhook-Id")
            try:
                commerce = CommerceSync(idempotency_store=WEBHOOK_IDEMPOTENCY_STORE)
                result = commerce.process_order_webhook(body, event_id=event_id)
            except ValueError as e:
                self.send_json({"success": False, "error": str(e)}, 400)
                return

            self.send_json({"success": True, **result})
            return

        self.send_response(404)
        self.end_headers()


def run():
    os.chdir(PUBLIC_DIR)
    server_address = ("", PORT)
    httpd = HTTPServer(server_address, EstampasHandler)
    print(f"===========================================================")
    print(f"  PAINEL COM SUGESTÃO DE TEMAS ATIVO NA PORTA {PORT}")
    print(f"  Acesse: http://localhost:{PORT}")
    print(f"===========================================================")
    httpd.serve_forever()


if __name__ == "__main__":
    run()
