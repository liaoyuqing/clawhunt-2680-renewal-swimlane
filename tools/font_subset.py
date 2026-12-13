# -*- coding: utf-8 -*-
"""Rebuild the bundled subset fonts used for PNG/PDF rendering.

Reads every string in renewal_model, subsets the source CJK font to exactly
the used glyphs and writes assets/fonts/RenewalSans-*.ttf so builds are
reproducible without shipping a 8 MB system font.  Requires fontTools.
"""
import os
import sys
from pathlib import Path

from fontTools import subset

sys.path.insert(0, str(Path(__file__).resolve().parent))
import renewal_model as M  # noqa: E402

CANDIDATES = [
    "AlibabaPuHuiTi_2_55_Regular.ttf", "AlibabaPuHuiTi-2-55-Regular.ttf",
    "msyh.ttc", "simhei.ttf", "SourceHanSansCN-Regular.otf",
    "NotoSansCJK-Regular.ttc", "NotoSansSC-Regular.otf",
]
CANDIDATES_BOLD = [
    "AlibabaPuHuiTi_2_65_Medium.ttf", "AlibabaPuHuiTi-2-65-Medium.ttf",
    "msyhbd.ttc", "simhei.ttf", "SourceHanSansCN-Bold.otf",
    "NotoSansCJK-Bold.ttc", "NotoSansSC-Bold.otf",
]


def font_dirs():
    dirs = []
    win = os.environ.get("WINDIR")
    if win:
        dirs.append(Path(win) / "Fonts")
    dirs += [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"),
             Path.home() / "Library" / "Fonts", Path("/System/Library/Fonts")]
    return [d for d in dirs if d.exists()]


def find_font(names):
    for root in font_dirs():
        for name in names:
            hits = sorted(root.rglob(name))
            if hits:
                return hits[0]
    return None


def collect_text():
    chars = set(" 0123456789-./%()（）：，、；·|＋→")
    for value in vars(M).values():
        if isinstance(value, str):
            chars.update(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    for sub in item.values():
                        if isinstance(sub, str):
                            chars.update(sub)
    chars.update(
        "泳道 步骤 定时事件 状态 转移 续约 会员 企业 经理 招商 主管 财务 管理层 空间 平台 归档 退租 退出"
    )
    return "".join(sorted(c for c in chars if c.isprintable() and not c.isspace()))


def build(src, text, dst):
    opts = subset.Options()
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.layout_features = ["*"]
    font = subset.load_font(str(src), opts)
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    font.save(str(dst))
    print("font", dst.name, dst.stat().st_size, "bytes from", src.name)


def main():
    text = collect_text()
    out = Path(M.FONT_REG).parent
    out.mkdir(parents=True, exist_ok=True)
    for names, target in ((CANDIDATES, M.FONT_REG), (CANDIDATES_BOLD, M.FONT_BOLD)):
        src = find_font(names)
        if src is None:
            raise SystemExit("no CJK source font found; install Alibaba PuHui Ti, Microsoft YaHei or Noto Sans CJK")
        build(src, text, Path(target))
    print("glyph count", len(text))


if __name__ == "__main__":
    main()