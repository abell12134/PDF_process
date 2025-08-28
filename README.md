# PDF OCR 处理系统

一个功能强大的PDF和图片OCR识别处理系统，支持多种OCR引擎，能够提取PDF文档和图片中的文字内容，并生成Markdown报告和可搜索的双层PDF文件。

## 🚀 主要功能

### PDF处理
- **多页面处理**: 支持处理PDF文档的所有页面
- **混合文本提取**: 同时提取PDF原生文本和图片中的OCR文字
- **双层PDF生成**: 创建包含原始图像和可搜索文本的双层PDF
- **分页导出**: 为每个页面生成单独的Markdown文件
- **合并导出**: 生成包含所有页面内容的合并Markdown文件

### 图片处理
- **多格式支持**: 支持常见图片格式（PNG、JPG、JPEG等）
- **高精度识别**: 基于深度学习的OCR文字识别
- **结果导出**: 将识别结果导出为Markdown格式

### OCR引擎
- **PaddleOCR**: 百度开源的OCR引擎，支持多语言识别
- **RapidOCR**: 轻量级OCR引擎，快速高效
- **多语言支持**: 中文、英文、日文、韩文等

## 📋 系统要求

- Python 3.7+
- 操作系统: Windows/macOS/Linux

## 🛠️ 安装说明

### 1. 克隆项目
```bash
git clone <repository-url>
cd PDF_process
```

### 2. 创建虚拟环境（推荐）
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

### 依赖包说明
- `pymupdf`: PDF文档处理
- `pillow`: 图像处理
- `paddleocr`: PaddleOCR引擎
- `rapidocr-onnxruntime`: RapidOCR引擎
- `numpy`: 数值计算

## 📖 使用指南

### 基本用法

当前版本使用硬编码路径进行测试，您需要修改 `main.py` 中的路径配置：

```python
# 修改以下路径为您的实际文件路径
pdf_path = r'/path/to/your/pdf/file.pdf'        # PDF文件路径
img_path = r'/path/to/your/image/file.png'      # 图片文件路径
out_put_path = r'/path/to/output/directory'     # 输出目录路径
```

### 运行程序
```bash
python main.py
```

### 输出文件说明

处理完成后，在输出目录中会生成以下文件：

#### PDF处理输出
- `{filename}_page{N}_ocr_result.md`: 每个页面的识别结果
- `{filename}_all_pages_ocr_result.md`: 所有页面的合并结果
- `{filename}_layered_all_pages.pdf`: 包含所有页面的双层PDF

#### 图片处理输出
- `{filename}_ocr_result.md`: 图片识别结果

### Markdown文件内容

生成的Markdown文件包含：
- 识别统计信息（文本块数量、置信度等）
- 连续文本内容
- 详细信息表格（包含坐标和置信度）

## ⚙️ 配置选项

### OCR引擎选择
```python
# 在main.py中修改engine参数
args = Parser('paddle', pdf_path, img_path, out_put_path)  # 使用PaddleOCR
args = Parser('rapid', pdf_path, img_path, out_put_path)   # 使用RapidOCR
```

### 语言设置
```python
# 支持的语言代码
args = Parser('paddle', pdf_path, img_path, out_put_path, lang='ch')  # 中文
args = Parser('paddle', pdf_path, img_path, out_put_path, lang='en')  # 英文
args = Parser('paddle', pdf_path, img_path, out_put_path, lang='ja')  # 日文
args = Parser('paddle', pdf_path, img_path, out_put_path, lang='ko')  # 韩文
```

## 📁 项目结构

```
PDF_process/
├── main.py                 # 主程序入口
├── requirements.txt        # 依赖包列表
├── README.md              # 项目说明文档
├── data/                  # 数据目录
│   ├── input/            # 输入文件
│   └── output/           # 输出文件
├── ocr/                   # OCR引擎模块
│   ├── __init__.py
│   ├── base_ocr.py       # OCR基类
│   ├── paddle_ocr.py     # PaddleOCR实现
│   └── rapid_ocr.py      # RapidOCR实现
├── processor/             # 处理器模块
│   ├── __init__.py
│   ├── pdf_processor.py  # PDF处理器
│   ├── image_processor.py # 图片处理器
│   └── paragraph_parser.py # 段落解析器
├── utils/                 # 工具模块
│   ├── __init__.py
│   └── markdown_utils.py # Markdown导出工具
└── tests/                 # 测试文件
```

## 🔧 高级功能

### PDF处理模式

系统支持多种PDF文本提取模式：
- `mixed`: 混合模式（默认），提取原生文本和OCR文本
- `textOnly`: 仅提取PDF原生文本
- `imageOnly`: 仅对图片进行OCR识别
- `fullPage`: 对整个页面进行OCR识别

### 忽略区域设置

可以设置忽略区域，跳过不需要识别的部分：
```python
ignore_areas = [[x0, y0, x1, y1], ...]  # 坐标格式
text_blocks = pdf_processor.extract_text(page_num, ignore_areas=ignore_areas)
```

### 双层PDF特性

生成的双层PDF具有以下特点：
- 保留原始页面图像
- 添加不可见的文本层
- 支持文本搜索和复制
- 兼容各种PDF阅读器

## 🐛 故障排除

### 常见问题

1. **依赖安装失败**
   - 确保Python版本≥3.7
   - 使用虚拟环境避免包冲突
   - 检查网络连接

2. **OCR识别效果不佳**
   - 尝试不同的OCR引擎
   - 检查图片质量和分辨率
   - 调整语言设置

3. **PDF处理失败**
   - 检查PDF是否加密
   - 确认文件路径正确
   - 检查文件权限

4. **内存不足**
   - 处理大文件时可能需要更多内存
   - 考虑分批处理页面

### 日志信息

程序运行时会输出详细的处理信息：
- 文件加载状态
- 页面处理进度
- 识别结果统计
- 文件保存路径

## 🤝 贡献指南

欢迎提交Issue和Pull Request来改进项目！

### 开发环境设置
1. Fork项目
2. 创建功能分支
3. 提交更改
4. 创建Pull Request

## 📄 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 📞 联系方式

如有问题或建议，请通过以下方式联系：
- 提交GitHub Issue
- 发送邮件至项目维护者

---

**注意**: 首次运行时，OCR引擎会自动下载模型文件，请确保网络连接正常。