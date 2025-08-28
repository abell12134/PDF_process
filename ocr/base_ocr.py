# ocr/base_ocr.py
from abc import ABC, abstractmethod
from typing import List, Dict

class BaseOCR(ABC):
    @abstractmethod
    def __init__(self, lang: str = "ch"):
        pass

    @abstractmethod
    def recognize(self, img_bytes: bytes) -> List[Dict]:
        """
        识别图片中的文字
        :param img_bytes: 图片字节数据
        :return: 识别结果，格式为[{text: str, box: list, score: float}, ...]
        """
        pass

    @abstractmethod
    def close(self):
        pass