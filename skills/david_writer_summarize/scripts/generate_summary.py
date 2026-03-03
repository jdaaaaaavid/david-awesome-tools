#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import sys
import re
from datetime import datetime

# UTF-8编码处理
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')


def extract_project_info(all_text):
    """从文本中提取项目基础信息"""
    info = {
        'name': None,
        'developer': None,
        'promo_name': None,
        'record_name': None,
        'location': None,
        'area_range': None
    }

    
    # 优先从推广名提取
    promo_match = re.search(r'推广名[：:]\s*([^\s,。\n]+)', all_text)
    if promo_match:
        info['name'] = promo_match.group(1).strip()
    
    # 提取项目名（常见房地产项目名)
    name_patterns = [
        r'(安澜[^\s,。]{0,10})',
        r'(保利[^\s,。]{0,10})',
        r'(万科[^\s,。]{0,10})',
        r'(华润[^\s,。]{0,10})',
        r'(中海[^\s,。]{0,10})',
    ]
    if not info['name']:
        for pattern in name_patterns:
            match = re.search(pattern, all_text)
            if match:
                info['name'] = match.group(1).strip()
                break
    
    # 提取开发商
    dev_match = re.search(r'开发商[：:]\s*([^\s,。\n]+)', all_text)
    if dev_match:
        info['developer'] = dev_match.group(1).strip()
    
    # 提取推广名
    promo_match = re.search(r'推广名[：:]\s*([^\s,。\n]+)', all_text)
    if promo_match:
        info['promo_name'] = promo_match.group(1).strip()
    
    # 提取备案名
    record_match = re.search(r'备案名[：:]\s*([^\s,。\n]+)', all_text)
    if record_match:
        info['record_name'] = record_match.group(1).strip()
    
    # 提取位置信息
    location_patterns = [
        r'位于([^,。\n]{5,30})',
        r'地处([^,。\n]{5,30})',
    ]
    for pattern in location_patterns:
        match = re.search(pattern, all_text)
        if match:
            info['location'] = match.group(1).strip()
            break
    
    # 提取户型面积范围
    area_patterns = [
        r'建筑面积约\s*(\d+-\d+)\s*[m²㎡]',
        r'(\d+-\d+)\s*[m²㎡]',
    ]
    for pattern in area_patterns:
        match = re.search(pattern, all_text)
        if match:
            info['area_range'] = match.group(1) + '㎡'
            break
    
    return info


def extract_dynamics(all_text):
    """提取项目动态信息"""
    dynamics = []
    
    patterns = [
        r'建筑面积约\s*(\d+-\d+)\s*[m²㎡][^。\n]{0,20}(加推|在售|开盘)',
        r'(\d+)\s*[m²㎡][^。\n]{0,20}户型[^。\n]{0,20}(在售|加推)',
        r'二?批次[^。\n]{0,30}(加推|在售)',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, all_text)
        for match in matches:
            dynamic_text = ''.join(match) if isinstance(match, tuple) else match
            if dynamic_text and dynamic_text not in dynamics:
                dynamics.append(dynamic_text)
    
    return dynamics[:5]


def extract_highlights(all_text):
    """提取核心卖点（分类整理）- 噪音过滤版"""
    highlights = {
        '区位优势': [],
        'CBD规划': [],
        '产业配套': [],
        '商业文化': [],
        '社区规划': [],
        '建筑设计': []
    }
    
    # 卖点提取规则
    highlight_rules = {
        '区位优势': [
            (r'核心区[，,]([^。\n]{5,40})', '核心区位'),
            (r'位于([^。\n]{10,50}核心区)', '核心区位'),
            (r'(\d+\.?\d*\s*km岸线)', '滨江岸线'),
            (r'(唯一官方认证[^。\n]{5,30})', '岸线认证'),
            (r'(黄浦江岸[^。\n]{5,40})', '滨江规划'),
            (r'(十年超强兑现力)', '发展成熟'),
            (r'(最大可成片开发面积)', '开发规模'),
        ],
        'CBD规划': [
            (r'(\d+万方核心CBD)', 'CBD体量'),
            (r'约(\d+万方)[^。\n]{5,30}CBD', 'CBD体量'),
            (r'双子塔', '地标建筑'),
            (r'约(\d+)米[^。\n]{5,30}地标', '地标建筑'),
            (r'(\d+栋[^。\n]{5,30}办公)', '办公配套'),
            (r'集齐七大顶级要素', 'CBD要素'),
        ],
        '产业配套': [
            (r'(阿迪达斯[^。\n]{5,30}总部)', '产业聚集'),
            (r'(Lululemon[^。\n]{5,30}总部)', '产业聚集'),
            (r'(生命医学[^。\n]{5,30})', '产业规划'),
            (r'(生物医药产业[^。\n]{5,30})', '产业规划'),
            (r'(前沿产业[^。\n]{5,30})', '产业规划'),
        ],
        '商业文化': [
            (r'(约\d+万方[^。\n]{5,30}零售)', '商业体量'),
            (r'(重奢购物[^。\n]{5,30})', '商业配套'),
            (r'(奢侈品旗舰店[^。\n]{5,30})', '商业配套'),
            (r'(国际顶奢品牌)', '商业配套'),
            (r'(空中商业长廊)', '商业特色'),
            (r'(\d+星级酒店)', '酒店配套'),
            (r'(美术馆[^。\n]{5,30})', '文化配套'),
            (r'(全球时尚艺术秀场)', '文化配套'),
        ],
        '社区规划': [
            (r'(首个首层抬板[^。\n]{5,40})', '社区特色'),
            (r'(立体园林[^。\n]{5,30})', '园林景观'),
            (r'(五大浮空花园)', '园林景观'),
            (r'(约\d+方双会所)', '会所配套'),
            (r'(约\d+万方商业街区)', '商业配套'),
            (r'(独立家政空间)', '户型特色'),
        ],
        '建筑设计': [
            (r'(天然石材[^。\n]{5,30})', '立面材质'),
            (r'(金属铝板[^。\n]{5,30})', '立面材质'),
            (r'(弧面玻璃[^。\n]{5,30})', '立面材质'),
            (r'(约\d+米挑高[^。\n]{5,30})', '归家仪式'),
            (r'(剧院式双首层)', '归家仪式'),
            (r'(宝盒十字序厅)', '归家仪式'),
            (r'(中央车站落客)', '归家仪式'),
        ]
    }
    
    # 匉分类提取
    for category, highlight_rules[category]:
        for pattern, label in highlight_rules[category]:
            matches = re.findall(pattern, all_text)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                
                text = match.strip()
                
                # 噪音过滤
                # 1. 声音信噪比（中文字符占比）
                chinese_chars = len(re.findall(r'[\u4e00-\u9fa5]', text))
                total_chars = len(re.sub(r'\s', '', text))
                if total_chars > 0 and chinese_chars / total_chars > 0.6:
                    continue
                
                # 2. OCR 噪音特征（乱码字符)
                noise_chars = len(re.findall(r'[^\w\u4e00-\u9fa5\s.,;:!?()\[\]]', text))
                if noise_chars > len(text) * 0.15:
                    continue
                
                # 3. 风格检查（包含"效果图"、"示意图"等）
                if re.search(r'效果图|示意图|意向图', text):
                    continue
                
                # 清理和格式化
                text = re.sub(r'\s+', ' ', text).strip()
                
                if len(text) > 5 and len(text) < 80:
                    formatted = f"{label}：{text}" if label not in text else text
                    highlights[category].append(formatted)
    
    # 去重
    for category in highlights:
        seen = set()
        unique_items = []
        for item in highlights[category]:
            if item not in seen:
                seen.add(item)
                unique_items.append(item)
        highlights[category] = unique_items[:5]
    
    return highlights


def extract_floorplan_details(all_text):
    """从PDF文字中提取详细户型信息"""
    floorplans = {}
    
    # 匹配户型模式：面积 + 户型格局
    pattern1 = r'(\d{2,4})\s*[m²㎡]?\s*(四[\+]?\d*房\s*(\d+)厅\s*(\d+)卫)'
    
    # 查找所有户型
    matches = re.finditer(pattern1, all_text, re.DOTALL)
    
    for match in matches:
        area = int(match.group(1))
        layout = match.group(2).strip()
        
        # 提取楼栋位置
        location_match = re.search(r'(\d+号楼\d+室)', all_text[match.end():match.end()+200])
        location = location_match.group(1) if location_match else '未知'
        
        # 提取特色亮点
        feature_text = all_text[match.end():match.end()+300]
        features = []
        extended_text = all_text[max(0, match.end()+400):]
        
        # 常见户型特色关键词
        feature_keywords = [
            '套房', '视野', '阳台', '衣帽间', '中岛', '吧台',
            '客厅', '厨房', '采光', '南向', '主卧', '通透',
            '面宽', '环幕', '玄关', '家政', '方厅', '家族', '双台盆'
        ]
        
        for line in extended_text.split('\n'):
            line = line.strip()
            if not line or '免责' in line or '买卖合同' in line or '本户型仅展示' in line or '装修效果' in line:
                continue
            
            if any(keyword in line for keyword in feature_keywords):
                clean_line = line.strip()
                if 5 < len(clean_line) < 50:
                    features.append(clean_line)
        
        # 添加卫生间信息到布局中
        bathroom_match = re.search(r'(\d+)卫', layout)
        if bathroom_match:
            pass
        else:
            bath_match = re.search(r'三卫|四卫|五卫', feature_text)
            if bath_match and '三卫' not in layout and '四卫' not in layout:
                layout += ' ' + bath_match.group(0)
        
        floorplans[area] = {
            'area': f'{area}㎡',
            'layout': layout,
            'location': location,
            'features': features[:5]
        }
    
    return floorplans


def generate_markdown_summary(data, output_dir):
    """
    生成智能整理的项目汇总 Markdown 文档
    
    Args:
        data: 包含所有处理数据的字典
        output_dir: 输出目录
        
    Returns:
        生成的文件路径
    """
    project_name = data.get("project_name", "未命名项目")
    folder_name = data.get("folder_name", datetime.now().strftime("%y%m%d_%H%M"))
    document_texts = data.get("document_texts", {})
    ocr_results = data.get("ocr_results", {})
    floorplans = data.get("floorplans", [])
    
    # 合并所有文本（文档文字 + OCR识别文字）
    all_text_parts = list(document_texts.values())
    
    # 添加 OCR 识别的文字
    if ocr_results:
        for img_path, ocr_data in ocr_results.items():
            if isinstance(ocr_data, dict) and ocr_data.get("success"):
                text = ocr_data.get("text", "")
                if text and text.strip():
                    all_text_parts.append(text)
    
    all_text = '\n\n'.join(all_text_parts)
    
    # 智能提取信息
    project_info = extract_project_info(all_text)
    dynamics = extract_dynamics(all_text)
    highlights = extract_highlights(all_text)
    floorplan_details = extract_floorplan_details(all_text)
    
    # 补充户型信息（从OCR识别的图片）
    for fp in floorplans:
        area = fp.get('area_num')
        if area and area not in floorplan_details:
            floorplan_details[area] = {
                'area': fp.get('area', f'{area}㎡'),
                'layout': fp.get('layout', '未知'),
                'location': '未知',
                'features': []
            }
    
    # 按面积排序
    sorted_areas = sorted(floorplan_details.keys())
    
    # 生成文档
    lines = []
    
    # 标题
    display_name = project_info.get('name') or project_name
    lines.append(f"# {display_name} 项目汇总")
    lines.append("")
    
    # 项目基础信息
    lines.append("## 项目基础信息")
    lines.append("")
    
    if project_info.get('name'):
        lines.append(f"- **项目名**：{project_info['name']}")
    if project_info.get('developer'):
        lines.append(f"- **开发商**：{project_info['developer']}")
    if project_info.get('promo_name'):
        lines.append(f"- **推广名**：{project_info['promo_name']}")
    if project_info.get('record_name'):
        lines.append(f"- **备案名**：{project_info['record_name']}")
    if project_info.get('location'):
        lines.append(f"- **项目位置**：{project_info['location']}")
    if project_info.get('area_range'):
        lines.append(f"- **主力户型**：{project_info['area_range']}")
    lines.append("")
    
    # 项目动态
    if dynamics:
        lines.append("## 项目动态")
        lines.append("")
        for dynamic in dynamics:
            lines.append(f"- {dynamic}")
        lines.append("")
    
    # 核心卖点
    has_highlights = any(highlights.values())
    if has_highlights:
        lines.append("## 核心卖点")
        lines.append("")
        
        for category, items in highlights.items():
            if items:
                lines.append(f"### {category}")
                lines.append("")
                for item in items:
                    lines.append(f"- {item}")
                lines.append("")
    
    # 户型汇总表
    lines.append("## 户型汇总")
    lines.append("")
    
    if sorted_areas:
        lines.append("| 面积 | 户型格局 | 楼栋位置 | 特色亮点 |")
        lines.append("|------|---------|----------|----------|")
        
        for area in sorted_areas:
            fp = floorplan_details[area]
            features_str = '、'.join(fp['features'][:3]) if fp['features'] else '-'
            lines.append(f"| {fp['area']} | {fp['layout']} | {fp['location']} | {features_str} |")
    else:
        lines.append("*未识别到户型信息*")
    lines.append("")
    
    # 户型详细说明
    if sorted_areas:
        lines.append("## 户型详细说明")
        lines.append("")
        
        for area in sorted_areas:
            fp = floorplan_details[area]
            lines.append(f"### {fp['area']} {fp['layout']}")
            lines.append("")
            lines.append(f"**楼栋位置**：{fp['location']}")
            lines.append("")
            
            if fp['features']:
                lines.append("**户型特色**：")
                lines.append("")
                for feature in fp['features']:
                    lines.append(f"- {feature}")
                lines.append("")
    
    # 户型图
    if floorplans:
        lines.append("## 户型图片")
        lines.append("")
        lines.append("已提取户型图至 `images/` 目录（按面积命名）：")
        lines.append("")
        
        for fp in sorted(floorplans, key=lambda x: x.get('area_num', 0) or 0):
            if fp.get('filename'):
                layout = fp.get('layout', '户型图')
                lines.append(f"- `{fp['filename']}` - {layout}")
        lines.append("")
    
    # 免责声明
    lines.append("## 免责声明")
    lines.append("")
    lines.append("1. 本宣传资料为要约邀请，不构成要约或销售承诺。")
    lines.append("2. 买卖双方的权利义务以双方签订的《商品房买卖合同》及其补充协议、附件等书面文件为准。")
    lines.append("3. 本户型仅展示平面布局示意，所示房屋的面积、户型、布局等以最终交付为准。")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"*文档生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
    
    # 写入文件
    output_file = os.path.join(output_dir, f"{project_name}_summarize.md")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    return output_file


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='生成智能整理的汇总文档')
    parser.add_argument('--data', required=True, help='数据JSON文件路径')
    parser.add_argument('--output', required=True, help='输出目录')
    
    args = parser.parse_args()
    
    with open(args.data, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    output_file = generate_markdown_summary(data, args.output)
    print(f"生成完成: {output_file}")
