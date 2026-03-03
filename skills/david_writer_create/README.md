# David Writer Create 技能

快速从房地产宣发文档生成 Amy 风格公众号文章。

## 快速开始

### 方式一：简单调用

```
用户：使用 david_writer_create 技能处理这些文档：
      D:\Desktop\安澜.docx
      D:\Desktop\户型图.pdf
```

Claude 将自动：
1. ✅ 调用 `david_writer_summarize` 生成汇总
2. ✅ 读取汇总材料和户型图
3. ✅ 生成 Amy 风格公众号文章（≥2500字）
4. ✅ 保存为 `安澜_mp_article.md`

### 方式二：指定项目名

```
用户：为"安澜上海"项目生成公众号文章
      文档：D:\Desktop\安澜.docx
```

## 输出结果

```
YYMMDD_HHMM/
├── 安澜_summarize.md       # 项目汇总（自动生成）
├── 安澜_mp_article.md      # ⭐ 公众号文章（新生成）
├── images/                  # 户型图
│   ├── 192m².jpeg
│   ├── 238m².jpeg
│   └── 275m².jpeg
└── ...
```

## 文章特点

- ✅ **字数≥2500字**：详细价格分析、户型解读、购买建议
- ✅ **Amy人设风格**：数据驱动、敢说真话、购房者立场
- ✅ **去AI味道**：具体数字、真实场景、对比分析
- ✅ **户型图引用**：自动引用 images/ 目录下的户型图
- ✅ **结构规范**：开场白 + 钩子 + 卖点 + 价格分析 + 购买建议 + CTA

## 依赖技能

- `david_writer_summarize` - 必需

## 示例

查看 `examples/安澜_mp_article_example.md` 了解生成文章的结构和风格。

## 详细说明

查看 `SKILL.md` 了解完整的工作流程和技术细节。

---

**版本**：1.0 | **维护者**：David
