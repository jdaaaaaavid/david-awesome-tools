#!/usr/bin/env python3
"""
OCR 识别图片中的文字

使用 EasyOCR 替代 Tesseract：
- 安装简单（pip install easyocr torch）
- 识别准确率更高（基于深度学习）
- 无需安装外部引擎
- 自动处理编码问题（UTF-8）
"""

import os
import re
import sys
import json
from pathlib import Path
from typing import List, Dict, Optional
import numpy as np
from PIL import Image
import easyocr

# 设置UTF-8编码（解决Windows乱码问题）
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')


# 全局EasyOCR reader（避免重复初始化）
_reader = None


def get_reader(lang: List[str] = None):
    """获取或创建EasyOCR reader（单例模式）"""
    global _reader
    if _reader is None:
        if lang is None:
            lang = ['ch_sim', 'en']  # 简体中文 + 英文
        print(f"初始化 EasyOCR (语言: {lang})...")
        _reader = easyocr.Reader(lang, gpu=False, verbose=False)
    return _reader


def ocr_image(image_path: str, reader=None, timeout: int = 60) -> dict:
    """
    对单张图片进行 OCR 识别
    
    Args:
        image_path: 图片路径
        reader: EasyOCR reader实例（可选）
        timeout: 超时时间（秒）
        
    Returns:
        包含识别结果的字典
    """
    result = {
        "path": image_path,
        "filename": Path(image_path).name,
        "text": "",
        "success": False,
        "error": None
    }
    
    try:
        # 获取reader
        if reader is None:
            reader = get_reader()
        
        # 使用PIL读取图片（处理中文路径和编码问题）
        pil_img = Image.open(image_path)
        
        # 转换为RGB模式（如果需要）
        if pil_img.mode != 'RGB':
            pil_img = pil_img.convert('RGB')
        
        # 转换为numpy数组
        img_array = np.array(pil_img)
        
        # OCR识别（Windows兼容：不使用signal超时）
        try:
            ocr_results = reader.readtext(img_array)
            
            # 提取文字
            text_list = [item[1] for item in ocr_results]
            full_text = ' '.join(text_list)
            
            result["text"] = full_text.strip()
            result["success"] = True
            
        except Exception as e:
            result["error"] = f"识别失败: {str(e)}"
            print(f"  OCR失败 {Path(image_path).name}: {e}")
            
    except Exception as e:
        result["error"] = str(e)
        print(f"  OCR失败 {Path(image_path).name}: {e}")
    
    return result


def ocr_all_images(ocr_dir: str, output_json: Optional[str] = None) -> dict:
    """
    对目录下所有图片进行 OCR 识别
    
    Args:
        ocr_dir: 图片目录
        output_json: 输出JSON文件路径（可选）
        
    Returns:
        图片路径到识别结果的字典
    """
    results = {}
    
    # 支持的图片格式
    extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp']
    
    # 获取所有图片文件
    image_files = []
    for ext in extensions:
        image_files.extend(Path(ocr_dir).glob(f'*{ext}'))
        image_files.extend(Path(ocr_dir).glob(f'*{ext.upper()}'))
    
    # 去重并排序
    image_files = sorted(list(set(image_files)))
    
    print(f"找到 {len(image_files)} 张图片")
    
    # 获取共享reader
    reader = get_reader()
    
    for idx, image_path in enumerate(image_files, 1):
        print(f"  处理 [{idx}/{len(image_files)}]: {image_path.name}")
        result = ocr_image(str(image_path), reader=reader)
        results[str(image_path)] = result
    
    # 保存到JSON
    if output_json:
        with open(output_json, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"OCR结果已保存到: {output_json}")
    
    return results


def extract_layout_info(text: str) -> dict:
    """
    从 OCR 文本中提取户型信息
    
    Args:
        text: OCR 识别的文本
        
    Returns:
        户型信息字典
    """
    info = {
        "is_floorplan": False,
        "layout": None,  # 如 "四房两厅"
        "area": None,    # 如 "192m²"
        "area_num": None # 如 192
    }
    
    if not text:
        return info
    
    # 检查是否包含户型关键词
    if '房' in text and '厅' in text:
        info["is_floorplan"] = True
        
        # 提取户型（几房几厅）
        layout_pattern = r'(\d+)\s*房\s*(\d+)\s*厅'
        layout_match = re.search(layout_pattern, text)
        if layout_match:
            rooms = layout_match.group(1)
            halls = layout_match.group(2)
            info["layout"] = f"{rooms}房{halls}厅"
    
    # 提取面积（多种格式）
    area_patterns = [
        r'(\d+)\s*(?:m²|㎡|平方米|平米)',
        r'建筑\s*面积\s*约?\s*(\d+)',
        r'约?\s*(\d+)\s*(?:m²|㎡)'
    ]
    
    for pattern in area_patterns:
        area_match = re.search(pattern, text, re.IGNORECASE)
        if area_match:
            info["area_num"] = int(area_match.group(1))
            info["area"] = f"{info['area_num']}m²"
            break
    
    return info


def batch_ocr_with_info(ocr_dir: str, output_json: Optional[str] = None) -> list:
    """
    批量 OCR 并提取户型信息
    
    Args:
        ocr_dir: 图片目录
        output_json: 输出JSON文件路径（可选）
        
    Returns:
        包含识别结果和户型信息的列表
    """
    results = ocr_all_images(ocr_dir, output_json)
    
    enriched_results = []
    for path, result in results.items():
        info = extract_layout_info(result.get("text", ""))
        enriched_results.append({
            **result,
            **info
        })
    
    return enriched_results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='OCR识别图片中的文字')
    parser.add_argument('path', help='图片目录或文件路径')
    parser.add_argument('--output', '-o', help='输出JSON文件路径')
    
    args = parser.parse_args()
    
    if os.path.isdir(args.path):
        results = batch_ocr_with_info(args.path, args.output)
        print(f"\n识别了 {len(results)} 张图片")
        
        # 统计户型图
        floorplans = [r for r in results if r.get('is_floorplan')]
        print(f"其中户型图: {len(floorplans)} 张")
        
        for fp in floorplans:
            print(f"\n{fp['filename']}:")
            if fp.get('layout'):
                print(f"  户型: {fp['layout']}")
            if fp.get('area'):
                print(f"  面积: {fp['area']}")
    else:
        result = ocr_image(args.path)
        if result["success"]:
            print(f"识别结果:\n{result['text'][:500]}...")
