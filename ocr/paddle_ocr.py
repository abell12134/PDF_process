# ocr/paddle_ocr.py
from .base_ocr import BaseOCR
from paddleocr import PaddleOCR
from typing import List, Dict
import numpy as np
from PIL import Image
import io


class PaddleOCRWrapper(BaseOCR):
    def __init__(self, lang: str = "ch"):
        # 禁用PaddleOCR的日志输出
        # logging.getLogger("paddleocr").setLevel(logging.ERROR)
        
        lang_map = {
            "ch": "ch",
            "en": "en",
            "ja": "japan",
            "ko": "korean"
        }
        self.lang = lang_map.get(lang, "ch")
        # 移除 show_log 参数，使用日志设置来控制输出
        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang=self.lang,
            device='cpu'  # 指定使用CPU
        )

    def recognize(self, img_bytes: bytes) -> List[Dict]:
        try:
            img = Image.open(io.BytesIO(img_bytes))
            
            # 转换为RGB格式以确保OCR兼容性
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            img_np = np.array(img)
            result = self.ocr.ocr(img_np)
            
            if not result:
                return []
            
            if len(result) == 0 or not result[0]:
                return []
                
            output = []
            for line in result[0]:
                if len(line) >= 2 and len(line[0]) >= 4:
                    box = [
                        [line[0][0][0], line[0][0][1]],
                        [line[0][1][0], line[0][1][1]],
                        [line[0][2][0], line[0][2][1]],
                        [line[0][3][0], line[0][3][1]]
                    ]
                    output.append({
                        "text": line[1][0],
                        "box": box,
                        "score": float(line[1][1])
                    })
            return output
        except Exception as e:
            print(f"PaddleOCR识别错误: {e}")
            import traceback
            traceback.print_exc()
            return []

    def close(self):
        del self.ocr