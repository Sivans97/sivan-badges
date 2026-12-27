#!/usr/bin/env python3
"""Sivan Badges: dark-glass capsule badge pack generator (Xperience/Nuvio format).

Draws every badge PNG programmatically (no third-party artwork), writes
badges.json pointing at the raw GitHub URLs, and a preview sheet.
Fonts are downloaded on demand (Montserrat / Noto Sans SC, both OFL).
"""
import base64
import io
import json
import os
import re
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
TOOLS = os.path.join(ROOT, "tools")
RAW_BASE = "https://raw.githubusercontent.com/Sivans97/loon-sub/main/badges"

FONTS = {
    "Montserrat.ttf": "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf",
    "NotoSansSC.ttf": "https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf",
}

# id, display name, label drawn on the capsule, regex, group, tier
# tier: "gold" = premium accent, "plain" = restrained white
BADGES = [
    # ---- resolution ----
    ("res-4k", "4K", "4K", r"(?i)(?<![a-z0-9])(2160p|4k|uhd)(?![a-z0-9])", "resolution", "gold"),
    ("res-1080p", "1080p", "1080p", r"(?i)(?<![0-9])1080p(?![0-9])", "resolution", "plain"),
    ("res-720p", "720p", "720p", r"(?i)(?<![0-9])720p(?![0-9])", "resolution", "plain"),
    ("res-480p", "480p", "480p", r"(?i)(?<![0-9])480p(?![0-9])", "resolution", "plain"),
    # ---- source ----
    ("src-remux", "REMUX", "REMUX", r"(?i)\bremux\b", "source", "gold"),
    ("src-bluray", "BluRay", "BluRay", r"(?i)^(?=.*(?:blu-?ray|bdrip|brrip))(?!.{0,200}remux)", "source", "plain"),
    ("src-webdl", "WEB-DL", "WEB-DL", r"(?i)(?<![a-z])web[ ._-]?dl(?![a-z])", "source", "plain"),
    ("src-webrip", "WEBRip", "WEBRip", r"(?i)(?<![a-z])web[ ._-]?rip(?![a-z])", "source", "plain"),
    ("src-hdtv", "HDTV", "HDTV", r"(?i)\bhdtv\b", "source", "plain"),
    # ---- video ----
    ("vid-dv", "Dolby Vision", "DOLBY VISION", r"(?i)(dolby[ ._-]?vision|dovi|(?<![a-z])dv(?![a-z]))", "video", "gold"),
    ("vid-hdr10plus", "HDR10+", "HDR10+", r"(?i)hdr10(\+|plus)", "video", "plain"),
    ("vid-hdr10", "HDR10", "HDR10", r"(?i)hdr10(?![+a-z])", "video", "plain"),
    ("vid-hdr", "HDR", "HDR", r"(?i)(?<![a-z0-9])hdr(?![a-z0-9+])", "video", "plain"),
    ("vid-sdr", "SDR", "SDR", r"(?i)\bsdr\b", "video", "plain"),
    ("vid-hevc", "HEVC", "HEVC", r"(?i)(hevc|x265|h[ ._-]?265)", "video", "plain"),
    ("vid-avc", "AVC", "AVC", r"(?i)(?<![a-z])(avc|x264|h[ ._-]?264)(?![0-9])", "video", "plain"),
    ("vid-av1", "AV1", "AV1", r"(?i)(?<![a-z0-9])av1(?![a-z0-9])", "video", "plain"),
    ("vid-10bit", "10bit", "10bit", r"(?i)(?<![0-9])10[ ._-]?bit", "video", "plain"),
    ("vid-60fps", "60fps", "60fps", r"(?i)(?<![0-9])60[ ._-]?fps", "video", "plain"),
    # ---- audio ----
    ("aud-atmos", "Dolby Atmos", "DOLBY ATMOS", r"(?i)atmos", "audio", "gold"),
    ("aud-truehd", "TrueHD", "TrueHD", r"(?i)true[ ._-]?hd", "audio", "plain"),
    ("aud-dtshdma", "DTS-HD MA", "DTS-HD MA", r"(?i)dts[ ._-]?hd[ ._-]?ma", "audio", "plain"),
    ("aud-dtsx", "DTS:X", "DTS:X", r"(?i)dts[ ._: -]?x(?![a-z])", "audio", "plain"),
    ("aud-dts", "DTS", "DTS", r"(?i)(?<![a-z])dts(?![a-z]|[ ._: -]?(hd|x))", "audio", "plain"),
    ("aud-flac", "FLAC", "FLAC", r"(?i)\bflac\b", "audio", "plain"),
    ("aud-aac", "AAC", "AAC", r"(?i)(?<![a-z])aac(?![a-z])", "audio", "plain"),
    ("aud-71", "7.1", "7.1", r"(?<![0-9])7\.1(?![0-9])", "audio", "plain"),
    ("aud-51", "5.1", "5.1", r"(?<![0-9])5\.1(?![0-9])", "audio", "plain"),
    ("aud-20", "2.0", "2.0", r"(?<![0-9])2\.0(?![0-9])", "audio", "plain"),
    # ---- edition ----
    ("ed-imax-enhanced", "IMAX Enhanced", "IMAX ENHANCED", r"(?i)imax[ ._-]?enhanced", "edition", "gold"),
    ("ed-imax", "IMAX", "IMAX", r"(?i)(?<![a-z])imax(?![a-z]|[ ._-]?enhanced)", "edition", "plain"),
    ("ed-criterion", "Criterion", "CRITERION", r"(?i)criterion", "edition", "plain"),
    ("ed-directors-cut", "Director's Cut", "DIRECTOR'S CUT", r"(?i)director'?s?[ ._-]?cut", "edition", "plain"),
    ("ed-extended", "Extended", "EXTENDED", r"(?i)(?<![a-z])extended(?![a-z])", "edition", "plain"),
    ("ed-unrated", "Unrated", "UNRATED", r"(?i)\bunrated\b", "edition", "plain"),
    # ---- language (Chinese) ----
    ("lang-guopei", "国配", "国配", r"(国配|国语配音|普通话配音|国语音轨)", "language", "plain"),
    ("lang-zhongzi", "中字", "中字", r"(中字|中文字幕|简中|繁中|简体中文|繁体中文|(?<![a-zA-Z])chs(?![a-zA-Z])|(?<![a-zA-Z])cht(?![a-zA-Z]))", "language", "plain"),
    ("lang-shuangyu", "双语字幕", "双语字幕", r"(双语|双字幕|中英字幕)", "language", "plain"),
]

GROUPS = [
    ("resolution", "画质", "#C9A227"),
    ("source", "来源", "#5B8DEF"),
    ("video", "视频", "#9B7EDE"),
    ("audio", "音频", "#3FA7A0"),
    ("edition", "版本", "#D96C7B"),
    ("language", "语言", "#6FAE5E"),
]
GROUP_DOT = {g[0]: g[2] for g in GROUPS}

H = 96            # final height px
SS = 3            # supersampling
FONT_SIZE = 43
TRACKING = 3      # letter spacing px (at final scale)
PAD_X = 34
DOT_R = 7
DOT_GAP = 16


def ensure_fonts():
    for name, url in FONTS.items():
        path = os.path.join(TOOLS, name)
        if not os.path.exists(path) or os.path.getsize(path) < 10000:
            print("downloading", name)
            urllib.request.urlretrieve(url, path)


def load_font(label, size):
    is_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in label)
    path = os.path.join(TOOLS, "NotoSansSC.ttf" if is_cjk else "Montserrat.ttf")
    font = ImageFont.truetype(path, size)
    try:
        font.set_variation_by_axes([780 if is_cjk else 800])
    except Exception:
        pass
    return font


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def text_width(draw, label, font, tracking):
    w = 0
    for ch in label:
        w += draw.textlength(ch, font=font) + tracking
    return w - tracking


def draw_tracked(draw, xy, label, font, fill, tracking):
    x, y = xy
    for ch in label:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking


def vertical_gradient(w, h, top, bottom):
    grad = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        grad.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return grad.resize((w, h))


def make_badge(label, group, tier):
    s = SS
    h = H * s
    font = load_font(label, FONT_SIZE * s)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = text_width(probe, label, font, TRACKING * s)
    w = int(PAD_X * 2 * s + DOT_R * 2 * s + DOT_GAP * s + tw)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # capsule body: dark glass gradient
    body = vertical_gradient(w, h, (44, 48, 58), (16, 18, 23)).convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=255)
    img.paste(body, (0, 0), mask)

    # top glass highlight, clipped to capsule
    hl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(hl).ellipse([-w * 0.1, -h * 0.95, w * 1.1, h * 0.42],
                                fill=(255, 255, 255, 20))
    hl = hl.filter(ImageFilter.GaussianBlur(10 * s))
    hl.putalpha(Image.composite(hl.getchannel("A"), Image.new("L", (w, h), 0), mask))
    img.alpha_composite(hl)

    d = ImageDraw.Draw(img)
    # fine border + inner top edge light
    d.rounded_rectangle([1 * s, 1 * s, w - 2 * s, h - 2 * s], radius=h // 2 - s,
                        outline=(255, 255, 255, 72), width=max(1, int(1.4 * s)))
    d.arc([3 * s, 3 * s, w - 4 * s, h - 4 * s], start=180, end=360,
          fill=(255, 255, 255, 42), width=max(1, int(1.2 * s)))

    # category dot
    cx = PAD_X * s + DOT_R * s
    cy = h // 2
    dot = hex_rgb(GROUP_DOT[group]) if tier != "gold" else (232, 197, 106)
    r = DOT_R * s
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dot + (255,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 60), width=s)

    # text, vertically centred on cap height
    tx = PAD_X * s + DOT_R * 2 * s + DOT_GAP * s
    bbox = probe.textbbox((0, 0), label, font=font)
    ty = (h - (bbox[3] - bbox[1])) // 2 - bbox[1]
    if tier == "gold":
        # gold gradient text via mask
        tmask = Image.new("L", (w, h), 0)
        draw_tracked(ImageDraw.Draw(tmask), (tx, ty), label, font, 255, TRACKING * s)
        gold = vertical_gradient(w, h, (250, 226, 160), (201, 152, 52)).convert("RGBA")
        img.paste(gold, (0, 0), tmask)
    else:
        draw_tracked(d, (tx, ty), label, font, (242, 244, 248, 255), TRACKING * s)

    return img.resize((round(w / s), H), Image.LANCZOS)


def main():
    ensure_fonts()
    os.makedirs(ASSETS, exist_ok=True)
    filters = []
    images = {}
    for bid, name, label, pattern, group, tier in BADGES:
        re.compile(pattern)  # validate
        img = make_badge(label, group, tier)
        img.save(os.path.join(ASSETS, bid + ".png"))
        # Embed a palette-quantised copy as a data URI so badges.json is
        # self-contained (no separate image hosting needed).
        buf = io.BytesIO()
        img.quantize(colors=128, method=Image.FASTOCTREE).save(buf, "PNG", optimize=True)
        data_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        images[bid] = img
        filters.append({
            "type": "filter",
            "id": bid,
            "name": name,
            "pattern": pattern,
            "tagColor": "#00000000",
            "borderColor": "#00000000",
            "textColor": "#00000000",
            "tagStyle": "filled and bordered",
            "imageURL": data_uri,
            "isEnabled": True,
            "groupId": group,
        })
        print(bid, img.size)

    pack = {
        "groups": [
            {"id": gid, "name": gname, "color": "#00000000",
             "borderColor": color, "isExpanded": True}
            for gid, gname, color in GROUPS
        ],
        "filters": filters,
    }
    with open(os.path.join(ROOT, "badges.json"), "w", encoding="utf-8") as f:
        json.dump(pack, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # preview sheet: light top half, dark bottom half
    rows, gap, margin = [], 14, 28
    max_w = 1500
    row, x = [], margin
    for bid, *_ in BADGES:
        iw = images[bid].width
        if x + iw > max_w - margin and row:
            rows.append(row)
            row, x = [], margin
        row.append(bid)
        x += iw + gap
    if row:
        rows.append(row)
    sheet_h = margin * 2 + len(rows) * (H + gap) - gap
    sheet = Image.new("RGB", (max_w, sheet_h), (244, 245, 248))
    ImageDraw.Draw(sheet).rectangle([0, sheet_h // 2, max_w, sheet_h], fill=(24, 26, 32))
    y = margin
    for row in rows:
        x = margin
        for bid in row:
            sheet.paste(images[bid], (x, y), images[bid])
            x += images[bid].width + gap
        y += H + gap
    sheet.save(os.path.join(ROOT, "preview.png"))
    print("badges:", len(filters), "preview:", sheet.size)


if __name__ == "__main__":
    main()
