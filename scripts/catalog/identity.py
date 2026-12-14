"""Build the interim lettering and social cards from the original MKDL artwork."""
import re
from io import BytesIO
from xml.etree import ElementTree

from PIL import Image, ImageDraw, ImageFont
from resvg_py import svg_to_bytes


def initials(source):
    # The brand asset stores one path per line, with closed contours per glyph.
    svg = ElementTree.parse(source)
    groups = {g.get("id"): g for g in svg.iter() if g.get("id")}

    def parts(name):
        return re.findall("M[^Z]+Z", groups[name][0].attrib["d"])

    top, bottom = parts("MYSTHRALA-KUROGANE-"), parts("DEFENSE-LAB-")
    letters = [
        ("M", top[0], 24.3, -107.1),
        ("K", top[12], -193, -107.2),
        ("D", bottom[0] + bottom[1], -326.6, -154.1),
        ("L", bottom[8], -485.9, -154.1),
    ]
    outlines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 175 57" width="175" height="57">',
                "  <title>MKDL</title>",
                '  <g fill="#a085bd" transform="translate(-7.3 -32.9) scale(.74)">']
    for ray in groups["_-Group-"]:
        outlines.append(f'    <path d="{ray.get("d")}"/>')
    outlines += ['  </g>', '  <g fill="#2c2e35" fill-rule="evenodd" transform="translate(6 0)">']
    for name, outline, x, y in letters:
        outlines.append(f'    <path id="{name}" transform="translate({x} {y})" d="{outline}"/>')
    return "\n".join(outlines + ["  </g>", "</svg>", ""])


def render_identity(assets, cards, lang):
    mark = initials(assets / "mkdl-logo.svg")
    logo = Image.open(BytesIO(svg_to_bytes(svg_string=mark, width=238))).convert("RGBA")
    yield "mkdl-siglas.svg", mark.encode()
    font = assets / "fonts" / "Barlow-SemiBold.ttf"
    title = ImageFont.truetype(str(font), 76)
    label = ImageFont.truetype(str(font), 34)
    for name, (subject, lines) in cards.items():
        image = Image.new("RGB", (1200, 630), "#f9f6ef")
        image.paste(logo, (65, 52), logo)
        draw = ImageDraw.Draw(image)
        draw.text((1130, 93), "Elgoibar · Gipuzkoa", fill="#392d47", font=label, anchor="rm")
        draw.line((70, 165, 1130, 165), "#cfc6ba", 2)
        draw.text((70, 211), subject, font=label, fill="#994728", anchor="lt")
        if len(lines) > 2 or any(draw.textlength(line, font=title) > 1060 for line in lines):
            raise ValueError(f"Social image text does not fit: {name}")
        for i, line in enumerate(lines):
            draw.text((67, 287 + 88*i), line, font=title, fill="#222129", anchor="lt")
        draw.rectangle((0, 520, 1200, 630), fill="#392d47")
        draw.text((70, 573), "Industria-zibersegurtasuna" if lang == "eu" else
                  "Ciberseguridad industrial", font=label, fill="white", anchor="lm")
        draw.text((1130, 573), "mkdl.eus" if lang == "eu" else "mkdl.jp",
                  font=label, fill="#eadbf9", anchor="rm")
        out = BytesIO()
        image.save(out, format="PNG")
        yield f"mkdl-{name}.png", out.getvalue()
