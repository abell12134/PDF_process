# processor/image_processor.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ocr.base_ocr import BaseOCR
from .paragraph_parser import ParagraphParse
from typing import List, Dict
import io
from PIL import Image


class ImageProcessor:
    def __init__(self, ocr_engine: BaseOCR):
        self.ocr_engine = ocr_engine
        self.paragraph_parser = ParagraphParse(
            get_info=lambda tb: (tb["box"], tb["text"]),
            set_end=lambda tb, sep: tb.update({"end": sep})
        )

    def process_image(self, img_path: str) -> List[Dict]:
        try:
            with open(img_path, "rb") as f:
                img_bytes = f.read()
            return self._process_image_bytes(img_bytes)
        except Exception as e:
            print(f"处理图片失败: {e}")
            return []

    def _process_image_bytes(self, img_bytes: bytes) -> List[Dict]:
        try:
            # 执行OCR识别
            ocr_result = self.ocr_engine.recognize(img_bytes)

            # 转换为文本块格式
            text_blocks = []
            for item in ocr_result:
                text_blocks.append({
                    "box": item["box"],
                    "text": item["text"],
                    "from": "ocr",
                    "end": "",
                    "score": item["score"]
                })

            # 段落解析
            return self.paragraph_parser.run(text_blocks)
        except Exception as e:
            print(f"图片处理错误: {e}")
            return []