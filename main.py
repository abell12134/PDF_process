# main.py
from ocr.paddle_ocr import PaddleOCRWrapper
from ocr.rapid_ocr import RapidOCRWrapper
from processor.pdf_processor import PDFProcessor
from processor.image_processor import ImageProcessor
from utils.markdown_utils import export_ocr_to_markdown
import argparse
import os


class Parser:
    def __init__(self, engine, pdf, image, output, lang='ch'):
        self.engine = engine
        self.pdf = pdf
        self.image = image
        self.output = output
        self.lang = lang


def main():
    parser = argparse.ArgumentParser(description='UmiOCR-lite 命令行工具')
    parser.add_argument('--engine', type=str, default='paddle', choices=['paddle', 'rapid'],
                        help='选择OCR引擎 (paddle/rapid)')
    parser.add_argument('--lang', type=str, default='ch',
                        help='识别语言 (ch/en/ja/ko等)')
    parser.add_argument('--pdf', type=str, help='PDF文件路径')
    parser.add_argument('--image', type=str, help='图片文件路径')
    parser.add_argument('--output', type=str, help='输出文件路径')
    args = parser.parse_args()
    # pdf_path = r'/Users/abel/PycharmProjects/PythonProject/pdf_process/PDF_process/data/2023.pdf'
    # img_path = r'/Users/abel/PycharmProjects/PythonProject/pdf_process/PDF_process/data/2023_01.png'
    # out_put_path = r'/Users/abel/PycharmProjects/PythonProject/pdf_process/PDF_process/data/output'
    # args = Parser('rapid', pdf_path, img_path, out_put_path)

    # 初始化OCR引擎
    if args.engine == 'paddle':
        ocr_engine = PaddleOCRWrapper(lang=args.lang)
    else:
        ocr_engine = RapidOCRWrapper(lang=args.lang)

    try:
        # 处理PDF
        if args.pdf:
            print(f"开始处理PDF文件: {args.pdf}")
            pdf_processor = PDFProcessor(ocr_engine)
            if pdf_processor.load_document(args.pdf):
                print(f"成功加载PDF，共{len(pdf_processor.doc)}页")

                # 生成文件名（基于输入PDF名称）
                pdf_name = os.path.splitext(os.path.basename(args.pdf))[0]
                
                # 处理所有页面
                all_pages_text = []
                for page_num in range(len(pdf_processor.doc)):
                    print(f"\n正在处理第{page_num}页...")
                    text_blocks = pdf_processor.extract_text(page_num)
                    
                    if text_blocks:
                        all_pages_text.extend(text_blocks)
                        
                        # 为每页导出单独的Markdown文件
                        if args.output:
                            try:
                                md_filename = f"{pdf_name}_page{page_num}_ocr_result.md"
                                md_file_path = export_ocr_to_markdown(text_blocks, args.output, md_filename)
                                print(f"第{page_num}页识别结果已保存到: {md_file_path}")
                            except Exception as e:
                                print(f"保存第{page_num}页Markdown文件时出错: {e}")
                
                # 导出所有页面的合并结果
                if args.output and all_pages_text:
                    try:
                        all_pages_md_filename = f"{pdf_name}_all_pages_ocr_result.md"
                        all_pages_md_path = export_ocr_to_markdown(all_pages_text, args.output, all_pages_md_filename)
                        print(f"\n所有页面合并结果已保存到: {all_pages_md_path}")
                    except Exception as e:
                        print(f"\n保存合并Markdown文件时出错: {e}")

                # 保存包含所有页面的双层PDF
                if args.output:
                    layered_pdf_path = os.path.join(args.output, f"{pdf_name}_layered_all_pages.pdf")
                    print(f"\n开始保存包含所有页面的双层PDF到: {layered_pdf_path}")
                    try:
                        success = pdf_processor.save_layered_pdf(layered_pdf_path, list(range(len(pdf_processor.doc))))
                        if success:
                            print(f"双层PDF保存成功: {layered_pdf_path}")
                        else:
                            print(f"双层PDF保存失败")
                    except Exception as e:
                        print(f"双层PDF保存失败: {e}")
                        import traceback
                        traceback.print_exc()
            pdf_processor.close()

        # 处理图片
        if args.image:
            img_processor = ImageProcessor(ocr_engine)
            img_text = img_processor.process_image(args.image)
            print("\n图片识别结果:")
            for tb in img_text:
                print(tb["text"], end=tb.get("end", ""))
            print()
            
            # 导出识别结果到Markdown文件
            if args.output and img_text:
                try:
                    # 生成文件名（基于输入图片名称）
                    img_name = os.path.splitext(os.path.basename(args.image))[0]
                    md_filename = f"{img_name}_ocr_result.md"
                    
                    # 导出到Markdown
                    md_file_path = export_ocr_to_markdown(img_text, args.output, md_filename)
                    print(f"\n识别结果已保存到Markdown文件: {md_file_path}")
                except Exception as e:
                    print(f"\n保存Markdown文件时出错: {e}")

    finally:
        ocr_engine.close()


if __name__ == "__main__":
    main()