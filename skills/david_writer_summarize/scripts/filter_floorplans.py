#!/usr/bin/env python3
"""
筛选户型图并重命名
"""

import os
import re
import shutil
from pathlib import Path


def is_floorplan(ocr_text: str) -> bool:
    """
    判断是否为户型图
    
    判断条件：
    1. 文本中包含 "房" 和 "厅"
    2. 匹配 "X房X厅" 模式（支持中文和阿拉伯数字）
    
    Args:
        ocr_text: OCR 识别的文本
        
    Returns:
        是否为户型图
    """
    if not ocr_text:
        return False
    
    # 检查是否同时包含房和厅
    has_room = '房' in ocr_text
    has_hall = '厅' in ocr_text
    
    if not (has_room and has_hall):
        return False
    
    # 检查是否匹配户型模式
    # 支持阿拉伯数字和中文数字
    # 如："4房2厅"、"四房两厅"、"四+1房两厅"
    cn_nums = r'[一二三四五六七八九十两]'
    ar_nums = r'\d'
    
    # 第一个数字支持+数字，第二个不需要
    first_num = f'(?:{cn_nums}|{ar_nums})(?:\\s*\\+\\s*\\d)?'
    second_num = f'(?:{cn_nums}|{ar_nums})'
    
    layout_pattern = rf'{first_num}\s*房\s*{second_num}\s*厅'
    if re.search(layout_pattern, ocr_text):
        return True
    
    return False


def extract_area(ocr_text: str) -> tuple:
    """
    从 OCR 文本中提取面积信息
    
    Args:
        ocr_text: OCR 识别的文本
        
    Returns:
        (面积数字, 面积字符串) 元组，如 (192, "192m²")
    """
    if not ocr_text:
        return None, None
    
    # 多种面积匹配模式（按优先级排序）
    patterns = [
        # 最高优先级：明确的面积标记（对OCR错误有一定容错）
        r'建筑\s*面?\w*积\s*约?\s*(\d+)\s*(m²|㎡|平方米?)',  # 处理 "建筑面积"
        # 处理 OCR错误："ADDrOX 9202" -> 192, "Approx 238n31" -> 238
        r'ADDr?OX\s*9(\d{3})',  # 9202 -> 提取后3位作为面积
        r'Approx\s*(\d{3})(?:n\d+)?',  # 238n31 -> 提取前3位
        # 处理 OCR错误："建p0积约 275121" -> 275
        r'建\w*0?积\s*约?\s*(\d{3})\d{3}',  # 275121 -> 提取前3位
        # 中等优先级：面积+单位标记
        r'(\d{3,4})\s*(m²|㎡|平方米?)',  # 正常的面积格式
    ]
    
    for pattern in patterns:
        match = re.search(pattern, ocr_text, re.IGNORECASE)
        if match:
            area_num = int(match.group(1))
            # 验证面积范围合理性（50-1000平米）
            if 50 <= area_num <= 1000:
                return area_num, f"{area_num}m²"
    
    return None, None
    
    # 多种面积匹配模式（按优先级排序）
    patterns = [
        r'建筑面积\s*约?\s*(\d+)\s*(?:m²|㎡|平方米?)',
        r'Approx\s*(\d+)\s*(?:m²|㎡|平方米?)',
        r'约?\s*(\d+)\s*(?:m²|㎡|平方米?)',
        r'(\d+)\s*(?:m²|㎡|平方米?)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, ocr_text, re.IGNORECASE)
        if match:
            area_num = int(match.group(1))
            area_str = f"{area_num}m²"
            return area_num, area_str
    
    return None, None


def extract_layout(ocr_text: str) -> str:
    """
    提取户型布局信息
    
    Args:
        ocr_text: OCR 识别的文本
        
    Returns:
        户型字符串，如 "四房两厅"
    """
    if not ocr_text:
        return None
    
    # 中文数字映射
    cn_to_num = {
        '一': '1', '二': '2', '三': '3', '四': '4',
        '五': '5', '六': '6', '七': '7', '八': '8', '九': '9', '十': '10',
        '两': '2'
    }
    num_to_cn = {v: k for k, v in cn_to_num.items()}
    
    # 匹配 X房X厅 模式（支持中文和阿拉伯数字）
    cn_nums = r'[一二三四五六七八九十两]'
    ar_nums = r'\d+'
    
    # 先尝试匹配阿拉伯数字
    pattern = rf'({ar_nums})\s*房\s*({ar_nums})\s*厅'
    match = re.search(pattern, ocr_text)
    
    if match:
        rooms = match.group(1)
        halls = match.group(2)
        
        # 转换数字为中文
        room_cn = num_to_cn.get(rooms, rooms)
        hall_cn = num_to_cn.get(halls, halls)
        
        return f"{room_cn}房{hall_cn}厅"
    
    # 再尝试匹配中文数字（第一个数字支持+数字）
    pattern = rf'({cn_nums})(?:\s*\+\s*\d)?\s*房\s*({cn_nums})\s*厅'
    match = re.search(pattern, ocr_text)
    
    if match:
        rooms_cn = match.group(1)
        halls_cn = match.group(2)
        
        # 检查是否有 "+1"
        full_match = match.group(0)
        if '+1' in full_match or '+ 1' in full_match:
            return f"{rooms_cn}+1房{halls_cn}厅"
        
        return f"{rooms_cn}房{halls_cn}厅"
    
    return None


def filter_and_rename_floorplans(ocr_results: dict, ocr_dir: str, images_dir: str) -> list:
    """
    筛选户型图并按面积重命名
    
    Args:
        ocr_results: OCR 结果字典 {图片路径: {text, success, ...}}
        ocr_dir: 源图片目录
        images_dir: 目标户型图目录
        
    Returns:
        户型图信息列表
    """
    floorplans = []
    used_areas = set()  # 用于处理重复面积
    
    for image_path, result in ocr_results.items():
        if not result.get("success", False):
            continue
        
        text = result.get("text", "")
        
        # 检查是否为户型图
        if not is_floorplan(text):
            continue
        
        # 提取信息
        area_num, area_str = extract_area(text)
        layout = extract_layout(text)
        
        # 生成新文件名
        if area_str:
            # 处理重复面积
            original_area_str = area_str
            counter = 1
            while area_str in used_areas:
                area_str = f"{original_area_str}_{counter}"
                counter += 1
            used_areas.add(area_str)
            
            new_filename = f"{area_str}{Path(image_path).suffix}"
        else:
            # 无法提取面积，使用原文件名
            new_filename = Path(image_path).name
        
        target_path = os.path.join(images_dir, new_filename)
        
        # 复制文件
        try:
            shutil.copy2(image_path, target_path)
            
            floorplan_info = {
                "source_path": image_path,
                "target_path": target_path,
                "filename": new_filename,
                "area_num": area_num,
                "area": area_str,
                "layout": layout,
                "ocr_text": text[:500]  # 保存部分 OCR 文本用于验证
            }
            floorplans.append(floorplan_info)
            
        except Exception as e:
            print(f"  复制文件失败 {image_path}: {e}")
    
    # 按面积排序
    floorplans.sort(key=lambda x: x["area_num"] if x["area_num"] else 0)
    
    return floorplans


def get_floorplan_table(floorplans: list) -> str:
    """
    生成户型汇总表格（Markdown 格式）
    
    Args:
        floorplans: 户型图信息列表
        
    Returns:
        Markdown 表格字符串
    """
    if not floorplans:
        return "未识别到户型图"
    
    lines = [
        "| 面积 | 户型 | 图片文件名 |",
        "|------|------|------------|"
    ]
    
    for fp in floorplans:
        area = fp.get("area", "未知")
        layout = fp.get("layout", "未知")
        filename = fp.get("filename", "")
        lines.append(f"| {area} | {layout} | {filename} |")
    
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("用法：python filter_floorplans.py <测试文本文件>")
        sys.exit(1)
    
    # 测试模式：读取文本文件测试户型图识别
    text_file = sys.argv[1]
    with open(text_file, 'r', encoding='utf-8') as f:
        text = f.read()
    
    print(f"文本长度：{len(text)} 字符")
    print(f"是否户型图：{is_floorplan(text)}")
    
    if is_floorplan(text):
        area_num, area_str = extract_area(text)
        layout = extract_layout(text)
        print(f"户型：{layout}")
        print(f"面积：{area_str}")
