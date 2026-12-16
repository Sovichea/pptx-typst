"""Cell paint inheritance for editable DrawingML tables."""
from lxml import etree

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
KHMER_COVERAGE = r"[\p{Khmer}]"

# The common built-in Medium Style 2 family can be referenced even when the
# package omits the style definition. Unknown built-ins are not substituted.
_MEDIUM_2 = dict(zip((
    "{073A0DAA-6AF3-43AB-8588-CEC1D06C72B9}",
    "{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}",
    "{21E4AEA4-8DFA-4A89-87EB-49C32662AFE0}",
    "{F5AB1C69-6EDB-4FF4-983F-18BD219EF322}",
    "{00A15C55-8517-42AA-B614-E9B94910E393}",
    "{7DF18680-E054-41AD-8BC1-D1AEF772440D}",
    "{93296810-A885-4BE3-A3E7-6D5BEEA58F35}",
), ("dk1", *(f"accent{i}" for i in range(1, 7)))))


def table_style_definition(properties, styles):
    """Find the per-table override, explicit ID or package default."""
    inline = properties.find(A + "tableStyle")
    if inline is not None:
        return inline, None
    identifier = properties.findtext(A + "tableStyleId") or ""
    if styles is not None:
        identifier = identifier or styles.get("def", "")
        for style in styles.findall(A + "tblStyle"):
            if style.get("styleId", "").upper() == identifier.upper():
                return style, None
    return None, _MEDIUM_2.get(identifier.upper())


def table_style_parts(properties, row, col, rows, cols):
    """Low-to-high precedence per Microsoft MS-OI29500 §2.1.1265."""
    def on(key):
        return properties.get(key) in {"1", "true", "on"}

    first_row, last_row = on("firstRow"), on("lastRow")
    first_col, last_col = on("firstCol"), on("lastCol")
    top, bottom = first_row and row == 0, last_row and row == rows - 1
    left, right = first_col and col == 0, last_col and col == cols - 1
    parts = ["wholeTbl"]
    if on("bandRow") and not (top or bottom):
        parts.append("band1H" if (row - first_row) % 2 == 0 else "band2H")
    if on("bandCol") and not (left or right):
        parts.append("band1V" if (col - first_col) % 2 == 0 else "band2V")
    for applies, name in (
        (right, "lastCol"), (left, "firstCol"),
        (bottom, "lastRow"), (bottom and right, "seCell"), (bottom and left, "swCell"),
        (top, "firstRow"), (top and right, "neCell"), (top and left, "nwCell"),
    ):
        if applies:
            parts.append(name)
    return parts


def table_border_role(part, side, row, col, rows, cols, rowspan=1, colspan=1):
    """Select an outer or interior edge within the current conditional region."""
    top, bottom = 0, rows - 1
    left, right = 0, cols - 1
    if part in ("firstRow", "nwCell", "neCell"):
        bottom = top
    elif part in ("lastRow", "swCell", "seCell"):
        top = bottom
    elif part in ("band1H", "band2H"):
        top = bottom = row
    if part in ("firstCol", "nwCell", "swCell"):
        right = left
    elif part in ("lastCol", "neCell", "seCell"):
        left = right
    elif part in ("band1V", "band2V"):
        left = right = col
    is_outer = {
        "left": col <= left, "right": col + colspan - 1 >= right,
        "top": row <= top, "bottom": row + rowspan - 1 >= bottom,
    }[side]
    if is_outer:
        return side
    return "insideV" if side in ("left", "right") else "insideH"


def scheme_color(role, tint=None):
    node = etree.Element(A + "schemeClr", val=role)
    if tint is not None:
        etree.SubElement(node, A + "tint", val=str(tint))
    return node


def cell_paint(direct, style, accent, parts, resolve_fill_ref=None):
    """Return the effective supported cell fill and inherited text color."""
    fill = None
    text_color = None
    if accent:
        emphasized = any(p in parts for p in ("firstRow", "lastRow", "firstCol", "lastCol"))
        # Medium 2 defines a tint only for band1H and band1V. An applied
        # band2 section has no fill to override a band1 from the other axis.
        banded = any(part in ("band1H", "band1V") for part in parts)
        fill = scheme_color(accent, None if emphasized else 40000 if banded else 20000)
        text_color = scheme_color("lt1" if emphasized else "dk1")
    if style is not None:
        for name in parts:
            part = style.find(A + name)
            if part is None:
                continue
            formatting=part.find(A + "tcStyle")
            if formatting is not None:
                part_fill=formatting.find(A + "fill")
                part_ref=formatting.find(A + "fillRef")
                if part_fill is not None:
                    fill=fill_color(part_fill)
                elif part_ref is not None and resolve_fill_ref is not None:
                    fill=resolve_fill_ref(part_ref)
            color = part.find(A + "tcTxStyle")
            if color is not None:
                inherited = next((c for c in color if etree.QName(c).localname in
                                  {"srgbClr", "schemeClr", "sysClr", "prstClr"}), None)
                if inherited is not None:
                    text_color = inherited
    # The literal value None is "no supported style value"; False is noFill.
    override = fill_color(direct)
    return (override if override is not None else fill), text_color


def fill_color(parent):
    if parent.find(A + "noFill") is not None:
        return False
    solid = parent.find(A + "solidFill")
    return solid[0] if solid is not None and len(solid) else None


def srgb_tint(channel, retained):
    """DrawingML tint blends toward white in linear scRGB."""
    s = channel / 255
    linear = s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    result = 1 - (1 - linear) * min(1, max(0, retained))
    s = 12.92 * result if result <= 0.0031308 else 1.055 * result ** (1 / 2.4) - 0.055
    return round(s * 255)


# These metrically compatible families are available in common Linux Office
# setups. Always prefer the requested face if the system has it.
_TABLE_FONT_ALIASES = {
    "calibri": "Carlito",
    "arial": "Liberation Sans",
    "times new roman": "Liberation Serif",
}


def table_font_families(requested):
    """Keep Office's original family first, then local preview-only fallbacks."""
    return tuple(dict.fromkeys(
        font for font in (requested, _TABLE_FONT_ALIASES.get(requested.casefold()), "Libertinus Serif")
        if font
    ))
