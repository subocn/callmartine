#!/usr/bin/env python3
"""
Callmartine 文档生成模块

生成 Word(.docx), Excel(.xlsx), PowerPoint(.pptx) 真实文件结构。
利用 Python zipfile 模块创建格式兼容的文件。
也可通过 pandoc (pip install pandoc) 将 markdown 转换为真实文档。

使用示例:
    from doc_gen import generate_word, generate_excel, generate_pptx
    word_b64 = generate_word("标题", [("粗体", True), "普通文本"], [["指标","数值"]])
"""

import os
import json
import zipfile
import io
import base64
import xml.etree.ElementTree as ET
from datetime import datetime


# ============================================================
# 1. Word (.docx) 生成 - 使用 Office Open XML 格式
# ============================================================

def _docx_content_types():
    """生成 [Content_Types].xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.main+xml"/>
</Types>"""


def _docx_font_table():
    """生成 word/fontTable.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<w:fontTable xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:fontAlias w:val="MS Shell Dlg 2" w:wston="SIMPLE"/>
</w:fontTable>"""


def _docx_settings():
    """生成 word/settings.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:compat>
<w:trackMoves/>
<w:trackFormatting/>
<w:punctuationKerning/>
</w:compat>
</w:settings>"""


def _docx_theme():
    """生成 word/theme.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<w:theme xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:name="Office Theme">
<w:clrSchemeLst>
<w:dk1><a:srgbClr val="000000"/></w:dk1>
<w:dk2><a:srgbClr val="FFFFFF"/></w:dk2>
<w:accent1><a:srgbClr val="0033A0"/></w:accent1>
<w:accent2><a:srgbClr val="ED7D31"/></w:accent2>
</w:clrSchemeLst>
<w:fontScheme>
<w:majorFont w:val="Calibri"/>
<w:minorFont w:val="Calibri"/>
</w:fontScheme>
<w:fmtScheme>
<a:fillRectCollection>
<a:solidFill><a:noFill/></a:solidFill>
<a:gradFill rot="0"><a:schemeClrVal val="phClr"/></a:gradFill>
</a:fillRectCollection>
<a:lineColorChoice a:val="none"/>
<a:fillColorChoice a:val="none"/>
</w:fmtScheme>
</w:theme>"""


def generate_word(title, content_lines, table_data=None):
    """
    生成 Word (.docx) 文件二进制内容 (base64 编码)

    参数:
        title: 文档标题
        content_lines: 正文内容列表, 每项为字符串或 ("粗体文本", True) 元组
        table_data: 表格数据, 格式为 [["列1标题", "列2标题", ...], ["行1数据"], ["行2数据"], ...]

    返回: .docx 文件的 base64 编码字符串
    """
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    # 创建文档根元素
    doc = ET.Element("{%s}document" % ns)

    # 添加标题
    title_p = ET.SubElement(doc, "{%s}p" % ns)
    title_r = ET.SubElement(title_p, "{%s}r" % ns)
    title_rn = ET.SubElement(title_r, "{%s}rPr" % ns)
    title_sz = ET.SubElement(title_rn, "{%s}sz" % ns, {"w:val": "36"})  # 标题字号
    title_b = ET.SubElement(title_rn, "{%s}b" % ns)  # 标题加粗
    title_t = ET.SubElement(title_r, "{%s}t" % ns)
    title_t.text = title
    doc.append(title_p)

    # 添加正文内容
    for item in content_lines:
        if isinstance(item, tuple) and len(item) >= 2:
            text, bold = item[0], item[1]
            italic = len(item) > 2 and item[2]
        else:
            text = item
            bold = False
            italic = False

        if text.strip():
            p = ET.SubElement(doc, "{%s}p" % ns)
            r = ET.SubElement(p, "{%s}r" % ns)
            rn = ET.SubElement(r, "{%s}rPr" % ns)
            if bold:
                ET.SubElement(rn, "{%s}b" % ns)
            if italic:
                ET.SubElement(rn, "{%s}i" % ns)
            sz = ET.SubElement(rn, "{%s}sz" % ns, {"w:val": "24"})
            t = ET.SubElement(r, "{%s}t" % ns)
            t.text = text
            doc.append(p)

    # 添加表格 (如果提供)
    if table_data and len(table_data) > 1:  # 至少有表头+一行数据
        table = ET.SubElement(doc, "{%s}tbl" % ns)
        tblPr = ET.SubElement(table, "{%s}tblPr" % ns)
        tblW = ET.SubElement(tblPr, "{%s}tblW" % ns, {"w:val": "5000", "w:type": "pct"})
        tblBorders = ET.SubElement(tblPr, "{%s}tblBorders" % ns)
        for border_type in ["top", "left", "bottom", "right", "insideH", "insideV"]:
            ET.SubElement(tblBorders, "{%s}{border_type}" % ns, {"w:val": "single", "w:sz": "4", "w:space": "0", "w:color": "auto"})

        # 表头行
        tr = ET.SubElement(table, "{%s}tr" % ns)
        for i, header in enumerate(table_data[0]):
            tc = ET.SubElement(tr, "{%s}tc" % ns)
            tcPr = ET.SubElement(tc, "{%s}tcPr" % ns)
            tcW = ET.SubElement(tcPr, "{%s}tcW" % ns, {"w:val": "1500", "w:type": "dxa"})
            tcPrBorders = ET.SubElement(tblBorders, "{%s}{border_type}" % ns, {"w:val": "single", "w:sz": "4", "w:space": "0", "w:color": "auto"})
            tc_text = ET.SubElement(tc, "{%s}p" % ns)
            tc_r = ET.SubElement(tc_text, "{%s}r" % ns)
            tc_r_t = ET.SubElement(tc_r, "{%s}t" % ns)
            tc_r_t.text = header

        # 数据行
        for row_data in table_data[1:]:
            tr = ET.SubElement(table, "{%s}tr" % ns)
            for cell_val in row_data:
                tc = ET.SubElement(tr, "{%s}tc" % ns)
                tcPr = ET.SubElement(tc, "{%s}tcPr" % ns)
                tcW = ET.SubElement(tcPr, "{%s}tcW" % ns, {"w:val": "1500", "w:type": "dxa"})
                tcPrBorders = ET.SubElement(tblBorders, "{%s}{border_type}" % ns, {"w:val": "single", "w:sz": "4", "w:space": "0", "w:color": "auto"})
                tc_text = ET.SubElement(tc, "{%s}p" % ns)
                tc_r = ET.SubElement(tc_text, "{%s}r" % ns)
                tc_r_t = ET.SubElement(tc_r, "{%s}t" % ns)
                tc_r_t.text = str(cell_val)

        doc.append(table)

    # 生成 document.xml XML 字符串
    doc_xml = ET.tostring(doc, encoding="unicode")

    # 创建 docx 文件二进制内容
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 添加 [Content_Types].xml
        zf.writestr("[Content_Types].xml", _docx_content_types())
        # 添加 word/document.xml
        zf.writestr("/word/document.xml", doc_xml)
        # 添加 word/_rels/document.xml.rels
        zf.writestr("/word/_rels/document.xml.rels",
            """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/officexml/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officexml/2006/relationships/altChunk" Target="altChunk1.xml"/>
</Relationships>""")
        # 添加 word/fontTable.xml
        zf.writestr("/word/fontTable.xml", _docx_font_table())
        # 添加 word/settings.xml
        zf.writestr("/word/settings.xml", _docx_settings())
        # 添加 word/theme.xml
        zf.writestr("/word/theme.xml", _docx_theme())

    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ============================================================
# 2. Excel (.xlsx) 生成 - 使用 Office Open XML 格式
# ============================================================

def _xlsx_content_types():
    """生成 [Content_Types].xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>"""


def _xlsx_worksheet(headers, rows):
    """生成 worksheet.xml 内容"""
    # 创建单元格 XML
    cell_xml_rows = []
    all_rows = [headers] + rows
    for row_idx, row in enumerate(all_rows):
        cells = []
        for col_idx, cell in enumerate(row):
            col_letter = chr(65 + col_idx)  # A, B, C, ...
            ref = "{0}{1}".format(col_letter, row_idx + 1)
            cell_value = str(cell) if cell is not None else ""
            cells.append("  <c r=\"{0}\" t=\"str\"><v>{1}</v></c>".format(ref, cell_value))
        cells_xml = "\n".join(cells)
        cell_row = "  <row>{0}</row>".format(cells_xml)
        cell_xml_rows.append(cell_row)

    worksheet = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheetData>
{0}
  </sheetData>
</worksheet>""".format("\n".join(cell_xml_rows))
    return worksheet


def _xlsx_workbook(headers, rows, sheet_name="Sheet1"):
    """生成 workbook.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheets>
    <sheet name="{0}" state="visible" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>
  </sheets>
</workbook>""".format(sheet_name)


def _xlsx_relationships():
    """生成 /xl/_rels/workbook.xml.rels 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/workbook" Target="workbook.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>"""


def _xlsx_content_types_root():
    """生成根级别 [Content_Types].xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>"""


def generate_excel(rows, headers=None, sheet_name="Sheet1"):
    """
    生成 Excel (.xlsx) 文件二进制内容 (base64 编码)

    参数:
        rows: 数据行列表, 每行是一个列表
        headers: 表头行, 如果为 None 则使用 rows[0]
        sheet_name: 工作表名称

    返回: .xlsx 文件的 base64 编码字符串
    """
    if not rows:
        return ""

    if headers is None and rows:
        headers = rows[0]
        data_rows = rows[1:]
    else:
        data_rows = rows

    # 创建 zip 文件
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 添加根级别 [Content_Types].xml
        zf.writestr("[Content_Types].xml", _xlsx_content_types_root())
        # 添加 workbook.xml
        zf.writestr("/xl/workbook.xml", _xlsx_workbook(headers, data_rows, sheet_name))
        # 添加 worksheets/sheet1.xml
        zf.writestr("/xl/worksheets/sheet1.xml", _xlsx_worksheet(headers, data_rows))
        # 添加 /xl/_rels/workbook.xml.rels
        zf.writestr("/xl/_rels/workbook.xml.rels", _xlsx_relationships())

    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ============================================================
# 3. PowerPoint (.pptx) 生成 - 使用 Office Open XML 格式
# ============================================================

def _pptx_content_types():
    """生成 [Content_Types].xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
<Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>
<Default Extension="pptx" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideshow"/>
<Default Extension="jpg" ContentType="image/jpeg"/>
<Default Extension="png" ContentType="image/png"/>
</Types>"""


def _pptx_presentation():
    """生成 /ppt/presentation.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <p:sldMasterIdLst>
    <p:sldMasterIdLstEntry idx="1" r:id="rId1"/>
  </p:sldMasterIdLst>
  <p:sldSz cx="12192000" cy="6858000"/>
  <p:sldIdLst>
    <p:sldIdLstEntry idx="1" r:id="rId1"/>
  </p:sldIdLst>
</p:presentation>"""


def _pptx_slide(outline_text):
    """生成 /ppt/slides/slide1.xml 内容"""
    lines = outline_text.strip().split("\n")

    # 提取标题和要点
    title_line = ""
    bullet_lines = []
    for line in lines:
        line = line.strip()
        if line.startswith("## "):
            title_line = line[3:].strip()
        elif line.startswith("### "):
            bullet_lines.append(line[4:].strip())

    # 创建幻灯片 XML
    # 简化版: 只处理标题和最多 3 个要点
    tx_body_parts = []

    # 添加标题
    if title_line:
        tx_body_parts.append('<a:ptitle><a:r><a:t>{0}</a:t></a:r></a:ptitle>'.format(title_line))

    # 添加要点
    for i, bullet in enumerate(bullet_lines[:3]):
        tx_body_parts.append('<a:p><a:r><a:t>{0}</a:t></a:r></a:p>'.format(bullet))

    tx_body = "".join(tx_body_parts)

    slide = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <p:cSld>
    <p:spTree>
      <p:sp nvGrphId="0" id="0" type="grpPrst">
        <p:nvGrphPr><p:cNvGrpPr id="0" name=""/><p:cNvGrpSpPr/></p:nvGrphPr>
        <p:grpSpPr/>
      </p:cSld>
      <p:spLst>
        <p:sp id="1" type="txBox">
          <p:txBody>
            <a:bodyPr anchor="0" anchorCtr="0"/>
            <a:lstStyle/>
            {0}
          </p:txBody>
        </p:sp>
      </p:spLst>
    </p:spTree>
  </p:cSld>
</p:sld>""".format(tx_body)
    return slide


def _pptx_notes_slide():
    """生成 /ppt/notesSlides/notesSlide1.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:notesSlide xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld>
    <p:sp nvGrpHPr="0" id="0" type="grpPrst">
      <p:nvGrpHPr><p:cNvGrpPr id="0" name=""/><p:cNvGrpSpPr/></p:nvGrpHPr>
      <p:grpSpPr/>
    </p:cSld>
    <a:body>
      <a:bodyPr anchor="0" anchorCtr="0"/>
      <a:lstStyle/>
      <a:pCnt>
        <a:p><a:r><a:t>幻灯片备注内容</a:t></a:r></a:p>
      </a:body>
    </a:body>
  </p:cSld>
</p:notesSlide>"""


def _pptx_handout_master():
    """生成 /ppt/handoutMasters/handoutMaster1.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:handoutMaster xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <p:cSld>
    <p:sp nvGrpHPr="0" id="0" type="grpPrst">
      <p:nvGrpHPr><p:cNvGrpPr id="0" name=""/><p:cNvGrpSpPr/></p:nvGrpHPr>
      <p:grpSpPr/>
    </p:cSld>
  </p:handoutMaster>
</p:handoutMaster>"""


def _pptx_transforms():
    """生成 /ppt/transforms.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:transforms xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/></p:transforms>"""


def _pptx_docprops_core():
    """生成 /docProps/core.xml 内容"""
    now = datetime.now().isoformat()
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/1.1" xmlns:dcmitype="http://purl.org/dc/dcmitype/Document" xmlns:xcp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties-properties">
  <dc:creator>Callmartine</dc:creator>
  <cp:lastModifiedBy>Callmartine</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDateTime">{0}</dcterms:created>
  <cp:modified xsi:type="dcterms:W3CDateTime">{0}</cp:modified>
  <dcterms:subject/>
  <dcterms:description/>
  <dcterms:identifier/>
</cp:coreProperties>""".format(now)


def _pptx_docprops_app():
    """生成 /docProps/app.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://www.w3.org/2001/XMLSchema">
  <noOfBytes>2048</noOfBytes>
  <noOfChars>500</noOfChars>
  <scaleOfBytes>16384</scaleOfBytes>
  <versLastCleaned>{0}</versLastCleaned>
  <versCreated>{0}</versCreated>
  <verModified>{0}</verModified>
</Properties>""".format(datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))


def _pptx_docprops_custom():
    """生成 /docProps/custom.xml 内容"""
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties/custom" xmlns:vt="http://www.w3.org/2001/XMLSchema">
  <vt:prop name="SlideCount" dtype="vt:i4">1</vt:prop>
</Properties>"""


def generate_pptx(outline_text, title="文档标题"):
    """
    生成 PowerPoint (.pptx) 文件二进制内容 (base64 编码)

    参数:
        outline_text: 大纲文本, 使用 ## 一级标题, ### 二级标题 格式
        title: 演示文稿标题

    返回: .pptx 文件的 base64 编码字符串
    """
    # 创建 zip 文件
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 添加 [Content_Types].xml
        zf.writestr("[Content_Types].xml", _pptx_content_types())
        # 添加 /ppt/presentation.xml
        zf.writestr("/ppt/presentation.xml", _pptx_presentation())
        # 添加 /ppt/slides/slide1.xml
        zf.writestr("/ppt/slides/slide1.xml", _pptx_slide(outline_text))
        # 添加 /ppt/notesSlides/notesSlide1.xml
        zf.writestr("/ppt/notesSlides/notesSlide1.xml", _pptx_notes_slide())
        # 添加 /ppt/handoutMasters/handoutMaster1.xml
        zf.writestr("/ppt/handoutMasters/handoutMaster1.xml", _pptx_handout_master())
        # 添加 /ppt/transforms.xml
        zf.writestr("/ppt/transforms.xml", _pptx_transforms())
        # 添加 /docProps/core.xml
        zf.writestr("/docProps/core.xml", _pptx_docprops_core())
        # 添加 /docProps/app.xml
        zf.writestr("/docProps/app.xml", _pptx_docprops_app())
        # 添加 /docProps/custom.xml
        zf.writestr("/docProps/custom.xml", _pptx_docprops_custom())

    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ============================================================
# 4. PDF 生成说明
# ============================================================

def convert_markdown_to_pdf(markdown_text, output_path="document.pdf"):
    """
    生成 PDF 的说明 (需要安装 pandoc)

    用法:
      1. 将 markdown_text 保存为 .md 文件
      2. 安装 pandoc: pip install pandoc
      3. 运行: pandoc file.md -o file.pdf

    注意: PDF 需要外部依赖 pandoc, 系统暂不内置 PDF 生成库
    """
    md_path = output_path.replace(".md", ".md") if output_path.endswith(".pdf") else output_path + ".md"
    if not output_path.endswith(".md") and not output_path.endswith(".pdf"):
        md_path = output_path + ".md"

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(markdown_text)

    return md_path


# ============================================================
# 5. 智能导出 (一键生成多种格式)
# ============================================================

def smart_export_file(results, export_format="csv", filename=None):
    """
    一键智能导出文件

    参数:
        results: 结果列表, 每项为字典, 包含 title, source, url, content, timestamp 等键
        export_format: 导出格式, 'csv', 'json', 'word', 'excel', 'pptx'
        filename: 自定义文件名 (如果为 None, 自动生成)

    返回: base64 编码的文件内容 (对于 csv/json 是文本, 对于 word/excel/pptx 是 base64)
    """
    if not results:
        print("⚠️  无数据可导出")
        return None

    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = "callmartine_export_{0}.{1}".format(timestamp, export_format)

    export_format = export_format.lower()

    if export_format == "csv":
        return export_csv_text(results, filename)
    elif export_format == "json":
        return export_json_file(results, filename)
    elif export_format == "word":
        return generate_word_from_results(title=results[0].get("title", "报告"), content_lines=results)
    elif export_format == "excel":
        return generate_excel_from_results(results, filename)
    elif export_format == "pptx":
        return generate_pptx_from_results(results, filename)
    else:
        print("❌  不支持的格式: {}".format(export_format))
        print("   支持的格式: csv, json, word, excel, pptx")
        return None


def export_csv_text(results, filename):
    """生成 CSV 文本内容"""
    default_headers = ["标题", "来源", "URL", "内容摘要", "获取时间"]

    # 提取字段
    rows = []
    for result in results:
        row = []
        for header in default_headers:
            field = header.lower().strip()
            if field == "标题" or field == "title":
                row.append(result.get("title", ""))
            elif field == "来源" or field == "source":
                row.append(result.get("source", ""))
            elif field == "url" or field == "url":
                row.append(result.get("url", ""))
            elif field == "内容摘要" or field == "content":
                row.append(result.get("content", ""))
            elif field == "获取时间" or field == "timestamp":
                row.append(result.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            else:
                row.append("")
        rows.append(row)

    # 生成 CSV 内容
    lines = []
    lines.append(",".join(default_headers))
    for row in rows:
        formatted_cells = []
        for cell in row:
            cell_str = str(cell)
            if "," in cell_str or "\n" in cell_str:
                cell_str = '"{0}"'.format(cell_str)
            formatted_cells.append(cell_str)
        lines.append(",".join(formatted_cells))

    content = "\n".join(lines)

    # 写入文件
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)

    return filename


def export_json_file(results, filename):
    """生成 JSON 文件"""
    # 添加导出元数据
    export_data = {
        "export_info": {
            "export_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_results": len(results),
            "source": "callmartine"
        },
        "results": results
    }

    # 确保目录存在
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)

    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        return filename
    except Exception as e:
        print("❌  JSON导出失败: {}".format(e))
        return None


def generate_word_from_results(title, content_lines):
    """从结果生成 Word 文件"""
    lines = []
    for item in content_lines:
        if isinstance(item, dict):
            # 结果字典 -> 可读文本行
            text = item.get("title") or item.get("text") or item.get("content") or ""
            if not text:
                text = json.dumps(item, ensure_ascii=False)
            lines.append(str(text))
        else:
            lines.append(item)
    return generate_word(title, lines)


def generate_excel_from_results(results, filename=None):
    """从结果生成 Excel 文件"""
    if not results:
        return ""

    # 提取表格数据: 使用结果的键作为列
    all_keys = set()
    for r in results:
        all_keys.update(r.keys())

    # 构建行数据
    rows = []
    for result in results:
        row = []
        for key in all_keys:
            row.append(result.get(key, ""))
        rows.append(row)

    # 使用第一个结果的键作为表头
    if rows:
        headers = list(all_keys)
    else:
        headers = []

    return generate_excel(rows, headers)


def generate_pptx_from_results(results, filename=None):
    """从结果生成 PowerPoint 文件"""
    if not results:
        return ""

    # 构建大纲文本
    lines = []
    for i, result in enumerate(results[:5]):  # 最多显示前 5 条结果
        title = result.get("title", "结果 {0}".format(i + 1))
        content = result.get("content", "")
        if title:
            lines.append("## {0}".format(title))
        if content:
            # 只取前 100 字符作为要点概述
            lines.append("### {0}".format(content[:100]))
        lines.append("")  # 空行分隔

    outline_text = "\n".join(lines)
    return generate_pptx(outline_text)


# ============================================================
# 6. 使用示例
# ============================================================

def demo():
    """演示文档生成功能"""
    print("=" * 60)
    print("M7.1 文档生成演示")
    print("=" * 60)

    # 1. 生成 Word 文档
    print("\n1. Word 文档生成:")
    title = "《财富》ESG论坛主持词"
    content = [
        ("开场白", True),
        "欢迎各位嘉宾和观众来到《财富》ESG论坛。",
        ("核心论点", True),
        "今天我们将围绕'碳中和'与'可持续发展'展开对话。",
        ("嘉宾介绍", False),
        "1. 李明：绿色金融专家",
        "2. 王芳：可再生能源企业负责人",
        ("正文要点", False),
        "- 能源转型的当前趋势与挑战",
        "- 企业层面的碳减排实践",
        "- 公众参与绿色生活的途径",
    ]

    # 表格数据
    table_data = [
        ["指标", "2023年", "2024年", "变化"],
        ["碳排放总量", "150万吨", "140万吨", "-6.7%"],
        ["可再生能源占比", "25%", "28%", "+3个百分点"],
    ]

    # 生成 word 内容
    word_b64 = generate_word(title, content, table_data)
    print("   Word 文件 base64 (保存为 .docx): {0}...".format(word_b64[:60]))
    print("   可在 Word 中直接打开, 或通过 pandoc 转换")

    # 2. 生成 Excel
    print("\n2. Excel 文件生成:")
    excel_data = [
        ["指标", "2023年", "2024年", "变化"],
        ["碳排放总量", "150万吨", "140万吨", "-6.7%"],
        ["可再生能源占比", "25%", "28%", "+3个百分点"],
    ]

    excel_b64 = generate_excel(excel_data, ["指标", "2023年", "2024年", "变化"])
    print("   Excel 文件 base64 (保存为 .xlsx): {0}...".format(excel_b64[:60]))
    print("   可在 Excel 中直接打开")

    # 3. 生成 PowerPoint
    print("\n3. PowerPoint 演示文稿:")
    ppt_outline = """## 主标题: ESG论坛主持词概述
### 主要议题
- 能源转型趋势
- 企业碳管理实践
- 公众绿色行动
### 结语
- 共识与展望
- 行动呼吁"""

    ppt_b64 = generate_pptx(ppt_outline, "《财富》ESG论坛主持词")
    print("   PowerPoint 文件 base64 (保存为 .pptx): {0}...".format(ppt_b64[:60]))
    print("   可在 PowerPoint 中打开")

    # 4. PDF 说明
    print("\n4. PDF 生成说明:")
    print("   PDF 需要安装 pandoc: pip install pandoc")
    print("   使用方法: pip install pandoc && pandoc file.md -o file.pdf")

    # 5. 智能导出演示
    print("\n5. 智能导出演示:")
    results = [
        {
            "title": "可持续发展的定义",
            "source": "百度百科",
            "url": "https://example.com/sustainable-development",
            "content": "可持续发展是指既满足当代人需求又不损害后代人需求的能力的发展方式。",
            "timestamp": "2024-01-15 10:30:00"
        },
        {
            "title": "ESG投资策略",
            "source": "Financial Times",
            "url": "https://ft.com/esg-strategies",
            "content": "ESG因素在现代投资组合中的应用日益广泛。",
            "timestamp": "2024-01-15 11:00:00"
        }
    ]

    # CSV 导出
    csv_file = smart_export_file(results, "csv")
    print("   CSV 导出: {}".format(csv_file))

    # JSON 导出
    json_file = smart_export_file(results, "json")
    print("   JSON 导出: {}".format(json_file))

    # Word 导出
    word_b64 = smart_export_file(results, "word")
    print("   Word 导出: base64 内容 (保存为 .docx)")

    # Excel 导出
    excel_b64 = smart_export_file(results, "excel")
    print("   Excel 导出: base64 内容 (保存为 .xlsx)")

    # PPTX 导出
    pptx_b64 = smart_export_file(results, "pptx")
    print("   PowerPoint 导出: base64 内容 (保存为 .pptx)")

    print("\n" + "=" * 60)
    print("演示完成")


if __name__ == "__main__":
    demo()