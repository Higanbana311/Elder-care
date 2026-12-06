"""drawkit — vẽ diagram kiểu draw.io / MySQL Workbench (giống mẫu SWP391) ra SVG rồi PNG.

Dùng:
    import sys; sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
    from drawkit import Canvas
    c = Canvas(1200, 700)
    g = c.actor(40, 200, "Người thân")
    u = c.usecase(300, 120, "Xem cảnh báo")          # (cx, cy) là TÂM
    c.link(g, u)                                        # mũi tên liền, đầu "classic"
    c.link(u2, u, dashed=True, label="<<extends>>")
    c.save("D:/.../diagrams/uc_family.png")             # ghi .svg + .png (scale 2)

Quy ước toạ độ: actor/usecase/ellipse dùng TÂM; rect/boundary/package/class/table/screen dùng GÓC TRÊN-TRÁI.
Mọi node trả về đối tượng Node có .x .y .w .h .cx .cy, .left()/.right()/.top()/.bottom(dx/dy),
và c.link(a, b, ...) tự cắt đường ở biên hình (rect hoặc ellipse). Muốn đường gấp khúc thì
truyền via=[(x,y),...] hoặc tự gọi c.path([...]).

save() còn ghi thêm file .drawio (mở bằng draw.io / app.diagrams.net để sửa tay): mỗi hàm vẽ
ghi kèm một hình draw.io thật (umlActor, ellipse, folder, class, bảng, lifeline...), đường nối
tự gắn vào hình nếu đầu mút nằm trên biên hình. SVG mà script gọi tự append vào back/items/front
(không qua hàm của Canvas) được chuyển thô: rect có viền -> hình chữ nhật, path M/L/H/V -> đường.
"""
import math, os, re, subprocess, html, tempfile
from functools import wraps
from xml.sax.saxutils import quoteattr

FONT = "Helvetica, Arial, sans-serif"
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"


def esc(s):
    return html.escape(str(s), quote=True)


def text_w(s, size=12):
    """Ước lượng bề rộng chữ (Arial)."""
    w = 0
    for ch in str(s):
        if ch in "il.,:;|!'ịíìỉĩ": w += 0.28
        elif ch in "mwMWƯ": w += 0.85
        elif ch.isupper(): w += 0.68
        elif ch == " ": w += 0.28
        else: w += 0.55
    return w * size


def wrap(s, maxw, size=12):
    lines = []
    for para in str(s).split("\n"):
        cur = ""
        for word in para.split(" "):
            t = (cur + " " + word).strip()
            if cur and text_w(t, size) > maxw:
                lines.append(cur); cur = word
            else:
                cur = t
        lines.append(cur)
    return lines


class Node:
    def __init__(self, x, y, w, h, shape="rect"):
        self.x, self.y, self.w, self.h, self.shape = x, y, w, h, shape
        self.mid = None  # id ô draw.io

    cx = property(lambda s: s.x + s.w / 2)
    cy = property(lambda s: s.y + s.h / 2)
    def left(self, dy=0): return (self.x, self.cy + dy)
    def right(self, dy=0): return (self.x + self.w, self.cy + dy)
    def top(self, dx=0): return (self.cx + dx, self.y)
    def bottom(self, dx=0): return (self.cx + dx, self.y + self.h)

    def edge_toward(self, px, py):
        """Điểm trên biên hình theo hướng từ tâm tới (px,py)."""
        dx, dy = px - self.cx, py - self.cy
        if dx == 0 and dy == 0: return (self.cx, self.cy)
        if self.shape == "ellipse":
            a, b = self.w / 2, self.h / 2
            t = 1 / math.sqrt((dx / a) ** 2 + (dy / b) ** 2)
        else:
            tx = (self.w / 2) / abs(dx) if dx else 1e9
            ty = (self.h / 2) / abs(dy) if dy else 1e9
            t = min(tx, ty)
        return (self.cx + dx * t, self.cy + dy * t)


MARKERS = """
<marker id="classic" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,1 L11,6 L1,11 L4,6 Z" fill="#000" stroke="#000" stroke-width="1"/></marker>
<marker id="block" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,1 L11,6 L1,11 Z" fill="#000" stroke="#000"/></marker>
<marker id="open" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,1 L11,6 L1,11" fill="none" stroke="#000" stroke-width="1"/></marker>
<marker id="triangle" viewBox="0 0 16 16" refX="15" refY="8" markerWidth="15" markerHeight="15" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,1 L15,8 L1,15 Z" fill="#fff" stroke="#000" stroke-width="1"/></marker>
<marker id="diamond" viewBox="0 0 20 12" refX="19" refY="6" markerWidth="18" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,6 L10,1 L19,6 L10,11 Z" fill="#fff" stroke="#000" stroke-width="1"/></marker>
<marker id="diamondFill" viewBox="0 0 20 12" refX="19" refY="6" markerWidth="18" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1,6 L10,1 L19,6 L10,11 Z" fill="#000" stroke="#000" stroke-width="1"/></marker>
<marker id="erOne" viewBox="0 0 20 20" refX="19" refY="10" markerWidth="20" markerHeight="20" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M9,4 L9,16 M13,4 L13,16 M0,10 L19,10" fill="none" stroke="#000" stroke-width="1"/></marker>
<marker id="erMany" viewBox="0 0 20 20" refX="19" refY="10" markerWidth="20" markerHeight="20" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M7,4 L7,16 M7,10 L19,3 M7,10 L19,17 M0,10 L19,10" fill="none" stroke="#000" stroke-width="1"/></marker>
<marker id="erZeroMany" viewBox="0 0 24 20" refX="23" refY="10" markerWidth="24" markerHeight="20" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><circle cx="6" cy="10" r="4" fill="#fff" stroke="#000"/><path d="M10,10 L23,3 M10,10 L23,17 M10,10 L23,10" fill="none" stroke="#000" stroke-width="1"/></marker>
<filter id="shadow" x="-10%" y="-10%" width="130%" height="140%"><feDropShadow dx="3" dy="3" stdDeviation="1.5" flood-color="#000" flood-opacity="0.18"/></filter>
<linearGradient id="wbHead" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9cc3e5"/><stop offset="1" stop-color="#6fa6d6"/></linearGradient>
"""


def _hl(s):
    """Nhãn html draw.io: escape + xuống dòng -> <br>."""
    return esc(s).replace("\n", "<br>")


# đầu mũi tên SVG -> (kiểu draw.io, tô đặc)
ARROWS = {"classic": ("classic", 1), "block": ("block", 1), "open": ("open", 0), "triangle": ("block", 0),
          "diamond": ("diamondThin", 0), "diamondFill": ("diamondThin", 1), "erOne": ("ERmandOne", 0),
          "erMany": ("ERmany", 0), "erZeroMany": ("ERzeroToMany", 0), "erZeroOne": ("ERzeroToOne", 0)}


def _prim(fn):
    """Bọc hàm vẽ: lời gọi ngoài cùng (self._d == 1) mới ghi ô draw.io; chuỗi SVG nó sinh ra
    được đánh dấu 'của Canvas' để lúc save không chuyển thô lần nữa."""
    @wraps(fn)
    def w(self, *a, **k):
        self._d += 1
        top = self._d == 1
        before = {id(s) for L in (self.back, self.items, self.front) for s in L} if top else None
        try:
            return fn(self, *a, **k)
        finally:
            if top:
                for L in (self.back, self.items, self.front):
                    for s in L:
                        if id(s) not in before:
                            self._own.add(id(s)); self._keep.append(s)
            self._d -= 1
    return w


class Canvas:
    def __init__(self, w, h, font_size=12):
        self.w, self.h, self.fs = w, h, font_size
        self.back, self.items, self.front = [], [], []
        self._d, self._own, self._keep = 0, set(), []
        self.mx = {"back": [], "edge": [], "items": [], "front": []}  # lớp -> list ô (dict)
        self._n = 1

    # ---------- draw.io ----------
    def _lk(self, layer, default="items"):
        if layer is self.back: return "back"
        if layer is self.front: return "front"
        return default

    def _v(self, lk, x, y, w, h, style, value="", node=None, attach=True, parent="1", children=()):
        """Ghi 1 ô hình. node: Node để gắn .mid; attach: cho phép đường nối tự gắn vào."""
        self._n += 1
        c = dict(kind="v", id=f"n{self._n}", x=x, y=y, w=w, h=h, style=style, value=value, parent=parent,
                 attach=attach, children=list(children))
        if node is not None:
            node.mid = c["id"]
            c["abox"] = (node.x, node.y, node.w, node.h, node.shape)
        else:
            c["abox"] = (x, y, w, h, "ellipse" if style.startswith("ellipse") else "rect")
        self.mx[lk].append(c)
        return c

    def _e(self, lk, pts, style, value="", src=None, tgt=None, label_at=None, attach=False):
        self._n += 1
        c = dict(kind="e", id=f"n{self._n}", pts=[tuple(p) for p in pts], style=style, value=value,
                 src=src, tgt=tgt, label_at=label_at, attach=attach)
        self.mx[lk].append(c)
        return c

    def _text_cell(self, x, y, s, size, anchor="middle", bold=False, italic=False, underline=False,
                   color="#000", lk="items"):
        w = max(text_w(ln, size) for ln in str(s).split("\n")) + 6
        n = len(str(s).split("\n"))
        h = size * 1.3 * n + 4
        cy = y - size * 0.35
        x0 = {"start": x, "end": x - w}.get(anchor, x - w / 2)
        al = {"start": "left", "end": "right"}.get(anchor, "center")
        fsy = (1 if bold else 0) | (2 if italic else 0) | (4 if underline else 0)
        self._v(lk, x0, cy - size * 0.65 - 2, w, h,
                f"text;html=1;align={al};verticalAlign=top;spacing=0;whiteSpace=nowrap;fontFamily=Helvetica;"
                f"fontSize={size};fontStyle={fsy};fontColor={color};"
                + ("labelBackgroundColor=#ffffff;" if lk == "front" else ""), _hl(s), attach=False)

    # ---------- text ----------
    @_prim
    def text(self, x, y, s, size=None, anchor="middle", bold=False, italic=False, underline=False, color="#000", layer=None):
        size = size or self.fs
        st = ' font-weight="bold"' if bold else ""
        st += ' font-style="italic"' if italic else ""
        st += ' text-decoration="underline"' if underline else ""
        (layer if layer is not None else self.items).append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" fill="{color}"{st}>{esc(s)}</text>')
        if self._d == 1:
            self._text_cell(x, y, s, size, anchor, bold, italic, underline, color, self._lk(layer))

    @_prim
    def mtext(self, cx, cy, s, maxw, size=None, bold=False, anchor="middle", layer=None):
        """Chữ nhiều dòng căn giữa theo chiều dọc quanh cy."""
        size = size or self.fs
        lines = wrap(s, maxw, size)
        lh = size * 1.25
        y0 = cy - (len(lines) - 1) * lh / 2 + size * 0.35
        for i, ln in enumerate(lines):
            self.text(cx, y0 + i * lh, ln, size, anchor, bold, layer=layer)
        if self._d == 1:
            self._text_cell(cx, y0, "\n".join(lines), size, anchor, bold, lk=self._lk(layer))
        return len(lines)

    # ---------- basic shapes ----------
    @staticmethod
    def _st(fill="#fff", stroke="#000", size=12, bold=False, dashed=False, sw=1, shadow=False, dash="6 4"):
        return (f"html=1;whiteSpace=wrap;fontFamily=Helvetica;fontSize={size};fontStyle={1 if bold else 0};"
                f"fillColor={'none' if fill == 'none' else fill};strokeColor={stroke};strokeWidth={sw};"
                + (f"dashed=1;dashPattern={dash};" if dashed else "") + ("shadow=1;" if shadow else ""))

    @_prim
    def rect(self, x, y, w, h, label="", rounded=False, fill="#fff", stroke="#000", dashed=False, bold=False,
             size=None, shadow=False, sw=1, layer=None, label_top=False):
        r = ' rx="8"' if rounded else ""
        d = ' stroke-dasharray="6 4"' if dashed else ""
        f = ' filter="url(#shadow)"' if shadow else ""
        L = layer if layer is not None else self.items
        L.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{r} fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}{f}/>')
        if label:
            if label_top:
                self.text(x + w / 2, y + 17, label, size, bold=bold, layer=L)
            else:
                self.mtext(x + w / 2, y + h / 2, label, w - 10, size, bold, layer=L)
        n = Node(x, y, w, h)
        if self._d == 1:
            st = ("rounded=1;absoluteArcSize=1;arcSize=16;" if rounded else "rounded=0;") + \
                self._st(fill, stroke, size or self.fs, bold, dashed, sw, shadow) + \
                ("verticalAlign=top;spacingTop=4;" if label_top else "")
            self._v(self._lk(layer), x, y, w, h, st, _hl(label), n)
        return n

    @_prim
    def ellipse(self, cx, cy, w, h, label="", fill="#fff", size=None, layer=None):
        L = layer if layer is not None else self.items
        L.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{w/2}" ry="{h/2}" fill="{fill}" stroke="#000" stroke-width="1"/>')
        if label: self.mtext(cx, cy, label, w * 0.78, size, layer=L)
        n = Node(cx - w / 2, cy - h / 2, w, h, "ellipse")
        if self._d <= 2:  # cả khi gọi từ usecase()/screen()
            self._v(self._lk(layer), n.x, n.y, w, h, "ellipse;" + self._st(fill, size=size or self.fs), _hl(label), n)
        return n

    # ---------- use case ----------
    @_prim
    def usecase(self, cx, cy, label, w=None, h=None, size=None):
        size = size or self.fs
        if w is None:
            w = max(120, min(170, text_w(label, size) * 0.62 + 50))
        n = len(wrap(label, w * 0.78, size))
        if h is None: h = max(60, n * size * 1.3 + 26)
        return self.ellipse(cx, cy, w, h, label, size=size)

    @_prim
    def actor(self, cx, cy, label, size=None):
        """Người que kiểu draw.io: đầu tròn, cao ~60. (cx, cy) = tâm thân người; nhãn bên dưới."""
        s = self.items
        top = cy - 30
        s.append(f'<circle cx="{cx}" cy="{top+8}" r="8" fill="#fff" stroke="#000"/>')
        s.append(f'<path d="M{cx},{top+16} L{cx},{top+40} M{cx-14},{top+24} L{cx+14},{top+24} '
                 f'M{cx},{top+40} L{cx-12},{top+58} M{cx},{top+40} L{cx+12},{top+58}" fill="none" stroke="#000"/>')
        self.text(cx, top + 74, label, size)
        n = Node(cx - 15, top, 30, 60)
        if self._d == 1:
            self._v("items", n.x, n.y, 30, 60, "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;"
                    + self._st(size=size or self.fs) + "whiteSpace=nowrap;", _hl(label), n)
        return n

    @_prim
    def boundary(self, x, y, w, h, title=""):
        """Khung hệ thống (system boundary) — vẽ ở lớp nền."""
        self.back.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#000" stroke-width="1"/>')
        if title: self.text(x + w / 2, y + 18, title, bold=True, layer=self.back)
        self._v("back", x, y, w, h, "rounded=0;verticalAlign=top;spacingTop=4;" + self._st(size=self.fs, bold=True),
                _hl(title), attach=False)
        return Node(x, y, w, h)

    # ---------- package ----------
    @_prim
    def package(self, x, y, w, h, name, tab_w=80, tab_h=20, size=None):
        s = self.items
        s.append(f'<rect x="{x}" y="{y}" width="{tab_w}" height="{tab_h}" fill="#fff" stroke="#000"/>')
        s.append(f'<rect x="{x}" y="{y+tab_h}" width="{w}" height="{h-tab_h}" fill="#fff" stroke="#000"/>')
        self.mtext(x + w / 2, y + tab_h + (h - tab_h) / 2, name, w - 10, size or 14)
        n = Node(x, y + tab_h, w, h - tab_h)
        self._v("items", x, y, w, h, f"shape=folder;tabWidth={tab_w};tabHeight={tab_h};tabPosition=left;"
                f"spacingTop={tab_h};" + self._st(size=size or 14), _hl(name), n)
        return n

    # ---------- UML class ----------
    @_prim
    def uclass(self, x, y, name, attrs=(), methods=(), w=None, size=11, stereotype=None):
        lh = size + 6
        if w is None:
            w = max([text_w(name, size + 1) + 30] + [text_w(a, size) + 16 for a in list(attrs) + list(methods)] + [120])
        head = 28 + (14 if stereotype else 0)
        ha = max(10, len(attrs) * lh + 6)
        hm = max(10, len(methods) * lh + 6)
        H = head + ha + hm
        s = self.items
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{H}" fill="#fff" stroke="#000" filter="url(#shadow)"/>')
        s.append(f'<path d="M{x},{y+head} H{x+w} M{x},{y+head+ha} H{x+w}" stroke="#000" fill="none"/>')
        if stereotype:
            self.text(x + w / 2, y + 14, f"«{stereotype}»", size - 1, italic=True)
            self.text(x + w / 2, y + 30, name, size + 1, bold=True)
        else:
            self.text(x + w / 2, y + 19, name, size + 1, bold=True)
        for i, a in enumerate(attrs):
            self.text(x + 6, y + head + 4 + (i + 1) * lh - 5, a, size, "start")
        for i, m in enumerate(methods):
            self.text(x + 6, y + head + ha + 4 + (i + 1) * lh - 5, m, size, "start")
        n = Node(x, y, w, H)
        row = ("text;strokeColor=none;fillColor=none;align=left;verticalAlign=top;spacingLeft=4;spacingRight=4;"
               f"rotatable=0;whiteSpace=wrap;html=1;fontFamily=Helvetica;fontSize={size};")
        kids = [(0, head, w, ha - 4, row, "<br>".join(map(esc, attrs))),
                (0, head + ha - 4, w, 8, "line;strokeWidth=1;fillColor=none;align=left;verticalAlign=middle;"
                 "spacingTop=-1;spacingLeft=3;spacingRight=3;rotatable=0;labelPosition=right;points=[];"
                 "portConstraint=eastwest;strokeColor=inherit;", ""),
                (0, head + ha + 4, w, hm - 4, row, "<br>".join(map(esc, methods)))]
        val = (f"<i>«{esc(stereotype)}»</i><br><b>{esc(name)}</b>" if stereotype else f"<b>{esc(name)}</b>")
        self._v("items", x, y, w, H, f"swimlane;fontStyle=0;align=center;verticalAlign=top;childLayout=stackLayout;"
                f"horizontal=1;startSize={head};horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;"
                f"collapsible=1;marginBottom=0;html=1;shadow=1;fillColor=#ffffff;fontFamily=Helvetica;"
                f"fontSize={size + 1};", val, n, children=kids)
        return n

    # ---------- ERD table (MySQL Workbench) ----------
    @_prim
    def table(self, x, y, name, fields, w=None, size=11, gray=False):
        """fields: list (kind, text). kind: 'pk' (chìa vàng), 'fk' (thoi đỏ), 'nn' (thoi xanh đặc),
        'col' (thoi rỗng), 'fknull' (thoi đỏ rỗng). gray=True: đầu xám (cần defs wbHeadGray)."""
        rh = 21
        if w is None:
            w = max([text_w(name, size + 1) + 60] + [text_w(t, size) + 36 for _, t in fields] + [150])
        H = 26 + len(fields) * rh + 6
        s = self.items
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{H}" rx="4" fill="#fff" stroke="#8c8c8c" filter="url(#shadow)"/>')
        s.append(f'<path d="M{x},{y+26} V{y+4} Q{x},{y} {x+4},{y} H{x+w-4} Q{x+w},{y} {x+w},{y+4} V{y+26} Z" '
                 f'fill="url(#{"wbHeadGray" if gray else "wbHead"})" stroke="#8c8c8c"/>')
        # icon bảng
        ix, iy = x + 7, y + 6
        s.append(f'<rect x="{ix}" y="{iy}" width="14" height="13" fill="#fff" stroke="#2b5797"/>'
                 f'<rect x="{ix}" y="{iy}" width="14" height="4" fill="#2b5797"/>'
                 f'<path d="M{ix},{iy+8} H{ix+14} M{ix+5},{iy+4} V{iy+13} M{ix+10},{iy+4} V{iy+13}" stroke="#2b5797"/>')
        self.text(x + 27, y + 18, name, size + 1, "start", bold=True)
        s.append(f'<path d="M{x+w-17},{y+10} L{x+w-7},{y+10} L{x+w-12},{y+17} Z" fill="#3c3c3c"/>')
        for i, (k, t) in enumerate(fields):
            ry = y + 26 + i * rh + rh / 2 + 3
            ix = x + 12
            if k == "pk":
                s.append(f'<circle cx="{ix}" cy="{ry-4}" r="4" fill="#f5c400" stroke="#9a7b00"/>'
                         f'<rect x="{ix-1.5}" y="{ry-1}" width="3" height="8" fill="#f5c400" stroke="#9a7b00" stroke-width="0.6"/>')
            else:
                fill, stroke = {"fk": ("#e05050", "#a02020"), "nn": ("#4cc7d2", "#1c8a94"),
                                "fknull": ("#fff", "#c03030")}.get(k, ("#fff", "#55a0a8"))
                s.append(f'<path d="M{ix},{ry-6} L{ix+5},{ry} L{ix},{ry+6} L{ix-5},{ry} Z" fill="{fill}" stroke="{stroke}"/>')
            self.text(x + 24, ry + 4, t, size, "start")
        n = Node(x, y, w, H)
        icon = {"pk": "🔑", "fk": '<font color="#e05050">◆</font>', "nn": '<font color="#1c8a94">◆</font>',
                "fknull": '<font color="#c03030">◇</font>'}
        kids = [(0, 26 + i * rh, w, rh, "text;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;"
                 f"spacingLeft=6;overflow=hidden;rotatable=0;html=1;fontFamily=Helvetica;fontSize={size};",
                 icon.get(k, '<font color="#55a0a8">◇</font>') + " " + esc(t)) for i, (k, t) in enumerate(fields)]
        head = "fillColor=#e3e3e3;gradientColor=#c4c4c4;" if gray else "fillColor=#9cc3e5;gradientColor=#6fa6d6;"
        self._v("items", x, y, w, H, "swimlane;fontStyle=1;align=left;spacingLeft=8;childLayout=stackLayout;"
                "horizontal=1;startSize=26;horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;"
                "collapsible=1;marginBottom=6;rounded=1;arcSize=4;html=1;shadow=1;strokeColor=#8c8c8c;"
                f"swimlaneFillColor=#ffffff;fontFamily=Helvetica;fontSize={size + 1};" + head, esc(name), n,
                children=kids)
        return n

    # ---------- screen-flow ----------
    @_prim
    def screen(self, x, y, label, w=None, h=40, popup=False, fill="#fff", size=None):
        size = size or 14
        if w is None: w = max(100, text_w(label, size) + 24)
        if popup:
            return self.ellipse(x + w / 2, y + h / 2, w, h, label, fill=fill, size=size)
        n = self.rect(x, y, w, h, label, fill=fill, size=size)
        self._v("items", x, y, w, h, "rounded=0;" + self._st(fill, size=size), _hl(label), n)
        return n

    # ---------- sequence ----------
    @_prim
    def lifeline(self, cx, top, name, bottom, actor=False, w=None, size=12):
        if actor:
            n = self.actor(cx, top + 30, "", size)
            self.text(cx, top + 76, name, size, bold=True)
            y0 = top + 84
            self._v("back", cx - 15, top, 30, bottom - top, "shape=umlLifeline;participant=umlActor;size=60;"
                    "perimeter=lifelinePerimeter;container=0;collapsible=0;dashPattern=4 4;" + self._st(size=size),
                    "", attach=False)
            self._text_cell(cx, top + 76, name, size, bold=True, lk="back")
        else:
            w = w or max(110, text_w(name, size) + 30)
            self.rect(cx - w / 2, top, w, 46, "", shadow=True)
            self.text(cx, top + 21, name, size, bold=True)
            y0 = top + 46
            self._v("back", cx - w / 2, top, w, bottom - top, "shape=umlLifeline;size=46;verticalAlign=top;"
                    "spacingTop=12;perimeter=lifelinePerimeter;container=0;collapsible=0;dashPattern=4 4;"
                    + self._st(size=size, bold=True, shadow=True), _hl(name), attach=False)
        self.back.append(f'<path d="M{cx},{y0} V{bottom}" stroke="#000" stroke-dasharray="4 4" fill="none"/>')
        return cx

    @_prim
    def activation(self, cx, y1, y2, dx=0):
        self.front.append(f'<rect x="{cx-5+dx}" y="{y1}" width="10" height="{y2-y1}" fill="#fff" stroke="#000"/>')
        self._v("front", cx - 5 + dx, y1, 10, y2 - y1, "rounded=0;" + self._st(), attach=False)

    def _msg_style(self, ret, size):
        return (f"edgeStyle=none;html=1;rounded=0;fontFamily=Helvetica;fontSize={size};labelBackgroundColor=#ffffff;"
                + ("dashed=1;dashPattern=6 4;endArrow=open;endFill=0;" if ret else "endArrow=block;endFill=1;"))

    @_prim
    def msg(self, x1, x2, y, label, ret=False, size=12, label_side="above"):
        """Thông điệp giữa 2 lifeline. ret=True: nét đứt, đầu mở."""
        d = ' stroke-dasharray="6 4"' if ret else ""
        m = "open" if ret else "block"
        self.front.append(f'<path d="M{x1},{y} H{x2}" stroke="#000" fill="none"{d} marker-end="url(#{m})"/>')
        ly = y - 6 if label_side == "above" else y + 15
        self.text((x1 + x2) / 2, ly, label, size, layer=self.front)
        self._e("front", [(x1, y), (x2, y)], self._msg_style(ret, size), _hl(label),
                label_at=((x1 + x2) / 2, ly - size * 0.35))

    @_prim
    def self_msg(self, x, y, label, h=22, size=12, ret=False):
        d = ' stroke-dasharray="6 4"' if ret else ""
        self.front.append(f'<path d="M{x},{y} H{x+28} V{y+h} H{x+6}" stroke="#000" fill="none"{d} marker-end="url(#{"open" if ret else "block"})"/>')
        self.text(x + 34, y + h / 2 + 4, label, size, "start", layer=self.front)
        tw = text_w(label, size)
        self._e("front", [(x, y), (x + 28, y), (x + 28, y + h), (x + 6, y + h)], self._msg_style(ret, size),
                _hl(label), label_at=(x + 34 + tw / 2 + 3, y + h / 2 + 4 - size * 0.35))

    @_prim
    def fragment(self, x, y, w, h, kind="alt", guard="", separators=()):
        """Khung alt/opt/loop. separators: list (y, guard) cho các nhánh else."""
        s = self.back
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#000"/>')
        tw = text_w(kind, 12) + 18
        s.append(f'<path d="M{x},{y+20} H{x+tw} L{x+tw+8},{y+12} V{y}" fill="#fff" stroke="#000"/>')
        self.text(x + 6, y + 15, kind, 12, "start", bold=True, layer=s)
        if guard: self.text(x + tw + 14, y + 15, f"[{guard}]", 12, "start", layer=s)
        for sy, g in separators:
            s.append(f'<path d="M{x},{sy} H{x+w}" stroke="#000" stroke-dasharray="6 4"/>')
            self.text(x + 10, sy + 15, f"[{g}]", 12, "start", layer=s)
        self._v("back", x, y, w, h, f"shape=umlFrame;width={tw + 8:.0f};height=20;boundedLbl=1;verticalAlign=top;"
                "align=left;spacingLeft=6;spacingTop=1;" + self._st("none", size=12, bold=True), esc(kind), attach=False)
        if guard: self._text_cell(x + tw + 14, y + 15, f"[{guard}]", 12, "start", lk="back")
        for sy, g in separators:
            self._e("back", [(x, sy), (x + w, sy)], "edgeStyle=none;html=1;endArrow=none;dashed=1;dashPattern=6 4;")
            self._text_cell(x + 10, sy + 15, f"[{g}]", 12, "start", lk="back")

    # ---------- connectors ----------
    @_prim
    def path(self, pts, dashed=False, end="classic", start=None, label=None, label_at=None, size=11, sw=1, dash="6 4",
             _src=None, _tgt=None):
        """pts: [(x,y),...]. end/start: classic|block|open|triangle|diamond|diamondFill|erOne|erMany|erZeroMany|None."""
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        a = f' marker-end="url(#{end})"' if end else ""
        a += f' marker-start="url(#{start})"' if start else ""
        da = f' stroke-dasharray="{dash}"' if dashed else ""
        self.items.insert(0, f'<path d="{d}" fill="none" stroke="#000" stroke-width="{sw}"{da}{a}/>')
        if label:
            if label_at is None:
                # giữa đoạn dài nhất
                best = max(range(len(pts) - 1), key=lambda i: math.dist(pts[i], pts[i + 1]))
                label_at = ((pts[best][0] + pts[best + 1][0]) / 2, (pts[best][1] + pts[best + 1][1]) / 2)
            lx, ly = label_at
            tw = text_w(label, size) + 6
            self.front.append(f'<rect x="{lx-tw/2:.1f}" y="{ly-size*0.75:.1f}" width="{tw:.1f}" height="{size*1.4:.1f}" fill="#fff"/>')
            self.text(lx, ly + size * 0.38, label, size, layer=self.front)
        self._e("edge", pts, edge_style(end, start, dashed, dash, sw, size) +
                ("labelBackgroundColor=#ffffff;" if label else ""), _hl(label or ""), _src, _tgt, label_at, attach=True)

    @_prim
    def link(self, a, b, via=(), dashed=False, end="classic", start=None, label=None, label_at=None, size=11,
             a_pt=None, b_pt=None, dash="6 4"):
        """Nối node a → node b; tự cắt tại biên hình. via: các điểm gấp khúc ở giữa.
        a_pt/b_pt: ép điểm neo cụ thể (vd a.right())."""
        via = list(via)
        first_target = via[0] if via else (b_pt or (b.cx, b.cy))
        last_source = via[-1] if via else (a_pt or (a.cx, a.cy))
        p0 = a_pt or a.edge_toward(*first_target)
        p1 = b_pt or b.edge_toward(*last_source)
        self.path([p0] + via + [p1], dashed, end, start, label, label_at, size, dash=dash,
                  _src=(a, p0), _tgt=(b, p1))

    @_prim
    def note(self, x, y, w, h, s, size=11):
        self.items.append(f'<path d="M{x},{y} H{x+w-12} L{x+w},{y+12} V{y+h} H{x} Z M{x+w-12},{y} V{y+12} H{x+w}" fill="#fff" stroke="#000"/>')
        self.mtext(x + w / 2, y + h / 2, s, w - 12, size)
        n = Node(x, y, w, h)
        self._v("items", x, y, w, h, "shape=note;size=12;" + self._st(size=size), _hl(s), n)
        return n

    # ---------- output ----------
    def _raw_cells(self):
        """SVG do script tự append (không qua hàm Canvas) -> ô draw.io thô."""
        n0 = {k: len(v) for k, v in self.mx.items()}
        for lk, L in (("back", self.back), ("items", self.items), ("front", self.front)):
            for s in L:
                if id(s) in self._own: continue
                for tag, at in re.findall(r"<(rect|path)\b([^>]*?)/?>", re.sub(r"(?s)<defs>.*?</defs>", "", s)):
                    a = dict(re.findall(r'([\w-]+)="([^"]*)"', at))
                    stroke = a.get("stroke", "none")
                    if stroke == "none": continue          # nền trắng sau nhãn
                    dashed = "stroke-dasharray" in a
                    if tag == "rect":
                        if "width" not in a or "%" in a["width"]: continue
                        self._v(lk, float(a["x"]), float(a["y"]), float(a["width"]), float(a["height"]),
                                "rounded=0;" + self._st(a.get("fill", "#fff"), stroke, dashed=dashed,
                                                        dash=a.get("stroke-dasharray", "6 4")))
                        continue
                    d = a.get("d", "")
                    if re.search(r"[^MLHV0-9.,\s-]", d): continue  # chỉ M/L/H/V
                    m1 = re.search(r"url\(#(\w+)\)", a.get("marker-end", ""))
                    m0 = re.search(r"url\(#(\w+)\)", a.get("marker-start", ""))
                    st = edge_style(m1 and m1.group(1), m0 and m0.group(1), dashed,
                                    a.get("stroke-dasharray", "6 4"), float(a.get("stroke-width", 1)), 11)
                    for sub in re.findall(r"M[^M]*", d):
                        pts, x, y = [], 0.0, 0.0
                        for cmd, args in re.findall(r"([MLHV])([^MLHV]*)", sub):
                            v = [float(t) for t in re.findall(r"-?[\d.]+", args)]
                            if cmd in "ML":
                                for i in range(0, len(v) - 1, 2):
                                    x, y = v[i], v[i + 1]; pts.append((x, y))
                            else:
                                for t in v:
                                    if cmd == "H": x = t
                                    else: y = t
                                    pts.append((x, y))
                        if len(pts) >= 2:
                            self._e(lk, pts, st, attach=True)
        # hình thô (khung nền do script tự vẽ) nằm dưới chữ/hình đã ghi cùng lớp
        for k, n in n0.items():
            self.mx[k] = self.mx[k][n:] + self.mx[k][:n]

    def _attach(self, p, cells):
        """Ô hình mà điểm p nằm trên biên (để gắn đầu đường nối)."""
        for c in reversed(cells):
            x, y, w, h, sh = c["abox"]
            if sh == "ellipse":
                if abs(((p[0] - x - w / 2) / (w / 2)) ** 2 + ((p[1] - y - h / 2) / (h / 2)) ** 2 - 1) < 0.06:
                    return c
            elif x - 4 <= p[0] <= x + w + 4 and y - 4 <= p[1] <= y + h + 4 and \
                    min(abs(p[0] - x), abs(p[0] - x - w), abs(p[1] - y), abs(p[1] - y - h)) <= 4:
                return c
        return None

    def drawio(self, name="Page-1"):
        """XML .drawio (không nén) của mọi thứ đã vẽ."""
        self._raw_cells()
        cells = [c for k in ("back", "edge", "items", "front") for c in self.mx[k]]
        verts = [c for c in cells if c["kind"] == "v" and c["attach"]]
        byid = {c["id"]: c for c in verts}
        out, q = [], quoteattr
        for c in cells:
            if c["kind"] == "v":
                out.append(f'<mxCell id="{c["id"]}" value={q(c["value"])} style={q(c["style"])} vertex="1" '
                           f'parent="{c["parent"]}"><mxGeometry x="{c["x"]:.1f}" y="{c["y"]:.1f}" '
                           f'width="{c["w"]:.1f}" height="{c["h"]:.1f}" as="geometry"/></mxCell>')
                for i, (x, y, w, h, st, v) in enumerate(c["children"]):
                    out.append(f'<mxCell id="{c["id"]}c{i}" value={q(v)} style={q(st)} vertex="1" parent="{c["id"]}">'
                               f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell>')
                continue
            pts, st, ends = c["pts"], c["style"], {}
            for key, given, p in (("source", c["src"], pts[0]), ("target", c["tgt"], pts[-1])):
                cell = byid.get(given[0].mid) if given and given[0].mid else None
                if cell is None and c["attach"]: cell = self._attach(p, verts)
                if cell is None: continue
                ends[key] = cell["id"]
                pre = "exit" if key == "source" else "entry"
                st += f'{pre}X={(p[0] - cell["x"]) / cell["w"]:.4f};{pre}Y={(p[1] - cell["y"]) / cell["h"]:.4f};{pre}Perimeter=0;'
            se = "".join(f' {k}="{v}"' for k, v in ends.items())
            geo, lab = "", ""
            if c["value"] and c["label_at"] is not None:
                rel, off = _label_geo(pts, c["label_at"])
                geo = f' x="{rel:.4f}"'
                lab = f'<mxPoint x="{off[0]:.1f}" y="{off[1]:.1f}" as="offset"/>'
            mid = "".join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in pts[1:-1])
            out.append(f'<mxCell id="{c["id"]}" value={q(c["value"])} style={q(st)} edge="1" parent="1"{se}>'
                       f'<mxGeometry relative="1"{geo} as="geometry">'
                       f'<mxPoint x="{pts[0][0]:.1f}" y="{pts[0][1]:.1f}" as="sourcePoint"/>'
                       f'<mxPoint x="{pts[-1][0]:.1f}" y="{pts[-1][1]:.1f}" as="targetPoint"/>'
                       + (f'<Array as="points">{mid}</Array>' if mid else "") + lab + '</mxGeometry></mxCell>')
        return (f'<mxfile host="drawkit"><diagram name={q(name)} id={q(name)}><mxGraphModel grid="1" gridSize="10" '
                f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
                f'pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0"><root><mxCell id="0"/>'
                f'<mxCell id="1" parent="0"/>' + "".join(out) + '</root></mxGraphModel></diagram></mxfile>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">'
                f'<defs>{MARKERS}</defs><rect width="100%" height="100%" fill="#fff"/>'
                + "".join(self.back) + "".join(self.items) + "".join(self.front) + "</svg>")

    def save(self, png_path, scale=2):
        """Ghi file .svg cạnh .png và render PNG bằng Chrome headless."""
        svg_path = os.path.splitext(png_path)[0] + ".svg"
        os.makedirs(os.path.dirname(os.path.abspath(png_path)), exist_ok=True)
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(self.svg())
        with open(os.path.splitext(png_path)[0] + ".drawio", "w", encoding="utf-8") as f:
            f.write(self.drawio(os.path.splitext(os.path.basename(png_path))[0]))
        render(svg_path, png_path, self.w, self.h, scale)
        return png_path


def edge_style(end, start, dashed, dash, sw, size):
    st = f"edgeStyle=none;html=1;rounded=0;fontFamily=Helvetica;fontSize={size};strokeWidth={sw};endSize=10;startSize=10;"
    e, f = ARROWS.get(end, ("none", 0)) if end else ("none", 0)
    st += f"endArrow={e};endFill={f};"
    e, f = ARROWS.get(start, ("none", 0)) if start else ("none", 0)
    st += f"startArrow={e};startFill={f};"
    return st + (f"dashed=1;dashPattern={dash};" if dashed else "")


def _label_geo(pts, lp):
    """Vị trí nhãn đường nối draw.io: x tương đối (-1..1) dọc đường + offset từ điểm chiếu."""
    best, acc, total = None, 0.0, sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) or 1
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        L = math.dist(pts[i], pts[i + 1])
        t = 0 if L == 0 else max(0, min(1, ((lp[0] - ax) * (bx - ax) + (lp[1] - ay) * (by - ay)) / L ** 2))
        px, py = ax + t * (bx - ax), ay + t * (by - ay)
        d = math.dist((px, py), lp)
        if best is None or d < best[0]: best = (d, acc + t * L, px, py)
        acc += L
    _, along, px, py = best
    return 2 * along / total - 1, (lp[0] - px, lp[1] - py)


def render(svg_path, png_path, w, h, scale=2):
    html_doc = (f'<html><head><style>html,body{{margin:0;padding:0;background:#fff;overflow:hidden}}</style></head>'
                f'<body><img src="file:///{os.path.abspath(svg_path).replace(os.sep, "/")}" width="{w}" height="{h}" style="display:block"></body></html>')
    with tempfile.TemporaryDirectory() as td:
        hp = os.path.join(td, "r.html")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(html_doc)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--user-data-dir={os.path.join(td, 'prof')}",
                        f"--window-size={w},{h}", f"--force-device-scale-factor={scale}",
                        f"--screenshot={os.path.abspath(png_path)}", "file:///" + hp.replace(os.sep, "/")],
                       check=True, capture_output=True, timeout=120)


if __name__ == "__main__":
    # self-check: vẽ 1 mẫu nhỏ đủ loại hình
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_demo.png")
    c = Canvas(900, 520)
    c.boundary(140, 20, 420, 230)
    a = c.actor(60, 130, "Người thân")
    u1 = c.usecase(260, 80, "Xem danh sách cảnh báo")
    u2 = c.usecase(450, 80, "Xem chi tiết cảnh báo")
    u3 = c.usecase(260, 190, "Đăng nhập")
    c.link(a, u1); c.link(a, u3)
    c.link(u2, u1, dashed=True, label="<<extends>>")
    t1 = c.table(600, 20, "users", [("pk", "_id ObjectId"), ("nn", "phone String"), ("col", "email String")])
    t2 = c.table(600, 170, "alerts", [("pk", "_id ObjectId"), ("fk", "elderId ObjectId"), ("nn", "type String")])
    c.link(t1, t2, end="erMany", start="erOne", dashed=True, dash="8 4", a_pt=t1.bottom(), b_pt=t2.top())
    p1 = c.package(40, 300, 160, 70, "alerts")
    p2 = c.package(260, 300, 160, 70, "common")
    c.link(p1, p2, dashed=True, a_pt=p1.right(), b_pt=p2.left())
    k1 = c.uclass(480, 300, "AlertService", ["- repo: AlertRepo"], ["+ create(dto): Alert", "+ ack(id): void"])
    k2 = c.uclass(720, 300, "BaseService", [], ["+ log()"])
    c.link(k1, k2, end="triangle", a_pt=k1.right(-10), b_pt=k2.left(-10))
    c.front.append('<path d="M40,480 H200 V500" stroke="#000" fill="none" marker-end="url(#block)"/>')  # SVG thô
    c.save(out)
    assert os.path.getsize(out) > 5000, "render failed"
    import xml.etree.ElementTree as ET
    root = ET.parse(os.path.splitext(out)[0] + ".drawio").getroot()
    cells = root.findall(".//mxCell")
    edges = [e for e in cells if e.get("edge")]
    assert len(edges) == 7, len(edges)                           # 6 link + 1 thô
    assert sum(1 for e in edges if e.get("source") and e.get("target")) == 6, "link phải gắn vào hình"
    assert any("umlActor" in (e.get("style") or "") for e in cells)
    assert not any(e.get("vertex") and e.get("value") == "Xem danh sách cảnh báo" and "text;" in e.get("style")
                   for e in cells), "nhãn usecase bị ghi trùng"
    print("ok", out, len(cells), "cells")
