#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF表格页面识别和文字提取脚本
识别"公开03表", "公开05表", "公开06表"所在的页面并提取文字
支持后台运行和日志记录
"""

import os
import fitz  # PyMuPDF
from ocr.rapid_ocr import RapidOCRWrapper
from processor.pdf_processor import PDFProcessor
import json
import logging
import datetime
import signal
import sys
import traceback


class TableExtractor:
    def __init__(self):
        # 目标表格及其完整名称
        self.target_tables = {
            "公开03": "支出决算表",
            "公开05": "一般公共预算财政拨款支出决算表", 
            "公开06": "一般公共预算财政拨款基本支出决算明细表"
        }
        self.ocr_engine = RapidOCRWrapper(lang='ch')
        self.pdf_processor = PDFProcessor(self.ocr_engine)
        
        # 设置日志
        self.setup_logging()
        
        # 统计信息
        self.stats = {
            'total_files': 0,
            'processed_files': 0,
            'skipped_files': 0,
            'extracted_tables': 0,
            'start_time': None,
            'current_file': None
        }
    
    def setup_logging(self):
        """设置日志配置"""
        # 创建logs目录
        log_dir = "logs"
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # 生成日志文件名
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"pdf_extraction_{timestamp}.log")
        
        # 配置日志格式
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"日志系统初始化完成，日志文件: {log_file}")
    
    def signal_handler(self, signum, frame):
        """信号处理器，用于优雅退出"""
        self.logger.info(f"接收到信号 {signum}，正在保存当前进度...")
        self.save_progress()
        self.logger.info("程序已安全退出")
        sys.exit(0)
    
    def save_progress(self):
        """保存当前处理进度"""
        progress_file = "processing_progress.json"
        progress_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'stats': self.stats,
            'last_processed_file': self.stats.get('current_file', 'Unknown')
        }
        
        try:
            with open(progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, ensure_ascii=False, indent=2)
            self.logger.info(f"进度已保存到: {progress_file}")
        except Exception as e:
            self.logger.error(f"保存进度失败: {e}")
        
    def find_target_pages(self, pdf_path):
        """查找包含目标表格的页面"""
        if not self.pdf_processor.load_document(pdf_path):
            return {}
            
        found_pages = {}
        doc = self.pdf_processor.doc
        
        # 从第5页开始搜索（索引从4开始，因为页面索引从0开始）
        start_page = min(4, len(doc) - 1)  # 确保不超过文档总页数
        
        for page_num in range(start_page, len(doc)):
            page = doc[page_num]
            # 先尝试提取原生文本
            text_content = page.get_text()
            
            # 检查是否包含目标表格编号
            page_found_tables = []
            for table_code in self.target_tables.keys():
                if table_code in text_content:
                    if table_code not in found_pages:
                        found_pages[table_code] = []
                    found_pages[table_code].append(page_num)
                    page_found_tables.append(table_code)
            
            # 如果通过表格编号找到了表格，则不需要再通过表名查找
            if page_found_tables:
                continue
            
            # 如果没有通过表格编号找到，再尝试通过完整表名查找
            for table_code, table_name in self.target_tables.items():
                if table_name in text_content:
                    if table_code not in found_pages:
                        found_pages[table_code] = []
                    found_pages[table_code].append(page_num)
                    page_found_tables.append(table_code)
            
            # 如果原生文本中都没有找到，使用OCR识别
            if not page_found_tables:
                # 将页面转换为图片进行OCR识别
                pix = page.get_pixmap()
                img_bytes = pix.tobytes("png")
                
                try:
                    ocr_results = self.ocr_engine.recognize(img_bytes)
                    ocr_text = " ".join([result.get("text", "") for result in ocr_results])
                    
                    # 优先通过表格编号查找
                    for table_code in self.target_tables.keys():
                        if table_code in ocr_text:
                            if table_code not in found_pages:
                                found_pages[table_code] = []
                            found_pages[table_code].append(page_num)
                            page_found_tables.append(table_code)
                    
                    # 如果通过表格编号找到了，就不再通过表名查找
                    if page_found_tables:
                        continue
                    
                    # 如果没有通过表格编号找到，再尝试通过完整表名查找
                    for table_code, table_name in self.target_tables.items():
                        if table_name in ocr_text:
                            if table_code not in found_pages:
                                found_pages[table_code] = []
                            found_pages[table_code].append(page_num)
                            
                except Exception as e:
                    continue
                    
        return found_pages
    
    def extract_page_text(self, pdf_path, page_num):
        """提取指定页面的文字"""
        if not self.pdf_processor.load_document(pdf_path):
            return ""
            
        page = self.pdf_processor.doc[page_num]
        
        # 提取原生文本
        native_text = page.get_text()
        
        # 使用OCR提取图片中的文字
        pix = page.get_pixmap()
        img_bytes = pix.tobytes("png")
        
        try:
            ocr_results = self.ocr_engine.recognize(img_bytes)
            ocr_text_blocks = []
            
            for result in ocr_results:
                text = result.get("text", "").strip()
                if text:
                    ocr_text_blocks.append(text)
            
            ocr_text = "\n".join(ocr_text_blocks)
            
            # 合并原生文本和OCR文本
            combined_text = native_text
            if ocr_text and len(ocr_text) > len(native_text):
                combined_text = ocr_text
                
            return combined_text
            
        except Exception as e:
            return native_text
    
    def save_page_as_image(self, pdf_path, page_num, output_folder, filename_prefix):
        """将指定页面保存为图片"""
        if not self.pdf_processor.load_document(pdf_path):
            return False
            
        try:
            page = self.pdf_processor.doc[page_num]
            # 设置较高的分辨率以获得清晰的图片
            mat = fitz.Matrix(2.0, 2.0)  # 2倍缩放
            pix = page.get_pixmap(matrix=mat)
            
            # 确保输出文件夹存在
            os.makedirs(output_folder, exist_ok=True)
            
            # 生成文件名
            image_filename = f"{filename_prefix}_page_{page_num + 1}.png"
            image_path = os.path.join(output_folder, image_filename)
            
            # 保存图片
            pix.save(image_path)
            print(f"  保存页面图片: {image_filename}")
            return True
            
        except Exception as e:
            print(f"  保存页面 {page_num + 1} 失败: {str(e)}")
            return False

    def process_pdf(self, pdf_path):
        """处理单个PDF文件"""
        filename = os.path.basename(pdf_path)
        pdf_name = os.path.splitext(filename)[0]  # 去掉.pdf扩展名
        print(f"处理文件: {filename}")
        
        # 查找目标页面
        found_pages = self.find_target_pages(pdf_path)
        
        if not found_pages:
            print("未找到目标表格页面")
            return {}
        
        # 创建以PDF命名的文件夹
        output_folder = os.path.join("extracted_pages", pdf_name)
        
        results = {}
        
        for table_code, pages in found_pages.items():
            table_name = self.target_tables[table_code]
            print(f"找到 {table_code}({table_name}): 页面 {pages}")
            results[table_code] = {
                "table_name": table_name,
                "pages": {}
            }
            
            for page_num in pages:
                # 提取文本内容
                text_content = self.extract_page_text(pdf_path, page_num)
                results[table_code]["pages"][f"page_{page_num + 1}"] = text_content
                
                # 保存页面为图片
                filename_prefix = f"{table_code}_{table_name}"
                self.save_page_as_image(pdf_path, page_num, output_folder, filename_prefix)
                
        return results
    
    def process_all_pdfs(self, data_folder):
        """处理指定文件夹中包含'决算'的PDF文件"""
        if not os.path.exists(data_folder):
            self.logger.error(f"PDF文件夹不存在: {data_folder}")
            return
        
        self.logger.info(f"开始处理文件夹: {data_folder}")
        self.stats['start_time'] = datetime.datetime.now()
        
        all_results = {}
        
        # 首先统计总文件数
        total_pdf_files = 0
        decision_pdf_files = []
        
        for root, dirs, files in os.walk(data_folder):
            for filename in files:
                if filename.lower().endswith('.pdf'):
                    total_pdf_files += 1
                    if '决算' in filename:
                        decision_pdf_files.append((root, filename))
        
        self.stats['total_files'] = len(decision_pdf_files)
        self.stats['skipped_files'] = total_pdf_files - len(decision_pdf_files)
        
        self.logger.info(f"发现 {total_pdf_files} 个PDF文件，其中 {len(decision_pdf_files)} 个包含'决算'")
        
        # 处理包含'决算'的PDF文件
        for i, (root, filename) in enumerate(decision_pdf_files, 1):
            try:
                pdf_path = os.path.join(root, filename)
                self.stats['current_file'] = filename
                
                self.logger.info(f"[{i}/{len(decision_pdf_files)}] 正在处理: {filename}")
                
                file_results = self.process_pdf(pdf_path)
                
                if file_results:
                    all_results[filename] = file_results
                    self.stats['processed_files'] += 1
                    self.stats['extracted_tables'] += len(file_results)
                    self.logger.info(f"✓ {filename} 处理完成，提取了 {len(file_results)} 个表格")
                else:
                    self.logger.warning(f"⚠ {filename} 未找到目标表格")
                
                # 每处理10个文件保存一次进度
                if i % 10 == 0:
                    self.save_progress()
                    
            except Exception as e:
                self.logger.error(f"✗ 处理文件 {filename} 时发生错误: {e}")
                self.logger.error(f"错误详情: {traceback.format_exc()}")
                continue
        
        # 计算处理时间
        end_time = datetime.datetime.now()
        duration = end_time - self.stats['start_time']
        
        self.logger.info(f"处理完成！")
        self.logger.info(f"总耗时: {duration}")
        self.logger.info(f"处理了 {self.stats['processed_files']} 个包含'决算'的PDF文件")
        self.logger.info(f"跳过了 {self.stats['skipped_files']} 个其他PDF文件")
        self.logger.info(f"总共提取了 {self.stats['extracted_tables']} 个表格")
        
        return all_results
    
    def save_results(self, results, output_path):
        """保存结果到文件"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            self.logger.info(f"结果已保存到: {output_path}")
        except Exception as e:
            self.logger.error(f"保存结果失败: {e}")


def main():
    """主函数，支持后台运行和信号处理"""
    try:
        # 初始化提取器
        extractor = TableExtractor()
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, extractor.signal_handler)   # Ctrl+C
        signal.signal(signal.SIGTERM, extractor.signal_handler)  # 终止信号
        
        extractor.logger.info("PDF表格提取程序启动")
        extractor.logger.info("程序支持后台运行，可以安全断开终端连接")
        extractor.logger.info("使用 Ctrl+C 或发送 SIGTERM 信号可以优雅退出")
        
        # 处理指定路径下包含'决算'的PDF文件
        data_folder = "/home/ubuntu/project/pdf_process_1/数据0921"
        extractor.logger.info(f"目标处理路径: {data_folder}")
        
        results = extractor.process_all_pdfs(data_folder)
        
        if results:
            # 保存结果
            output_path = "extracted_tables.json"
            extractor.save_results(results, output_path)
            
            # 最终统计
            extractor.logger.info("=" * 50)
            extractor.logger.info("最终处理统计:")
            extractor.logger.info(f"处理文件数: {extractor.stats['processed_files']}")
            extractor.logger.info(f"跳过文件数: {extractor.stats['skipped_files']}")
            extractor.logger.info(f"提取表格数: {extractor.stats['extracted_tables']}")
            
            if extractor.stats['start_time']:
                total_duration = datetime.datetime.now() - extractor.stats['start_time']
                extractor.logger.info(f"总处理时间: {total_duration}")
            
            extractor.logger.info("=" * 50)
        else:
            extractor.logger.warning("未找到任何目标表格")
        
        # 保存最终进度
        extractor.save_progress()
        extractor.logger.info("程序正常结束")
        
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序发生未预期的错误: {e}")
        print(f"错误详情: {traceback.format_exc()}")
        sys.exit(1)


if __name__ == "__main__":
    main()