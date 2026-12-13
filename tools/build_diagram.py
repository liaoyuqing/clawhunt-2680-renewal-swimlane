# -*- coding: utf-8 -*-
"""由 renewal_model.py 生成四种交付形态：drawio 源文件、SVG、PNG、PDF。

用法：python tools/build_diagram.py
输出：diagram/renewal-swimlane.drawio / .svg / .png / .pdf
"""

import html
import json
import os
import shutil
import tempfile
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

import renewal_model as M

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "diagram"

TEXT = "#1F2937"
NOTE = "#5B6572"
EDGE = "#33475B"
LANE_FILL = "#F7F9FC"
LANE_HEAD = "#E8EEF7"
LANE_LINE = "#9AA7B8"

FILLS = {
    "step": ("#DAE8FC", "#4C6F9C"),
    "event": ("#FFF2CC", "#B8860B"),
    "decision": ("#FFE6CC", "#C77B24"),
    "subprocess": ("#E1D5E7", "#7A5A9A"),
    "end": ("#D5E8D4", "#4C8C4A"),
}


def _rgb(value):
    h = value.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

def esc(text):
    return html.escape(str(text), quote=True)


def text_runs(geo):
    runs = []
    cy = geo["y"] + 9 + 7.5
    for line in geo["title_lines"]:
        runs.append((line, M.TITLE_FS, True, TEXT, cy))
        cy += 15
    if geo["note_lines"]:
        cy += 2.0
        for line in geo["note_lines"]:
            runs.append((line, M.NOTE_FS, False, NOTE, cy))
            cy += 12.2
    return runs


def edge_label_anchor(edge):
    pts = edge["points"]
    best = None
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        length = abs(x2 - x1) + abs(y2 - y1)
        if best is None or length > best[0]:
            best = (length, x1, y1, x2, y2)
    length, x1, y1, x2, y2 = best
    if abs(x2 - x1) < 1.0:
        return x1 + 8, (y1 + y2) / 2.0, "left"
    span = abs(x2 - x1)
    if span < 90:
        return (x1 + x2) / 2.0, min(y1, y2) - 40.0, "center"
    return (x1 + x2) / 2.0, (y1 + y2) / 2.0 - 9, "center"


def build_drawio(layout):
    width = int(layout["width"])
    height = int(layout["height"])
    out = []
    out.append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>")
    out.append("<mxfile host=\"app.diagrams.net\" agent=\"clawhunt-2680\" version=\"24.7.7\">")
    out.append("  <diagram id=\"renewal-swimlane\" name=\"续约流程泳道图\">")
    out.append("    <mxGraphModel dx=\"%d\" dy=\"%d\" grid=\"1\" gridSize=\"10\" guides=\"1\" tooltips=\"1\" connect=\"1\" arrows=\"1\" fold=\"1\" page=\"1\" pageScale=\"1\" pageWidth=\"%d\" pageHeight=\"%d\" math=\"0\" shadow=\"0\">" % (width, height, width, height))
    out.append("      <root>")
    out.append("        <mxCell id=\"0\" />")
    out.append("        <mxCell id=\"1\" parent=\"0\" />")
    out.append("        <mxCell id=\"title\" value=\"%s\" style=\"text;html=1;align=left;verticalAlign=middle;fontSize=22;fontStyle=1;fontColor=%s;\" vertex=\"1\" parent=\"1\">" % (esc(layout["title"]), TEXT))
    out.append("          <mxGeometry x=\"40\" y=\"18\" width=\"1100\" height=\"34\" as=\"geometry\" />")
    out.append("        </mxCell>")
    out.append("        <mxCell id=\"subtitle\" value=\"%s\" style=\"text;html=1;align=left;verticalAlign=middle;fontSize=12;fontColor=%s;\" vertex=\"1\" parent=\"1\">" % (esc(layout["subtitle"]), NOTE))
    out.append("          <mxGeometry x=\"40\" y=\"54\" width=\"1800\" height=\"22\" as=\"geometry\" />")
    out.append("        </mxCell>")
    out.append("        <mxCell id=\"counts\" value=\"%s\" style=\"text;html=1;align=right;verticalAlign=middle;fontSize=12;fontColor=%s;\" vertex=\"1\" parent=\"1\">" % (esc(layout["counts"]), TEXT))
    out.append("          <mxGeometry x=\"%d\" y=\"26\" width=\"560\" height=\"22\" as=\"geometry\" />" % (width - 600))
    out.append("        </mxCell>")
    for lane in layout["lanes"]:
        style = ("swimlane;horizontal=0;startSize=%d;html=1;whiteSpace=wrap;fillColor=%s;"
                 "strokeColor=%s;fontSize=13;fontStyle=1;fontColor=%s;swimlaneFillColor=#FFFFFF;" % (M.HEADER_W, LANE_HEAD, LANE_LINE, TEXT))
        out.append("        <mxCell id=\"%s\" value=\"%s\" style=\"%s\" vertex=\"1\" parent=\"1\">" % (lane["id"], esc(lane["name"]), style))
        out.append("          <mxGeometry x=\"%d\" y=\"%d\" width=\"%d\" height=\"%d\" as=\"geometry\" />" % (lane["x"], lane["y"], lane["w"], lane["h"]))
        out.append("        </mxCell>")
    lane_xy = {lane["id"]: (lane["x"], lane["y"]) for lane in layout["lanes"]}
    for geo in layout["nodes"]:
        fill, stroke = FILLS.get(geo["kind"], ("#FFFFFF", "#666666"))
        if geo["kind"] == "decision":
            style = "rhombus;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;fontSize=11;fontStyle=1;fontColor=%s;" % (fill, stroke, TEXT)
        elif geo["kind"] == "event":
            style = "ellipse;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;fontSize=11;fontStyle=1;fontColor=%s;" % (fill, stroke, TEXT)
        elif geo["kind"] == "subprocess":
            style = "shape=process;whiteSpace=wrap;html=1;backgroundOutline=1;size=0.12;fillColor=%s;strokeColor=%s;fontSize=11;fontStyle=1;fontColor=%s;" % (fill, stroke, TEXT)
        elif geo["kind"] == "end":
            style = "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;fontSize=11;fontStyle=1;fontColor=%s;" % (fill, stroke, TEXT)
        else:
            style = "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;fontSize=11;fontStyle=1;fontColor=%s;" % (fill, stroke, TEXT)
        label = esc(geo["title"])
        if geo["note"]:
            label += "&lt;br&gt;&lt;font style=&quot;font-size:9px&quot; color=&quot;%s&quot;&gt;%s&lt;/font&gt;" % (NOTE, esc(geo["note"]))
        parent = geo["lane"]
        lx, ly = lane_xy[parent]
        out.append("        <mxCell id=\"%s\" value=\"%s\" style=\"%s\" vertex=\"1\" parent=\"%s\" kind=\"%s\" stepNo=\"%d\" laneName=\"%s\" receiver=\"%s\" ac=\"%s\">" % (
            geo["id"], label, style, parent, geo["kind"], geo["step"], esc(geo["role"]), esc(geo["role"]), esc(geo["ac"])))
        out.append("          <mxGeometry x=\"%d\" y=\"%d\" width=\"%d\" height=\"%d\" as=\"geometry\" />" % (
            geo["x"] - lx, geo["y"] - ly, geo["w"], geo["h"]))
        out.append("        </mxCell>")
    for i, edge in enumerate(layout["edges"]):
        dashed = ";dashed=1;dashPattern=8 6" if edge["style"] == "dashed" else ""
        style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeColor=%s;strokeWidth=1.2;"
                 "exitX=%.2f;exitY=%.2f;entryX=%.2f;entryY=%.2f;fontSize=9;labelBackgroundColor=#FFFFFF%s" % (
                     EDGE, edge["exit"][0], edge["exit"][1], edge["entry"][0], edge["entry"][1], dashed))
        out.append("        <mxCell id=\"edge-%02d\" value=\"%s\" style=\"%s\" edge=\"1\" parent=\"1\" source=\"%s\" target=\"%s\">" % (
            i + 1, esc(edge["label"]), style, edge["src"], edge["dst"]))
        inner = edge["points"][1:-1]
        if inner:
            out.append("          <mxGeometry relative=\"1\" as=\"geometry\">")
            out.append("            <Array as=\"points\">")
            for (px, py) in inner:
                out.append("              <mxPoint x=\"%d\" y=\"%d\" />" % (px, py))
            out.append("            </Array>")
            out.append("          </mxGeometry>")
        else:
            out.append("          <mxGeometry relative=\"1\" as=\"geometry\" />")
        out.append("        </mxCell>")
    out.append("        <mxCell id=\"legend\" value=\"%s\" style=\"text;html=1;align=left;verticalAlign=middle;fontSize=10;fontColor=%s;\" vertex=\"1\" parent=\"1\">" % (esc(layout["legend"]), NOTE))
    out.append("          <mxGeometry x=\"40\" y=\"%d\" width=\"%d\" height=\"44\" as=\"geometry\" />" % (height - M.LEGEND_H + 12, width - 80))
    out.append("        </mxCell>")
    out.append("      </root>")
    out.append("    </mxGraphModel>")
    out.append("  </diagram>")
    out.append("</mxfile>")
    return "\n".join(out)


def svg_node(geo):
    x, y, w, h = geo["x"], geo["y"], geo["w"], geo["h"]
    fill, stroke = FILLS.get(geo["kind"], ("#FFFFFF", "#666666"))
    parts = []
    if geo["kind"] == "decision":
        pts = "%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" % (x + w / 2, y, x + w, y + h / 2, x + w / 2, y + h, x, y + h / 2)
        parts.append("<polygon points=\"%s\" fill=\"%s\" stroke=\"%s\" stroke-width=\"1.4\"/>" % (pts, fill, stroke))
    elif geo["kind"] == "event":
        parts.append("<ellipse cx=\"%.1f\" cy=\"%.1f\" rx=\"%.1f\" ry=\"%.1f\" fill=\"%s\" stroke=\"%s\" stroke-width=\"1.4\"/>" % (
            x + w / 2, y + h / 2, w / 2, h / 2, fill, stroke))
    elif geo["kind"] == "subprocess":
        parts.append("<rect x=\"%.1f\" y=\"%.1f\" width=\"%.1f\" height=\"%.1f\" fill=\"%s\" stroke=\"%s\" stroke-width=\"1.4\"/>" % (x, y, w, h, fill, stroke))
        parts.append("<rect x=\"%.1f\" y=\"%.1f\" width=\"%.1f\" height=\"%.1f\" fill=\"none\" stroke=\"%s\" stroke-width=\"1.0\"/>" % (x + 7, y + 7, w - 14, h - 14, stroke))
    elif geo["kind"] == "end":
        parts.append("<rect x=\"%.1f\" y=\"%.1f\" width=\"%.1f\" height=\"%.1f\" rx=\"%.1f\" fill=\"%s\" stroke=\"%s\" stroke-width=\"1.4\"/>" % (x, y, w, h, h / 2, fill, stroke))
    else:
        parts.append("<rect x=\"%.1f\" y=\"%.1f\" width=\"%.1f\" height=\"%.1f\" rx=\"8\" fill=\"%s\" stroke=\"%s\" stroke-width=\"1.4\"/>" % (x, y, w, h, fill, stroke))
    for text, size, bold, color, cy in text_runs(geo):
        parts.append("<text x=\"%.1f\" y=\"%.1f\" font-size=\"%.1f\" font-weight=\"%s\" fill=\"%s\" text-anchor=\"middle\" dominant-baseline=\"central\">%s</text>" % (
            x + w / 2, cy, size, "600" if bold else "400", color, esc(text)))
    return "\n    ".join(parts)


def build_svg(layout):
    width = int(layout["width"])
    height = int(layout["height"])
    out = []
    out.append("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"%d\" height=\"%d\" viewBox=\"0 0 %d %d\" font-family=\"Alibaba PuHuiTi 2.0, Microsoft YaHei, Noto Sans CJK SC, sans-serif\">" % (width, height, width, height))
    out.append("  <defs>")
    out.append("    <marker id=\"arrow\" viewBox=\"0 0 10 10\" refX=\"9\" refY=\"5\" markerWidth=\"7\" markerHeight=\"7\" orient=\"auto-start-reverse\"><path d=\"M0,0 L10,5 L0,10 z\" fill=\"%s\"/></marker>" % EDGE)
    out.append("  </defs>")
    out.append("  <rect x=\"0\" y=\"0\" width=\"%d\" height=\"%d\" fill=\"#FFFFFF\"/>" % (width, height))
    out.append("  <text x=\"40\" y=\"42\" font-size=\"22\" font-weight=\"600\" fill=\"%s\">%s</text>" % (TEXT, esc(layout["title"])))
    out.append("  <text x=\"40\" y=\"66\" font-size=\"11.5\" fill=\"%s\">%s</text>" % (NOTE, esc(layout["subtitle"])))
    out.append("  <text x=\"%d\" y=\"42\" font-size=\"11.5\" text-anchor=\"end\" fill=\"%s\">%s</text>" % (width - 40, TEXT, esc(layout["counts"])))
    for lane in layout["lanes"]:
        out.append("  <rect x=\"%d\" y=\"%d\" width=\"%d\" height=\"%d\" fill=\"%s\" stroke=\"%s\" stroke-width=\"1\"/>" % (
            lane["x"], lane["y"], lane["w"], lane["h"], LANE_FILL, LANE_LINE))
        out.append("  <rect x=\"%d\" y=\"%d\" width=\"%d\" height=\"%d\" fill=\"%s\" stroke=\"%s\" stroke-width=\"1\"/>" % (
            lane["x"], lane["y"], M.HEADER_W, lane["h"], LANE_HEAD, LANE_LINE))
        out.append("  <text x=\"%.1f\" y=\"%.1f\" font-size=\"13\" font-weight=\"600\" fill=\"%s\" text-anchor=\"middle\" dominant-baseline=\"central\">%s</text>" % (
            lane["x"] + M.HEADER_W / 2.0, lane["y"] + lane["h"] / 2.0, TEXT, esc(lane["name"])))
    for edge in layout["edges"]:
        pts = " ".join("%.1f,%.1f" % (p[0], p[1]) for p in edge["points"])
        dash = " stroke-dasharray=\"8 6\"" if edge["style"] == "dashed" else ""
        out.append("  <polyline points=\"%s\" fill=\"none\" stroke=\"%s\" stroke-width=\"1.3\" marker-end=\"url(#arrow)\"%s/>" % (pts, EDGE, dash))
        if edge["label"]:
            lx, ly, align = edge_label_anchor(edge)
            tw = M.text_width(edge["label"], 9.0) + 6
            if align == "left":
                bx = lx - 3
                anchor = "start"
            else:
                bx = lx - tw / 2.0
                anchor = "middle"
            out.append("  <rect x=\"%.1f\" y=\"%.1f\" width=\"%.1f\" height=\"14\" rx=\"2\" fill=\"#FFFFFF\" fill-opacity=\"0.95\"/>" % (bx, ly - 7, tw))
            out.append("  <text x=\"%.1f\" y=\"%.1f\" font-size=\"9\" fill=\"%s\" text-anchor=\"%s\" dominant-baseline=\"central\">%s</text>" % (lx, ly, NOTE, anchor, esc(edge["label"])))
    for geo in layout["nodes"]:
        out.append("  " + svg_node(geo))
    out.append("  <text x=\"40\" y=\"%d\" font-size=\"10\" fill=\"%s\">%s</text>" % (height - M.LEGEND_H + 20, NOTE, esc(layout["legend"])))
    out.append("</svg>")
    return "\n".join(out)


def font(size, bold=False):
    return ImageFont.truetype(M.FONT_BOLD if bold else M.FONT_REG, max(8, int(round(size))))


def build_png(layout, path):
    scale = 1.3
    width = int(layout["width"] * scale)
    height = int(layout["height"] * scale)
    img = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    def box(geo):
        return [geo["x"] * scale, geo["y"] * scale, (geo["x"] + geo["w"]) * scale, (geo["y"] + geo["h"]) * scale]

    draw.text((40 * scale, 26 * scale), layout["title"], font=font(22 * scale, True), fill=TEXT)
    draw.text((40 * scale, 58 * scale), layout["subtitle"], font=font(11.5 * scale), fill=NOTE)
    counts_w = draw.textlength(layout["counts"], font=font(11.5 * scale))
    draw.text((width - 40 * scale - counts_w, 30 * scale), layout["counts"], font=font(11.5 * scale), fill=TEXT)
    for lane in layout["lanes"]:
        draw.rectangle([lane["x"] * scale, lane["y"] * scale, (lane["x"] + lane["w"]) * scale, (lane["y"] + lane["h"]) * scale], fill=LANE_FILL, outline=LANE_LINE)
        draw.rectangle([lane["x"] * scale, lane["y"] * scale, (lane["x"] + M.HEADER_W) * scale, (lane["y"] + lane["h"]) * scale], fill=LANE_HEAD, outline=LANE_LINE)
        draw.text(((lane["x"] + M.HEADER_W / 2.0) * scale, (lane["y"] + lane["h"] / 2.0) * scale), lane["name"], font=font(13 * scale, True), fill=TEXT, anchor="mm")
    for edge in layout["edges"]:
        pts = [(p[0] * scale, p[1] * scale) for p in edge["points"]]
        if edge["style"] == "dashed":
            for i in range(len(pts) - 1):
                (x1, y1), (x2, y2) = pts[i], pts[i + 1]
                length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                if length == 0:
                    continue
                pos = 0.0
                while pos < length:
                    end = min(pos + 9.0, length)
                    sx = x1 + (x2 - x1) * pos / length
                    sy = y1 + (y2 - y1) * pos / length
                    ex = x1 + (x2 - x1) * end / length
                    ey = y1 + (y2 - y1) * end / length
                    draw.line([(sx, sy), (ex, ey)], fill=EDGE, width=2)
                    pos += 15.0
        else:
            draw.line(pts, fill=EDGE, width=2, joint="curve")
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        dx, dy = x2 - x1, y2 - y1
        length = max(1e-6, (dx * dx + dy * dy) ** 0.5)
        ux, uy = dx / length, dy / length
        tipx, tipy = x2, y2
        bx, by = tipx - ux * 9, tipy - uy * 9
        px, py = -uy, ux
        draw.polygon([(tipx, tipy), (bx + px * 4.5, by + py * 4.5), (bx - px * 4.5, by - py * 4.5)], fill=EDGE)
        if edge["label"]:
            lx, ly, align = edge_label_anchor(edge)
            fnt = font(9 * scale)
            tw = draw.textlength(edge["label"], font=fnt)
            if align == "left":
                bx, anchor = lx - 3, "lm"
            else:
                bx, anchor = lx - (tw + 6) / (2 * scale), "mm"
            draw.rectangle([bx * scale, (ly - 7) * scale, (bx + (tw + 6) / scale) * scale, (ly + 7) * scale], fill="#FFFFFF")
            draw.text((lx * scale, ly * scale), edge["label"], font=fnt, fill=NOTE, anchor=anchor)
    for geo in layout["nodes"]:
        boxv = box(geo)
        fill, stroke = FILLS.get(geo["kind"], ("#FFFFFF", "#666666"))
        if geo["kind"] == "decision":
            cx = (geo["x"] + geo["w"] / 2) * scale
            cy = (geo["y"] + geo["h"] / 2) * scale
            draw.polygon([(cx, geo["y"] * scale), ((geo["x"] + geo["w"]) * scale, cy), (cx, (geo["y"] + geo["h"]) * scale), (geo["x"] * scale, cy)], fill=fill, outline=stroke)
        elif geo["kind"] == "event":
            draw.ellipse(boxv, fill=fill, outline=stroke, width=2)
        elif geo["kind"] == "subprocess":
            draw.rectangle(boxv, fill=fill, outline=stroke, width=2)
            draw.rectangle([boxv[0] + 7 * scale, boxv[1] + 7 * scale, boxv[2] - 7 * scale, boxv[3] - 7 * scale], outline=stroke)
        elif geo["kind"] == "end":
            draw.rounded_rectangle(boxv, radius=(geo["h"] / 2) * scale, fill=fill, outline=stroke, width=2)
        else:
            draw.rounded_rectangle(boxv, radius=8 * scale, fill=fill, outline=stroke, width=2)
        for text, size, bold, color, cy in text_runs(geo):
            draw.text(((geo["x"] + geo["w"] / 2) * scale, cy * scale), text, font=font(size * scale, bold), fill=color, anchor="mm")
    draw.text((40 * scale, (layout["height"] - M.LEGEND_H + 18) * scale), layout["legend"], font=font(10 * scale), fill=NOTE)
    img.save(str(path), "PNG", optimize=True)
    return {"width": width, "height": height}


def subset_font(src, text, dst):
    from fontTools import subset as fts
    opts = fts.Options()
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.recalc_bounds = True
    opts.layout_features = ["*"]
    font = fts.load_font(src, opts)
    sub = fts.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    font.save(dst)


def build_pdf(layout, path):
    page_w = 2384  # A1 width in points; page height follows the canvas ratio
    margin = 40
    scale = (page_w - margin * 2) / layout["width"]
    page_h = round(layout["height"] * scale + margin * 2)
    off_x = margin
    off_y = margin
    chars = set()
    for s in [layout["title"], layout["subtitle"], layout["counts"], layout["legend"]]:
        chars.update(s)
    for lane in layout["lanes"]:
        chars.update(lane["name"])
    for geo in layout["nodes"]:
        for line in geo["title_lines"] + geo["note_lines"]:
            chars.update(line)
    for edge in layout["edges"]:
        chars.update(edge["label"])
    subset_text = "".join(sorted(chars)) + " 0123456789-./%()"
    tmpdir = tempfile.mkdtemp(prefix="clawhunt2680-")
    reg_path = os.path.join(tmpdir, "reg.ttf")
    bold_path = os.path.join(tmpdir, "bold.ttf")
    subset_font(M.FONT_REG, subset_text, reg_path)
    subset_font(M.FONT_BOLD, subset_text, bold_path)
    doc = fitz.open()
    page = doc.new_page(width=page_w, height=page_h)
    f_reg = fitz.Font(fontfile=reg_path)
    f_bold = fitz.Font(fontfile=bold_path)
    tw_text = fitz.TextWriter(page.rect, color=_rgb(TEXT))
    tw_bold = fitz.TextWriter(page.rect, color=_rgb(TEXT))
    tw_note = fitz.TextWriter(page.rect, color=_rgb(NOTE))

    def rect(x, y, w, h):
        return fitz.Rect(off_x + x * scale, off_y + y * scale, off_x + (x + w) * scale, off_y + (y + h) * scale)

    def writer_for(bold, color):
        if bold:
            return tw_bold, f_bold
        if color == NOTE:
            return tw_note, f_reg
        return tw_text, f_reg

    def put(cx, cy, text, size, bold=False, color=TEXT):
        tw, fnt = writer_for(bold, color)
        fs = size * scale
        width = fnt.text_length(text, fs)
        tw.append((off_x + cx * scale - width / 2.0, off_y + cy * scale + fs * 0.36), text, font=fnt, fontsize=fs)

    def put_left(x, y, text, size, bold=False, color=TEXT):
        tw, fnt = writer_for(bold, color)
        fs = size * scale
        tw.append((off_x + x * scale, off_y + y * scale + fs * 0.36), text, font=fnt, fontsize=fs)

    put_left(40, 32, layout["title"], 22, True)
    put_left(40, 62, layout["subtitle"], 11.5)
    counts_w = f_reg.text_length(layout["counts"], 11.5 * scale)
    tw_text.append((off_x + (layout["width"] - 40) * scale - counts_w, off_y + 32 * scale + 11.5 * scale * 0.36),
                   layout["counts"], font=f_reg, fontsize=11.5 * scale)
    for lane in layout["lanes"]:
        page.draw_rect(rect(lane["x"], lane["y"], lane["w"], lane["h"]), color=_rgb(LANE_LINE), fill=_rgb(LANE_FILL), width=0.8)
        page.draw_rect(rect(lane["x"], lane["y"], M.HEADER_W, lane["h"]), color=_rgb(LANE_LINE), fill=_rgb(LANE_HEAD), width=0.8)
        put(lane["x"] + M.HEADER_W / 2.0, lane["y"] + lane["h"] / 2.0, lane["name"], 13, True)
    for edge in layout["edges"]:
        raw = [(off_x + p[0] * scale, off_y + p[1] * scale) for p in edge["points"]]
        pts = [fitz.Point(x, y) for (x, y) in raw]
        dashes = "[6 4] 0" if edge["style"] == "dashed" else None
        page.draw_polyline(pts, color=_rgb(EDGE), width=1.1, dashes=dashes)
        (x1, y1) = raw[-2]
        (x2, y2) = raw[-1]
        dx, dy = x2 - x1, y2 - y1
        length = max(1e-6, (dx * dx + dy * dy) ** 0.5)
        ux, uy = dx / length, dy / length
        tip = fitz.Point(x2, y2)
        b1 = fitz.Point(x2 - ux * 9 + uy * 4.5, y2 - uy * 9 - ux * 4.5)
        b2 = fitz.Point(x2 - ux * 9 - uy * 4.5, y2 - uy * 9 + ux * 4.5)
        page.draw_polyline([tip, b1, b2], color=_rgb(EDGE), fill=_rgb(EDGE), closePath=True)
        if edge["label"]:
            lx, ly, align = edge_label_anchor(edge)
            fnt = f_reg
            fs = 9 * scale
            tw = fnt.text_length(edge["label"], fs)
            if align == "left":
                bx = lx - 3 * scale
            else:
                bx = lx * scale + off_x - (tw + 6 * scale) / 2.0
            page.draw_rect(fitz.Rect(bx, off_y + (ly - 7) * scale, bx + tw + 6 * scale, off_y + (ly + 7) * scale),
                           color=None, fill=_rgb("#FFFFFF"), width=0)
            if align == "left":
                tw_note.append((bx + 3 * scale, off_y + ly * scale + fs * 0.36), edge["label"], font=fnt, fontsize=fs)
            else:
                tw_note.append((off_x + lx * scale - tw / 2.0, off_y + ly * scale + fs * 0.36), edge["label"], font=fnt, fontsize=fs)
    for geo in layout["nodes"]:
        r = rect(geo["x"], geo["y"], geo["w"], geo["h"])
        fill, stroke = FILLS.get(geo["kind"], ("#FFFFFF", "#666666"))
        if geo["kind"] == "decision":
            cx, cy = (geo["x"] + geo["w"] / 2.0) * scale + off_x, (geo["y"] + geo["h"] / 2.0) * scale + off_y
            pts = [fitz.Point(cx, r.y0), fitz.Point(r.x1, cy), fitz.Point(cx, r.y1), fitz.Point(r.x0, cy)]
            page.draw_polyline(pts, color=_rgb(stroke), fill=_rgb(fill), width=1.2, closePath=True)
        elif geo["kind"] == "event":
            page.draw_oval(r, color=_rgb(stroke), fill=_rgb(fill), width=1.2)
        elif geo["kind"] == "subprocess":
            page.draw_rect(r, color=_rgb(stroke), fill=_rgb(fill), width=1.2)
            page.draw_rect(fitz.Rect(r.x0 + 7 * scale, r.y0 + 7 * scale, r.x1 - 7 * scale, r.y1 - 7 * scale), color=_rgb(stroke), width=0.9)
        elif geo["kind"] == "end":
            page.draw_rect(r, color=_rgb(stroke), fill=_rgb(fill), width=1.2, radius=0.5)
        else:
            page.draw_rect(r, color=_rgb(stroke), fill=_rgb(fill), width=1.2, radius=0.14)
        for text, size, bold, color, cy in text_runs(geo):
            put(geo["x"] + geo["w"] / 2.0, cy, text, size, bold, color)
    put_left(40, layout["height"] - M.LEGEND_H + 18, layout["legend"], 10, False, NOTE)
    tw_text.write_text(page)
    tw_bold.write_text(page)
    tw_note.write_text(page)
    doc.set_metadata({"title": layout["title"], "author": "ClawForge", "creator": "clawhunt-2680-renewal-swimlane"})
    doc.subset_fonts()
    doc.save(str(path), garbage=4, deflate=True)
    doc.close()
    shutil.rmtree(tmpdir, ignore_errors=True)
    return {"page_width": page_w, "page_height": page_h, "scale": round(scale, 4)}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    layout = M.build_layout()
    drawio = build_drawio(layout)
    (OUT / "renewal-swimlane.drawio").write_text(drawio + "\n", encoding="utf-8")
    (OUT / "renewal-swimlane.svg").write_text(build_svg(layout) + "\n", encoding="utf-8")
    png_meta = build_png(layout, OUT / "renewal-swimlane.png")
    pdf_meta = build_pdf(layout, OUT / "renewal-swimlane.pdf")
    report = {
        "canvas": {"width": layout["width"], "height": layout["height"]},
        "lanes": len(layout["lanes"]),
        "nodes": len(layout["nodes"]),
        "edges": len(layout["edges"]),
        "events": len([n for n in layout["nodes"] if n["kind"] == "event"]),
        "subprocess": len([n for n in layout["nodes"] if n["kind"] == "subprocess"]),
        "png": png_meta,
        "pdf": pdf_meta,
        "files": {},
    }
    for name in ["renewal-swimlane.drawio", "renewal-swimlane.svg", "renewal-swimlane.png", "renewal-swimlane.pdf"]:
        report["files"][name] = (OUT / name).stat().st_size
    print("diagram built:", json.dumps(report, ensure_ascii=False))
    return report


if __name__ == "__main__":
    main()