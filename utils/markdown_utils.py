# utils/markdown_utils.py
import os
from datetime import datetime
from typing import List, Dict


class MarkdownExporter:
    """将OCR识别结果导出为Markdown格式的工具类"""
    
    def __init__(self):
        pass
    
    def export_to_markdown(self, ocr_results: List[Dict], output_path: str, filename: str = None) -> str:
        """
        将OCR识别结果导出为Markdown文件
        
        Args:
            ocr_results: OCR识别结果列表，每个元素包含text、box、score等信息
            output_path: 输出目录路径
            filename: 文件名（可选），如果不提供则使用时间戳
            
        Returns:
            str: 生成的Markdown文件完整路径
        """
        # 确保输出目录存在
        os.makedirs(output_path, exist_ok=True)
        
        # 生成文件名
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"ocr_result_{timestamp}.md"
        
        if not filename.endswith('.md'):
            filename += '.md'
            
        file_path = os.path.join(output_path, filename)
        
        # 生成Markdown内容
        markdown_content = self._generate_markdown_content(ocr_results)
        
        # 写入文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
            
        return file_path
    
    def _generate_markdown_content(self, ocr_results: List[Dict]) -> str:
        """
        生成Markdown格式的内容
        
        Args:
            ocr_results: OCR识别结果列表
            
        Returns:
            str: Markdown格式的内容
        """
        lines = []
        
        # 添加标题和时间戳
        lines.append("# OCR识别结果")
        lines.append("")
        lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        # 添加统计信息
        lines.append("## 识别统计")
        lines.append("")
        lines.append(f"- **识别文本块数量**: {len(ocr_results)}")
        
        if ocr_results:
            scores = [item.get('score', 0) for item in ocr_results if 'score' in item]
            if scores:
                avg_score = sum(scores) / len(scores)
                lines.append(f"- **平均置信度**: {avg_score:.3f}")
                lines.append(f"- **最高置信度**: {max(scores):.3f}")
                lines.append(f"- **最低置信度**: {min(scores):.3f}")
        
        lines.append("")
        lines.append("---")
        lines.append("")
        
        # 添加识别内容
        lines.append("## 识别内容")
        lines.append("")
        
        # 方式1: 连续文本输出
        lines.append("### 连续文本")
        lines.append("")
        continuous_text = ""
        for item in ocr_results:
            text = item.get('text', '')
            end_char = item.get('end', '')
            continuous_text += text + end_char
        
        lines.append(continuous_text)
        lines.append("")
        
        # 方式2: 详细信息表格
        lines.append("### 详细信息")
        lines.append("")
        lines.append("| 序号 | 文本内容 | 置信度 | 坐标信息 |")
        lines.append("|------|----------|--------|----------|")
        
        for i, item in enumerate(ocr_results, 1):
            text = item.get('text', '').replace('|', '\\|')  # 转义表格中的竖线
            score = item.get('score', 0)
            box = item.get('box', [])
            
            # 格式化坐标信息
            if box and len(box) >= 4:
                coord_str = f"({box[0][0]:.0f},{box[0][1]:.0f}) - ({box[2][0]:.0f},{box[2][1]:.0f})"
            else:
                coord_str = "N/A"
            
            lines.append(f"| {i} | {text} | {score:.3f} | {coord_str} |")
        
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("*此文档由OCR系统自动生成*")
        
        return "\n".join(lines)


def export_ocr_to_markdown(ocr_results: List[Dict], output_path: str, filename: str = None) -> str:
    """
    便捷函数：将OCR结果导出为Markdown文件
    
    Args:
        ocr_results: OCR识别结果列表
        output_path: 输出目录路径
        filename: 文件名（可选）
        
    Returns:
        str: 生成的Markdown文件完整路径
    """
    exporter = MarkdownExporter()
    return exporter.export_to_markdown(ocr_results, output_path, filename)