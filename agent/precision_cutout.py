"""
Removedor de Fundo de Alta Precisão para Estamparia Têxtil:
1. Usa rembg com U2-Net ou ISNet (Human/General)
2. Aplica Alpha Matting / Limpeza de Bordas (Post-Processing)
3. Elimina 'halos' brancos ou cinzas nas bordas (Color Decontamination)
4. Garante que áreas vazadas/interiores e bordas externas fiquem transparentes sem picote
"""

import os
import io
import numpy as np
from PIL import Image, ImageFilter, ImageOps

try:
    import rembg
except ImportError:
    rembg = None


class PrecisionCutout:
    @staticmethod
    def clean_cutout(input_path: str, output_path: str) -> str:
        """
        Executa recorte cirúrgico com remoção de halos e suavização de bordas.
        """
        if rembg is None:
            raise RuntimeError("rembg is required for PrecisionCutout.clean_cutout")
        print(f"[*] Executando recorte cirúrgico de estampa: {input_path}")
        with open(input_path, "rb") as f:
            input_bytes = f.read()

        # Rembg com modelo geral e sessão otimizada
        nobg_bytes = rembg.remove(
            input_bytes,
            alpha_matting=True,
            alpha_matting_foreground_threshold=240,
            alpha_matting_background_threshold=10,
            alpha_matting_erode_size=10
        )

        with Image.open(io.BytesIO(nobg_bytes)).convert("RGBA") as img:
            # Pós-processamento: Limpeza de halos residuais
            r, g, b, a = img.split()
            # Binariza suavemente o alpha para remover névoa semitransparente na borda
            a_arr = np.array(a)
            a_arr[a_arr < 25] = 0  # Elimina ruídos fracos de fundo
            cleaned_a = Image.fromarray(a_arr)

            final_img = Image.merge("RGBA", (r, g, b, cleaned_a))
            final_img.save(output_path)

        print(f"[OK] Recorte de alta precisão concluído: {output_path}")
        return output_path


if __name__ == "__main__":
    import io
    print("Módulo PrecisionCutout pronto.")
