import os
import json
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ocr.paddle_ocr import PaddleOCRWrapper
from ocr.rapid_ocr import RapidOCRWrapper
from processor.table_extractor import TableExtractor


json_path = "/home/ubuntu/project/PDF_process/extracted_tables.json"
img_folder = "/home/ubuntu/project/PDF_process/extracted_pages"
csv_output_folder = "/home/ubuntu/project/PDF_process/extracted_csv"


def get_page_info():
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    pdf_no_img = []
    pages_info = {}
    pages_dict = {}
    for pdf, pages in data.items():
        for key, value in pages.items():
            for k, v in value['pages'].items():
                if key in v:
                    pages_dict[key] = k
                    pdf_name = pdf.split(".p")[0]
                    img_path = os.path.join(img_folder, pdf_name)
                    if not os.path.exists(img_path):
                        pdf_no_img.append(pdf)
                        continue
                    for img in os.listdir(img_path):
                        if k in img:
                            pages_dict[key] = os.path.join(img_path, img)
        pages_info[pdf] = pages_dict
        
        print()
    return pages_info


def extract_pages_info(pages_info):
    """
    提取页面信息并从图片中提取表格数据保存为CSV
    """
    # 初始化OCR引擎 (可以选择PaddleOCR或RapidOCR)
    try:
        ocr_engine = PaddleOCRWrapper(lang="ch")
        print("使用PaddleOCR引擎")
    except Exception as e:
        print(f"PaddleOCR初始化失败，尝试使用RapidOCR: {e}")
        try:
            ocr_engine = RapidOCRWrapper(lang="ch")
            print("使用RapidOCR引擎")
        except Exception as e2:
            print(f"OCR引擎初始化失败: {e2}")
            return
    
    # 初始化表格提取器
    table_extractor = TableExtractor(ocr_engine)
    
    # 确保输出目录存在
    os.makedirs(csv_output_folder, exist_ok=True)
    
    for pdf, pages in pages_info.items():
        print(f"\n处理PDF: {pdf}")
        pdf_name = pdf.split(".p")[0]  # 去掉.pdf扩展名
        
        for k, img_path in pages.items():
            if not os.path.exists(img_path):
                print(f"图片不存在: {img_path}")
                continue
                
            print(f"  处理页面: {k} -> {img_path}")
            
            try:
                # 从图片中提取表格
                tables = table_extractor.extract_tables_from_image(img_path)
                
                if tables:
                    print(f"    检测到 {len(tables)} 个表格")
                    
                    # 为每个PDF创建单独的输出目录
                    pdf_output_dir = os.path.join(csv_output_folder, pdf_name)
                    
                    # 生成基础文件名
                    base_filename = f"{pdf_name}_page_{k}"
                    
                    # 保存表格为CSV文件
                    table_extractor.save_tables_to_csv(tables, pdf_output_dir, base_filename)
                else:
                    print(f"    未检测到表格")
                    
            except Exception as e:
                print(f"    处理图片时出错: {e}")
                import traceback
                traceback.print_exc()
    
    print(f"\n表格提取完成，CSV文件保存在: {csv_output_folder}")


if __name__ == "__main__":
    pages_info = get_page_info()
    extract_pages_info(pages_info)