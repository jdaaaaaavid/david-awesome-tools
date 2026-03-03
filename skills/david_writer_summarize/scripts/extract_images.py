#!/usr/bin/env python3
"""
从 Office 文档中提取图片

重要说明：
- 仅支持 doc/docx 格式
- 不处理 PDF 文件（PDF只提取文字，不提取图片）
- 这样可以避免PDF图片提取导致的混乱和重复
"""

import os
import zipfile
from pathlib import Path
from shutil import copy2


def extract_images_from_docx(docx_path: str, output_dir: str) -> list:
    """
    从 docx 文件中提取图片
    
    Args:
        docx_path: docx 文件路径
        output_dir: 图片输出目录
        
    Returns:
        提取的图片路径列表
    """
    extracted_images = []
    docx_name = Path(docx_path).stem
    
    try:
        # docx 本质是 zip 文件
        with zipfile.ZipFile(docx_path, 'r') as zip_ref:
            # 列出所有文件
            file_list = zip_ref.namelist()
            
            # 查找 word/media/ 目录下的图片
            media_files = [f for f in file_list if f.startswith('word/media/')]
            
            for idx, media_file in enumerate(media_files, 1):
                # 获取文件扩展名
                ext = Path(media_file).suffix.lower()
                if ext not in ['.jpeg', '.jpg', '.png', '.gif', '.bmp', '.tiff']:
                    continue
                
                # 读取图片数据
                image_data = zip_ref.read(media_file)
                
                # 生成新文件名：文档名_序号.扩展名
                new_filename = f"{docx_name}_{idx:03d}{ext}"
                output_path = os.path.join(output_dir, new_filename)
                
                # 保存图片
                with open(output_path, 'wb') as f:
                    f.write(image_data)
                
                extracted_images.append(output_path)
                
    except zipfile.BadZipFile:
        print(f"  警告：{docx_path} 不是有效的 docx 文件")
    except Exception as e:
        print(f"  错误：提取 {docx_path} 图片失败: {e}")
    
    return extracted_images


def extract_images_from_doc(doc_path: str, output_dir: str) -> list:
    """
    从旧版 .doc 文件中提取图片（需要转换为 docx 后处理）
    
    Args:
        doc_path: doc 文件路径
        output_dir: 图片输出目录
        
    Returns:
        提取的图片路径列表
    """
    # .doc 格式较复杂，建议使用外部工具转换
    # 这里尝试使用 antiword 或 libreoffice 转换
    import subprocess
    import tempfile
    
    extracted_images = []
    
    try:
        # 创建临时目录
        with tempfile.TemporaryDirectory() as tmpdir:
            # 尝试使用 libreoffice 转换
            result = subprocess.run(
                ['soffice', '--headless', '--convert-to', 'docx', 
                 '--outdir', tmpdir, doc_path],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                # 找到转换后的 docx 文件
                docx_name = Path(doc_path).stem + '.docx'
                docx_path = os.path.join(tmpdir, docx_name)
                
                if os.path.exists(docx_path):
                    extracted_images = extract_images_from_docx(docx_path, output_dir)
            else:
                print(f"  警告：无法转换 {doc_path}，可能需要安装 LibreOffice")
                
    except FileNotFoundError:
        print(f"  警告：未找到 soffice，跳过 {doc_path} 的图片提取")
    except subprocess.TimeoutExpired:
        print(f"  警告：转换 {doc_path} 超时")
    except Exception as e:
        print(f"  错误：处理 {doc_path} 失败: {e}")
    
    return extracted_images


def extract_images(document_path: str, output_dir: str) -> list:
    """
    从文档中提取图片（自动判断格式）
    
    Args:
        document_path: 文档路径
        output_dir: 图片输出目录
        
    Returns:
        提取的图片路径列表
    """
    ext = Path(document_path).suffix.lower()
    
    if ext == '.docx':
        return extract_images_from_docx(document_path, output_dir)
    elif ext == '.doc':
        return extract_images_from_doc(document_path, output_dir)
    else:
        print(f"  警告：不支持的文档格式 {ext}")
        return []


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("用法：python extract_images.py <docx文件> <输出目录>")
        sys.exit(1)
    
    docx_file = sys.argv[1]
    output = sys.argv[2]
    
    images = extract_images(docx_file, output)
    print(f"提取了 {len(images)} 张图片：")
    for img in images:
        print(f"  - {img}")
