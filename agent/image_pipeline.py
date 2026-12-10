"""
Pipeline Gráfico Headless:
- Remoção de fundo (rembg)
- Upscaling (Real-ESRGAN CLI com fallback para bicúbico de alta precisão em Pillow)
- Fixação de metadados em 300 DPI
- Padronização de dimensões industriais têxteis (ex: 4500 x 5400 px)
"""

import os
import shutil
import subprocess
from typing import Optional, Tuple
from PIL import Image

try:
    from rembg import remove
    REMBG_AVAILABLE = True
except ImportError:
    REMBG_AVAILABLE = False


class GraphicPipeline:
    def __init__(self, realesrgan_bin: str = "realesrgan-ncnn-vulkan"):
        self.realesrgan_bin = realesrgan_bin

    def remove_background(self, input_path: str, output_path: str) -> str:
        """Remove o fundo da imagem utilizando rembg ou fallback."""
        print(f"[*] Removendo fundo: {input_path} -> {output_path}")
        if REMBG_AVAILABLE:
            with open(input_path, "rb") as inp, open(output_path, "wb") as outp:
                outp.write(remove(inp.read()))
        else:
            print("[!] Aviso: 'rembg' não instalado no ambiente. Copiando imagem original.")
            shutil.copyfile(input_path, output_path)
        return output_path

    def upscale(
        self,
        input_path: str,
        output_path: str,
        scale: int = 4,
        target_size: Optional[Tuple[int, int]] = (4500, 5400)
    ) -> str:
        """
        Executa upscaling usando Real-ESRGAN (se disponível na máquina)
        ou Pillow Lanczos de alta fidelidade como fallback elegante.
        """
        has_realesrgan = shutil.which(self.realesrgan_bin) is not None
        
        if has_realesrgan:
            print(f"[*] Aplicando Real-ESRGAN ({scale}x)...")
            cmd = [
                self.realesrgan_bin,
                "-i", input_path,
                "-o", output_path,
                "-s", str(scale),
                "-n", "realesrgan-x4plus-anime"
            ]
            try:
                subprocess.run(cmd, check=True)
            except Exception as e:
                print(f"[!] Falha no Real-ESRGAN ({e}). Usando fallback Pillow...")
                has_realesrgan = False

        if not has_realesrgan:
            print(f"[*] Aplicando redimensionamento de alta qualidade (Lanczos)...")
            with Image.open(input_path) as img:
                current_w, current_h = img.size
                if target_size:
                    new_size = target_size
                else:
                    new_size = (current_w * scale, current_h * scale)
                
                resized = img.resize(new_size, resample=Image.Resampling.LANCZOS)
                resized.save(output_path)

        return output_path

    def set_dpi_and_dimensions(
        self,
        image_path: str,
        dpi: int = 300,
        target_size: Optional[Tuple[int, int]] = (4500, 5400)
    ) -> str:
        """Fixa metadados industriais de 300 DPI e ajusta tamanho têxtil se necessário."""
        print(f"[*] Fixando densidade {dpi} DPI em: {image_path}")
        with Image.open(image_path) as img:
            img = img.convert("RGBA")
            if target_size and img.size != target_size:
                # Mantém proporção centralizada dentro da área têxtil padrão
                canvas = Image.new("RGBA", target_size, (0, 0, 0, 0))
                img.thumbnail(target_size, Image.Resampling.LANCZOS)
                offset = (
                    (target_size[0] - img.size[0]) // 2,
                    (target_size[1] - img.size[1]) // 2
                )
                canvas.paste(img, offset, mask=img)
                canvas.save(image_path, dpi=(dpi, dpi))
            else:
                img.save(image_path, dpi=(dpi, dpi))
        return image_path

    def process_complete(
        self,
        raw_image_path: str,
        output_image_path: str,
        target_size: Tuple[int, int] = (4500, 5400)
    ) -> str:
        """Executa o ciclo completo da estampa de ponta a ponta."""
        temp_nobg = "temp_nobg.png"
        try:
            self.remove_background(raw_image_path, temp_nobg)
            self.upscale(temp_nobg, output_image_path, scale=4, target_size=target_size)
            self.set_dpi_and_dimensions(output_image_path, dpi=300, target_size=target_size)
            print(f"[OK] Estampa pronta para confeccao industrial: {output_image_path}")
            return output_image_path
        finally:
            if os.path.exists(temp_nobg):
                os.remove(temp_nobg)


if __name__ == "__main__":
    pipeline = GraphicPipeline()
    print("Módulo GraphicPipeline pronto.")
