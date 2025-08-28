# ocr/rapid_ocr.py
from .base_ocr import BaseOCR
from rapidocr_onnxruntime import RapidOCR
from typing import List, Dict
from PIL import Image
import io


class RapidOCRWrapper(BaseOCR):
    def __init__(self, lang: str = "ch"):
        self.lang = lang
        self.ocr = RapidOCR(lang=lang)

    def recognize(self, img_bytes: bytes) -> List[Dict]:
        try:
            img = Image.open(io.BytesIO(img_bytes))
            
            # 转换为RGB格式以确保OCR兼容性
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            result, _ = self.ocr(img)

            if not result:
                return []

            output = []
            for line in result:
                box, text, score = line
                output.append({
                    "text": text,
                    "box": [
                        [box[0][0], box[0][1]],
                        [box[1][0], box[1][1]],
                        [box[2][0], box[2][1]],
                        [box[3][0], box[3][1]]
                    ],
                    "score": float(score)
                })
            return output
        except Exception as e:
            print(f"RapidOCR识别错误: {e}")
            import traceback
            traceback.print_exc()
            return []

    def close(self):
        pass