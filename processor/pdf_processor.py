# processor/pdf_processor.py
import fitz  # PyMuPDF


from typing import List, Dict, Optional
import io
from PIL import Image

from .paragraph_parser import ParagraphParse
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ocr.base_ocr import BaseOCR


class PDFProcessor:
    def __init__(self, ocr_engine: BaseOCR, password: str = ""):
        self.ocr_engine = ocr_engine
        self.password = password
        self.doc = None
        self.paragraph_parser = ParagraphParse(
            get_info=lambda tb: (tb["box"], tb["text"]),
            set_end=lambda tb, sep: tb.update({"end": sep})
        )

    def load_document(self, path: str) -> bool:
        try:
            self.doc = fitz.open(path)
            if self.doc.is_encrypted and not self.doc.authenticate(self.password):
                raise Exception("密码错误或文档已加密")
            return True
        except Exception as e:
            print(f"加载文档失败: {e}")
            return False

    def extract_images(self, page_num: int) -> List[Dict]:
        if not self.doc or page_num < 0 or page_num >= len(self.doc):
            return []

        page = self.doc[page_num]
        images = []
        img_list = page.get_images(full=True)

        for img in img_list:
            xref = img[0]
            base_image = self.doc.extract_image(xref)
            img_bytes = base_image["image"]
            img_rect = page.get_image_rects(xref)[0]

            images.append({
                "bytes": img_bytes,
                "bbox": [img_rect.x0, img_rect.y0, img_rect.x1, img_rect.y1],
                "width": base_image["width"],
                "height": base_image["height"]
            })
        return images

    def extract_text(self, page_num: int, mode: str = "mixed", ignore_areas: List[List[float]] = None) -> List[Dict]:
        """
        提取PDF页面文本
        :param page_num: 页码
        :param mode: 提取模式: mixed/textOnly/imageOnly/fullPage
        :param ignore_areas: 忽略区域 [[x0,y0,x1,y1], ...]
        :return: 文本块列表
        """
        if not self.doc or page_num < 0 or page_num >= len(self.doc):
            return []

        page = self.doc[page_num]
        text_blocks = []
        ignore_areas = ignore_areas or []

        # 提取原生文本
        if mode in ["mixed", "textOnly"]:
            blocks = page.get_text("dict")["blocks"]
            for block in blocks:
                if block["type"] == 0:  # 文本块
                    for line in block["lines"]:
                        text = "".join([span["text"] for span in line["spans"]])
                        if text and not self._is_in_ignore_area(line["bbox"], ignore_areas):
                            bbox = line["bbox"]
                            text_blocks.append({
                                "box": [
                                    [bbox[0], bbox[1]], [bbox[2], bbox[1]],
                                    [bbox[2], bbox[3]], [bbox[0], bbox[3]]
                                ],
                                "text": text,
                                "from": "text",
                                "end": ""
                            })

        # 处理图片中的文本
        if mode in ["mixed", "imageOnly", "fullPage"]:
            if mode == "fullPage":
                pix = page.get_pixmap()
                img_bytes = pix.tobytes("png")
                ocr_blocks = self._ocr_image(img_bytes)
                text_blocks.extend(self._filter_ignore_areas(ocr_blocks, ignore_areas))
            else:
                for img in self.extract_images(page_num):
                    ocr_blocks = self._ocr_image(img["bytes"])
                    text_blocks.extend(self._filter_ignore_areas(ocr_blocks, ignore_areas))

        return self.paragraph_parser.run(text_blocks)

    def _ocr_image(self, img_bytes: bytes) -> List[Dict]:
        ocr_result = self.ocr_engine.recognize(img_bytes)
        return [{
            "box": item["box"],
            "text": item["text"],
            "from": "ocr",
            "end": "",
            "score": item["score"]
        } for item in ocr_result]

    def _is_in_ignore_area(self, bbox: List[float], ignore_areas: List[List[float]]) -> bool:
        """检查文本块是否在忽略区域内"""
        x0, y0, x1, y1 = bbox
        center_x, center_y = (x0 + x1) / 2, (y0 + y1) / 2

        for area in ignore_areas:
            ax0, ay0, ax1, ay1 = area
            if ax0 <= center_x <= ax1 and ay0 <= center_y <= ay1:
                return True
        return False

    def _filter_ignore_areas(self, blocks: List[Dict], ignore_areas: List[List[float]]) -> List[Dict]:
        """过滤掉忽略区域内的文本块"""
        filtered = []
        for block in blocks:
            bbox = [
                block["box"][0][0], block["box"][0][1],
                block["box"][2][0], block["box"][2][1]
            ]
            if not self._is_in_ignore_area(bbox, ignore_areas):
                filtered.append(block)
        return filtered

    def save_layered_pdf(self, output_path: str, page_nums: Optional[List[int]] = None) -> bool:
        if not self.doc:
            return False

        try:
            pdf = fitz.open()
            page_nums = page_nums or range(len(self.doc))

            for pno in page_nums:
                page = self.doc[pno]
                new_page = pdf.new_page(width=page.rect.width, height=page.rect.height)
                # 兼容不同版本的PyMuPDF
                pix = page.get_pixmap()
                if hasattr(new_page, 'insert_image'):
                    new_page.insert_image(new_page.rect, pixmap=pix)
                else:
                    new_page.insert_pixmap(pix, 0, 0)

                text_blocks = self.extract_text(pno)
                for tb in text_blocks:
                    if tb.get("from") in ["ocr", "text"]:
                        box = tb["box"]
                        x0, y0 = box[0]
                        font_size = max(8, (box[3][1] - box[0][1]) * 0.8)  # 设置最小字体大小
                        new_page.insert_text(
                            (x0, y0 + font_size),
                            tb["text"],
                            fontsize=font_size,
                            color=(0, 0, 0)
                        )

            pdf.save(output_path)
            pdf.close()
            return True
        except Exception as e:
            print(f"保存PDF失败: {e}")
            return False

    def close(self):
        if self.doc:
            self.doc.close()