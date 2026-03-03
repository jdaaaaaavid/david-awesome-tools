#!/usr/bin/env python3
"""
文档处理主入口脚本
功能：处理多个宣发材料文档，协调各个子模块完成完整流程
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

# 导入子模块
from extract_images import extract_images_from_docx
from ocr_images import ocr_all_images
from filter_floorplans import filter_and_rename_floorplans
# generate_summary 模块已废弃，由大模型完成最终汇总


def create_output_structure(base_dir: str, folder_name: str) -> dict:
    """创建输出目录结构"""
    output_dir = os.path.join(base_dir, folder_name)
    ocr_dir = os.path.join(output_dir, "ocr")
    images_dir = os.path.join(output_dir, "images")
    tmp_dir = os.path.join(output_dir, "tmp")
    
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(ocr_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(tmp_dir, exist_ok=True)
    
    return {
        "base": output_dir,
        "ocr": ocr_dir,
        "images": images_dir,
        "tmp": tmp_dir
    }


def get_project_name(input_files: list, user_provided: str = None) -> str:
    """确定项目名称"""
    if user_provided:
        return user_provided
    
    if input_files:
        # 从第一个文件名提取（去掉扩展名）
        first_file = Path(input_files[0])
        return first_file.stem
    
    return "未命名项目"


def collect_input_files(inputs: list) -> list:
    """收集所有输入文件"""
    files = []
    for item in inputs:
        path = Path(item)
        if path.is_file():
            files.append(str(path.absolute()))
        elif path.is_dir():
            # 遍历目录获取支持的文档格式
            for ext in ['*.docx', '*.doc', '*.pdf']:
                files.extend([str(f.absolute()) for f in path.glob(ext)])
    return sorted(list(set(files)))


def extract_document_text(file_path: str) -> str:
    """提取文档中的文字内容"""
    ext = Path(file_path).suffix.lower()
    text = ""
    
    try:
        if ext in ['.docx', '.doc']:
            from docx import Document
            doc = Document(file_path)
            text = '\n'.join([para.text for para in doc.paragraphs if para.text.strip()])
        elif ext == '.pdf':
            import fitz  # PyMuPDF
            doc = fitz.open(file_path)
            text = '\n'.join([page.get_text() for page in doc])
            doc.close()
    except Exception as e:
        print(f"警告：提取 {file_path} 文字内容失败: {e}")
    
    return text


def check_dependencies():
    """检查必要的依赖库是否已安装"""
    missing = []
    
    try:
        import docx
    except ImportError:
        missing.append("python-docx")
    
    try:
        import fitz
    except ImportError:
        missing.append("pymupdf")
    
    try:
        import easyocr
    except ImportError:
        missing.append("easyocr")
    
    if missing:
        print("错误：缺少必要的依赖库：")
        for lib in missing:
            print(f"  - {lib}")
        print("\n请安装：pip install python-docx pymupdf easyocr torch pillow")
        return False
    
    return True


def main():
    parser = argparse.ArgumentParser(description='处理宣发材料文档并生成汇总')
    parser.add_argument('--input', nargs='+', required=True, help='输入文件或文件夹路径')
    parser.add_argument('--project-name', help='项目名称（可选）')
    parser.add_argument('--output-dir', default='.', help='输出根目录')
    
    args = parser.parse_args()
    
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 收集输入文件
    input_files = collect_input_files(args.input)
    if not input_files:
        print("错误：未找到有效的输入文件")
        sys.exit(1)
    
    print(f"找到 {len(input_files)} 个文档：")
    for f in input_files:
        print(f"  - {f}")
    
    # 确定项目名
    project_name = get_project_name(input_files, args.project_name)
    print(f"\n项目名称：{project_name}")
    
    # 创建输出目录
    folder_name = datetime.now().strftime("%y%m%d_%H%M")
    dirs = create_output_structure(args.output_dir, folder_name)
    print(f"输出目录：{dirs['base']}")
    
    # 存储所有数据
    all_data = {
        "project_name": project_name,
        "folder_name": folder_name,
        "input_files": [],
        "document_texts": {},
        "all_images": [],
        "ocr_results": {},
        "floorplans": []
    }
    
    # 处理每个文档
    for file_path in input_files:
        print(f"\n处理文档：{file_path}")
        file_data = {
            "path": file_path,
            "name": Path(file_path).name
        }
        all_data["input_files"].append(file_data)
        
        # 1. 提取文档文字
        print("  提取文字内容...")
        text = extract_document_text(file_path)
        all_data["document_texts"][file_path] = text
        
        # 保存文字内容到tmp目录
        ext = Path(file_path).suffix.lower()
        if ext in ['.docx', '.doc']:
            txt_file = os.path.join(dirs['tmp'], 'docx_text.txt')
        elif ext == '.pdf':
            txt_file = os.path.join(dirs['tmp'], 'pdf_text.txt')
        else:
            txt_file = None
        
        if txt_file and text.strip():
            # 追加模式（多个文档可能生成同类型文件）
            with open(txt_file, 'a', encoding='utf-8') as f:
                f.write(f"\n\n{'='*60}\n")
                f.write(f"文件: {Path(file_path).name}\n")
                f.write(f"{'='*60}\n\n")
                f.write(text)
        
        # 2. 提取图片（仅 Office 文档）
        if ext in ['.docx', '.doc']:
            print("  提取图片...")
            images = extract_images_from_docx(file_path, dirs['ocr'])
            all_data["all_images"].extend(images)
        elif ext == '.pdf':
            print("  PDF文档：仅提取文字，不提取图片（避免混乱）")
            # PDF文字已在第1步提取
        else:
            print(f"  警告：不支持的文件格式 {ext}")
            print(f"    提取了 {len(images)} 张图片")
    
    # 3. OCR识别图片（使用EasyOCR）
    if all_data["all_images"]:
        print(f"\n开始OCR识别 {len(all_data['all_images'])} 张图片...")
        ocr_json = os.path.join(dirs['tmp'], 'ocr_results.json')
        ocr_results = ocr_all_images(dirs['ocr'], output_json=ocr_json)
        all_data["ocr_results"] = ocr_results
        
        # 统计识别结果
        success_count = sum(1 for r in ocr_results.values() if r.get("success"))
        print(f"  识别成功：{success_count}/{len(ocr_results)}")
    
    # 4. 筛选户型图
    if all_data["ocr_results"]:
        print("\n筛选户型图...")
        floorplans = filter_and_rename_floorplans(
            all_data["ocr_results"],
            dirs['ocr'],
            dirs['images']
        )
        all_data["floorplans"] = floorplans
        print(f"  识别到 {len(floorplans)} 个户型")
        for fp in floorplans:
            print(f"    - {fp['area']}: {fp['layout']}")
    
    # 5. 输出中间结果供大模型处理
    print("\n数据处理完成！")
    print(f"\n中间结果已保存到：")
    print(f"  - 文档文字：{dirs['tmp']}/")
    print(f"  - OCR结果：{dirs['tmp']}/ocr_results.json")
    print(f"  - 户型图：{dirs['images']}/")
    print(f"\n请让大模型读取这些中间结果并生成最终汇总文档。")
    
    print(f"\n✓ 处理完成！")
    print(f"输出目录：{dirs['base']}")
    
    return dirs['base']


if __name__ == "__main__":
    main()
