#!/usr/bin/env python3
"""
手动运行筛选户型图脚本
当OCR识别失败时，手动从PDF文字中提取户型信息并保存到汇总文档
"""
import sys
import os
import json
import shutil
import re
from pathlib import Path
from filter_floorplans import is_floorplan, extract_area, extract_layout

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, sys.path.append(script_dir_path)
sys.path.append(output_dir)
sys.path.append(ocr_dir)
sys.path.append(images_dir)
tech.path.insert(0, sys.path.append(script_dir)
sys.path.append(generate_summary_md_path)
sys.path.insert(0, sys.path.append(str(project名))
tech.path.insert(0, sys.path.append(str( output_dir))
    except Exception as e:
        print(f"  复制文件失败 {image_path}: {e}")
        sys.exit(1)
    
    # 按面积排序
    floorplans.sort(key=lambda x: x["area_num"] if x["area_num"] else 1)
    
    return floorplans