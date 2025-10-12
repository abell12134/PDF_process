# processor/table_extractor.py
import cv2
import numpy as np
from PIL import Image
import io
from typing import List, Dict, Tuple, Optional
import pandas as pd
import os


class TableExtractor:
    def __init__(self, ocr_engine):
        self.ocr_engine = ocr_engine
        
    def extract_tables_from_image(self, img_path: str) -> List[Dict]:
        """
        从图片中提取表格数据
        :param img_path: 图片路径
        :return: 表格数据列表
        """
        try:
            # 读取图片
            img = cv2.imread(img_path)
            if img is None:
                print(f"无法读取图片: {img_path}")
                return []
            
            # 检测表格区域
            table_regions = self._detect_table_regions(img)
            
            if not table_regions:
                print(f"未检测到表格: {img_path}")
                return []
            
            tables = []
            for i, region in enumerate(table_regions):
                # 提取表格区域
                table_img = self._extract_table_region(img, region)
                
                # OCR识别表格内容
                table_data = self._ocr_table_content(table_img)
                
                if table_data:
                    tables.append({
                        'table_id': i + 1,
                        'region': region,
                        'data': table_data,
                        'source_image': img_path
                    })
            
            return tables
            
        except Exception as e:
            print(f"表格提取错误: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _detect_table_regions(self, img: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        检测图片中的表格区域
        :param img: 输入图片
        :return: 表格区域坐标列表 [(x, y, w, h), ...]
        """
        try:
            # 转换为灰度图
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 二值化
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # 检测水平线
            horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
            horizontal_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, horizontal_kernel)
            
            # 检测垂直线
            vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
            vertical_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, vertical_kernel)
            
            # 合并水平线和垂直线
            table_mask = cv2.addWeighted(horizontal_lines, 0.5, vertical_lines, 0.5, 0.0)
            
            # 膨胀操作连接线条
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            table_mask = cv2.dilate(table_mask, kernel, iterations=2)
            
            # 查找轮廓
            contours, _ = cv2.findContours(table_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 筛选表格区域
            table_regions = []
            min_area = 10000  # 最小表格面积
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > min_area:
                    x, y, w, h = cv2.boundingRect(contour)
                    # 过滤太小或太窄的区域
                    if w > 100 and h > 100 and w/h < 10 and h/w < 10:
                        table_regions.append((x, y, w, h))
            
            return table_regions
            
        except Exception as e:
            print(f"表格区域检测错误: {e}")
            return []
    
    def _extract_table_region(self, img: np.ndarray, region: Tuple[int, int, int, int]) -> np.ndarray:
        """
        提取表格区域图片
        :param img: 原始图片
        :param region: 表格区域坐标 (x, y, w, h)
        :return: 表格区域图片
        """
        x, y, w, h = region
        return img[y:y+h, x:x+w]
    
    def _ocr_table_content(self, table_img: np.ndarray) -> Optional[List[List[str]]]:
        """
        使用OCR识别表格内容
        :param table_img: 表格图片
        :return: 表格数据 (二维列表)
        """
        try:
            # 将OpenCV图片转换为PIL图片
            table_pil = Image.fromarray(cv2.cvtColor(table_img, cv2.COLOR_BGR2RGB))
            
            # 转换为字节数据
            img_bytes = io.BytesIO()
            table_pil.save(img_bytes, format='PNG')
            img_bytes = img_bytes.getvalue()
            
            # OCR识别
            ocr_results = self.ocr_engine.recognize(img_bytes)
            
            if not ocr_results:
                return None
            
            # 将OCR结果转换为表格结构
            return self._parse_ocr_to_table(ocr_results, table_img.shape)
            
        except Exception as e:
            print(f"OCR表格内容识别错误: {e}")
            return None
    
    def _parse_ocr_to_table(self, ocr_results: List[Dict], img_shape: Tuple[int, int, int]) -> List[List[str]]:
        """
        将OCR结果解析为表格结构
        :param ocr_results: OCR识别结果
        :param img_shape: 图片尺寸
        :return: 表格数据
        """
        try:
            height, width = img_shape[:2]
            
            # 按y坐标排序，识别行
            sorted_results = sorted(ocr_results, key=lambda x: x['box'][0][1])
            
            # 分组为行
            rows = []
            current_row = []
            current_y = None
            y_threshold = 20  # y坐标差异阈值
            
            for result in sorted_results:
                y_center = (result['box'][0][1] + result['box'][2][1]) / 2
                
                if current_y is None or abs(y_center - current_y) <= y_threshold:
                    current_row.append(result)
                    current_y = y_center if current_y is None else (current_y + y_center) / 2
                else:
                    if current_row:
                        # 按x坐标排序当前行
                        current_row.sort(key=lambda x: x['box'][0][0])
                        rows.append(current_row)
                    current_row = [result]
                    current_y = y_center
            
            # 添加最后一行
            if current_row:
                current_row.sort(key=lambda x: x['box'][0][0])
                rows.append(current_row)
            
            # 转换为二维列表
            table_data = []
            max_cols = max(len(row) for row in rows) if rows else 0
            
            for row in rows:
                row_data = [cell['text'] for cell in row]
                # 补齐列数
                while len(row_data) < max_cols:
                    row_data.append('')
                table_data.append(row_data)
            
            return table_data
            
        except Exception as e:
            print(f"OCR结果解析错误: {e}")
            return []
    
    def save_tables_to_csv(self, tables: List[Dict], output_dir: str, base_filename: str):
        """
        将表格数据保存为CSV文件
        :param tables: 表格数据列表
        :param output_dir: 输出目录
        :param base_filename: 基础文件名
        """
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            for table in tables:
                table_id = table['table_id']
                table_data = table['data']
                
                if not table_data:
                    continue
                
                # 创建DataFrame
                df = pd.DataFrame(table_data)
                
                # 生成文件名
                csv_filename = f"{base_filename}_table_{table_id}.csv"
                csv_path = os.path.join(output_dir, csv_filename)
                
                # 保存CSV
                df.to_csv(csv_path, index=False, header=False, encoding='utf-8-sig')
                print(f"表格 {table_id} 已保存到: {csv_path}")
                
        except Exception as e:
            print(f"保存CSV文件错误: {e}")
            import traceback
            traceback.print_exc()