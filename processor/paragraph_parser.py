# processor/paragraph_parser.py
from typing import List, Dict, Callable

class ParagraphParse:
    def __init__(self, get_info: Callable, set_end: Callable) -> None:
        self.get_info = get_info
        self.set_end = set_end

    def run(self, text_blocks: list):
        units = self._get_units(text_blocks, self.get_info)
        self._parse(units)
        return text_blocks

    def _get_units(self, text_blocks, get_info):
        units = []
        for tb in text_blocks:
            bbox, text = get_info(tb)
            units.append((bbox, (text[0], text[-1]), tb))
        return units

    def _parse(self, units):
        if not units:
            return
        # 从bbox坐标点计算边界框
        def get_bbox_bounds(bbox):
            xs = [point[0] for point in bbox]
            ys = [point[1] for point in bbox]
            return min(xs), min(ys), max(xs), max(ys)
        
        units.sort(key=lambda a: get_bbox_bounds(a[0])[1])  # 按top排序
        para_l, para_top, para_r, para_bottom = get_bbox_bounds(units[0][0])
        para_line_h = para_bottom - para_top
        para_line_s = None
        now_para = [units[0]]
        paras = [now_para]
        paras_line_space = [para_line_s]

        for i in range(1, len(units)):
            l, top, r, bottom = get_bbox_bounds(units[i][0])
            h = bottom - top
            ls = top - para_bottom

            if (abs(para_l - l) <= para_line_h * 1.2 and
                abs(para_r - r) <= para_line_h * 1.2 and
                (para_line_s is None or ls < para_line_s + para_line_h * 0.5)):
                para_l = (para_l + l) / 2
                para_r = (para_r + r) / 2
                para_line_h = (para_line_h + h) / 2
                para_line_s = ls if para_line_s is None else (para_line_s + ls) / 2
                now_para.append(units[i])
            else:
                now_para = [units[i]]
                paras.append(now_para)
                paras_line_space.append(para_line_s)
                para_l, para_r, para_line_h = l, r, h
                para_line_s = None
            para_bottom = bottom

        for para in paras:
            for i1 in range(len(para) - 1):
                letter1 = para[i1][1][1]
                letter2 = para[i1 + 1][1][0]
                sep = self._word_separator(letter1, letter2)
                self.set_end(para[i1][2], sep)
            self.set_end(para[-1][2], "\n")

    def _word_separator(self, letter1, letter2):
        def is_cjk(character):
            cjk_ranges = [
                (0x4E00, 0x9FFF), (0x3040, 0x30FF), (0x1100, 0x11FF),
                (0x3130, 0x318F), (0xAC00, 0xD7AF), (0x3000, 0x303F),
                (0xFE30, 0xFE4F), (0xFF00, 0xFFEF)
            ]
            return any(start <= ord(character) <= end for start, end in cjk_ranges)

        if is_cjk(letter1) and is_cjk(letter2):
            return ""
        if letter1 == "-":
            return ""
        import unicodedata
        if unicodedata.category(letter2).startswith("P"):
            return ""
        return " "