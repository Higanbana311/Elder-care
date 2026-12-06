"""Engine chung cho build_sds_a.py / build_sds_b.py: class diagram theo lưới, sequence diagram tự dàn trang, dựng fragment SDS II."""
import re, sys
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
from drawkit import Canvas, text_w, Node

FS = 12          # cỡ chữ trong class
HG, VG = 70, 64  # khoảng cách cột / hàng
MX, MY = 46, 16  # lề trái-phải / trên


# ---------------- tiện ích chữ ký ----------------
def _split_params(s):
    out, d, cur = [], 0, ""
    for ch in s:
        if ch in "<([{": d += 1
        if ch in ">)]}": d -= 1
        if ch == "," and d == 0:
            out.append(cur); cur = ""
        else:
            cur += ch
    if cur.strip(): out.append(cur)
    return [p.strip() for p in out]


def short_sig(sig):
    """'+ login(phone: string, app: App): Promise<X>' -> '+ login(phone, app)'."""
    m = re.match(r"^([+\-#~] )?(\w+)\((.*)\)(.*)$", sig)
    if not m: return sig
    pre, name, params, _ = m.groups()
    names = [p.split(":")[0].strip() for p in _split_params(params)]
    return f"{pre or ''}{name}({', '.join(names)})"


# ---------------- class diagram ----------------
def csize(name, attrs, methods, stereo):
    lh = FS + 6
    w = max([text_w(name, FS + 1) * 1.08 + 34] + [text_w(a, FS) + 20 for a in list(attrs) + list(methods)] + [130])
    if stereo: w = max(w, text_w(f"«{stereo}»", FS - 1) + 30)
    head = 28 + (14 if stereo else 0)
    return round(w), head + max(10, len(attrs) * lh + 6) + max(10, len(methods) * lh + 6)


STY = {"dep": (True, "open", None), "assoc": (False, "open", None), "gen": (False, "triangle", None),
       "real": (True, "triangle", None), "agg": (False, None, "diamond"), "comp": (False, None, "diamondFill")}


def class_diagram(path, classes, grid, edges, bottom_pad=30):
    """classes: {name: dict(st, attrs[str], methods[str])}; grid: list hàng, mỗi hàng list tên|None (theo cột).
    edges: (a, b, kind, route, kw). route:
      'v'   thẳng dọc (x = a.cx + o)            'h'  thẳng ngang (y = a.y + o, mặc định 14)
      'bt'  đáy a -> kênh -> đỉnh b (oa, ob, mo)  'tb' đỉnh a -> kênh -> đáy b
      'bb'  đáy a -> kênh dưới -> đáy b
      'cor' cạnh sa của a (y=a.y+ya) -> x kênh cx -> cạnh sb của b (y=b.y+yb)
      'corb' cạnh sa của a -> kênh cx -> xuống yb dưới b -> đáy b (ob)
    Kênh cx: ('g', j, d) giữa cột j và j+1; ('L', d) trái cột 0; ('R', d) phải cột cuối."""
    sizes = {n: csize(n, c.get("attrs", []), c.get("methods", []), c.get("st")) for n, c in classes.items()}
    ncol = max(len(r) for r in grid)
    colw = [max([sizes[r[j]][0] for r in grid if j < len(r) and r[j]] + [0]) for j in range(ncol)]
    rowh = [max([sizes[n][1] for n in r if n] + [0]) for r in grid]
    colx = [MX + sum(colw[:j]) + HG * j for j in range(ncol)]
    rowy = [MY + sum(rowh[:i]) + VG * i for i in range(len(grid))]
    W = colx[-1] + colw[-1] + MX
    H = rowy[-1] + rowh[-1] + bottom_pad
    c = Canvas(W, H)
    N = {}
    for i, r in enumerate(grid):
        for j, n in enumerate(r):
            if not n: continue
            w, h = sizes[n]
            cl = classes[n]
            N[n] = c.uclass(colx[j] + (colw[j] - w) / 2, rowy[i], n, cl.get("attrs", []), cl.get("methods", []),
                            w=w, size=FS, stereotype=cl.get("st"))

    def cx_of(spec):
        if spec[0] == "g": return colx[spec[1]] + colw[spec[1]] + HG / 2 + spec[2]
        if spec[0] == "L": return colx[0] - spec[1]
        return colx[-1] + colw[-1] + spec[1]

    for e in edges:
        a, b, kind, route = N[e[0]], N[e[1]], e[2], e[3]
        kw = e[4] if len(e) > 4 else {}
        o, oa, ob = kw.get("o", 0), kw.get("oa", 0), kw.get("ob", 0)
        if route == "v":
            x = a.cx + o
            pts = [(x, a.y + a.h), (x, b.y)] if a.y < b.y else [(x, a.y), (x, b.y + b.h)]
        elif route == "h":
            y = a.y + kw.get("o", 14)
            pts = [(a.x + a.w, y), (b.x, y)] if a.x < b.x else [(a.x, y), (b.x + b.w, y)]
        elif route == "bt":
            m = b.y - kw.get("mo", VG / 2)
            pts = [(a.cx + oa, a.y + a.h), (a.cx + oa, m), (b.cx + ob, m), (b.cx + ob, b.y)]
        elif route == "tb":
            m = a.y - kw.get("mo", VG / 2)
            pts = [(a.cx + oa, a.y), (a.cx + oa, m), (b.cx + ob, m), (b.cx + ob, b.y + b.h)]
        elif route == "bb":
            m = max(a.y + a.h, b.y + b.h) + kw.get("mo", 22)
            pts = [(a.cx + oa, a.y + a.h), (a.cx + oa, m), (b.cx + ob, m), (b.cx + ob, b.y + b.h)]
        elif route in ("cor", "corb"):
            x = cx_of(kw["cx"])
            ya = a.y + kw.get("ya", 14)
            pa = (a.x if kw.get("sa", "l") == "l" else a.x + a.w, ya)
            if route == "cor":
                yb = b.y + kw.get("yb", 14)
                pb = (b.x if kw.get("sb", "l") == "l" else b.x + b.w, yb)
                pts = [pa, (x, ya), (x, yb), pb]
            else:
                yb = b.y + b.h + kw.get("yd", 22)
                pts = [pa, (x, ya), (x, yb), (b.cx + ob, yb), (b.cx + ob, b.y + b.h)]
        else:
            raise ValueError(route)
        dashed, end, start = STY[kind]
        c.path(pts, dashed=dashed, end=end, start=start, label=kw.get("label"))
    c.save(path)
    return W, H


# ---------------- sequence diagram ----------------
LH = 46  # cao hộp lifeline


def sequence(path, parts, steps, size=12):
    """parts: [(key, label, is_actor)]; steps:
       ('m',a,b,txt) gọi · ('r',a,b,txt) trả về · ('s',a,txt) tự gọi ·
       ('alt'|'opt'|'loop', guard) · ('else', guard) · ('end',)"""
    keys = [p[0] for p in parts]
    idx = {k: i for i, k in enumerate(keys)}
    actor = {p[0]: p[2] for p in parts}
    wbox = [text_w(p[1], size) * 1.1 + 24 if not p[2] else text_w(p[1], size) * 1.1 + 10 for p in parts]
    wbox = [max(90, w) if not parts[i][2] else max(60, w) for i, w in enumerate(wbox)]

    # ---- toạ độ x ----
    num = 0
    labels = []
    for st in steps:
        if st[0] in ("m", "r"):
            num += 1; labels.append((st[0], st[1], st[2], f"{num} : {st[3]}"))
        elif st[0] == "s":
            num += 1; labels.append(("s", st[1], None, f"{num} : {st[2]}"))
    n = len(parts)
    gap = [(wbox[i] + wbox[i + 1]) / 2 + 14 for i in range(n - 1)]
    extra_right = 20
    cons = []
    for k, a, b, t in labels:
        tw = text_w(t, size)
        if k == "s":
            i = idx[a]
            if i < n - 1: cons.append((i, i + 1, tw + 60))
            else: extra_right = max(extra_right, tw + 50 - wbox[i] / 2)
        else:
            i, j = sorted((idx[a], idx[b]))
            cons.append((i, j, tw + 24))
    for i, j, need in sorted(cons, key=lambda c: c[1] - c[0]):
        have = sum(gap[i:j])
        if have < need:
            add = (need - have) / (j - i)
            for q in range(i, j): gap[q] += add
    # khung alt/opt/loop có tab ở mép trái → chừa chỗ nếu lifeline đầu là lớp (có thanh activation)
    lm = 70 if not parts[0][2] and any(st[0] in ('alt', 'opt', 'loop') for st in steps) else 0
    cx = [14 + lm + wbox[0] / 2]
    for g in gap: cx.append(cx[-1] + g)
    W = int(cx[-1] + wbox[-1] / 2 + extra_right + 14)

    # ---- toạ độ y ----
    cur = 14 + 84 + 6
    ops = []          # (kind, a, b, text, y)
    frames = []       # dict(kind, guard, top, seps[(y,g)], bottom, level)
    stack = []
    num = 0
    prev_below = False
    for st in steps:
        k = st[0]
        if k in ("m", "r"):
            num += 1
            below = k == "r"
            y = cur + (12 if below else 24)
            if not below and prev_below: y += 4
            ops.append((k, st[1], st[2], f"{num} : {st[3]}", y))
            cur = y + (20 if below else 6)
            prev_below = below
        elif k == "s":
            num += 1
            y = cur + 12
            ops.append(("s", st[1], None, f"{num} : {st[2]}", y))
            cur = y + 22 + 16
            prev_below = False
        elif k in ("alt", "opt", "loop"):
            f = dict(kind=k, guard=st[1], top=cur + 10, seps=[], level=len(stack))
            frames.append(f); stack.append(f)
            cur = f["top"] + 22
            prev_below = False
        elif k == "else":
            sy = cur + 8
            stack[-1]["seps"].append((sy, st[1]))
            cur = sy + 18
            prev_below = False
        elif k == "end":
            f = stack.pop()
            f["bottom"] = cur + 10
            cur = f["bottom"] + 4
            prev_below = False
    H = int(cur + 30)

    c = Canvas(W, H)
    for i, p in enumerate(parts):
        c.lifeline(cx[i], 14, p[1], H - 10, actor=p[2], w=wbox[i], size=size)

    # ---- thanh activation ----
    bars = {k: [] for k in keys}
    opens = [(t, o[2]) for t, o in enumerate(ops) if o[0] == "m"]
    for k in keys:
        if actor[k]: continue
        inv = [t for t, o in enumerate(ops) if o[1] == k or (o[0] == "r" and o[2] == k)]
        op_idx = [t for t, b in opens if b == k]
        starts = sorted(set(op_idx + ([inv[0]] if inv and (not op_idx or inv[0] < op_idx[0]) else [])))
        for si, s in enumerate(starts):
            nxt = starts[si + 1] if si + 1 < len(starts) else len(ops)
            last = max([t for t in inv if s <= t < nxt] + [s])
            y1 = ops[s][4] - (4 if s not in op_idx else 0)
            y2 = ops[last][4] + (38 if ops[last][0] == "s" else 0)
            if y2 - y1 < 16: y2 = y1 + 16
            bars[k].append((y1, y2))
            c.activation(cx[idx[k]], y1, y2)

    def xedge(k, toward_right):
        if actor[k]: return cx[idx[k]]
        return cx[idx[k]] + (5 if toward_right else -5)

    for kind, a, b, t, y in ops:
        if kind == "s":
            x = cx[idx[a]] + 5
            c.activation(cx[idx[a]], y + 18, y + 34, dx=5)
            c.self_msg(x, y, t, h=22, size=size)
            continue
        ia, ib = idx[a], idx[b]
        x1, x2 = xedge(a, ib > ia), xedge(b, ia > ib)
        below = kind == "r"
        tw = text_w(t, size) + 8
        mx = (x1 + x2) / 2
        ty = y + 15 if below else y - 6
        c.items.append(f'<rect x="{mx - tw / 2:.1f}" y="{ty - 11:.1f}" width="{tw:.1f}" height="14" fill="#fff"/>')
        c.msg(x1, x2, y, t, ret=below, size=size, label_side="below" if below else "above")

    # ---- khung alt/opt/loop ----
    for f in frames:
        x = 6 + 9 * f["level"]
        w = W - 2 * x
        c.fragment(x, f["top"], w, f["bottom"] - f["top"], kind=f["kind"])
        tw = text_w(f["kind"], 12) + 18

        def guard(gx, gy, g):
            s = f"[{g}]"
            ww = text_w(s, 12) + 6
            c.front.append(f'<rect x="{gx - 3:.1f}" y="{gy - 11:.1f}" width="{ww:.1f}" height="14" fill="#fff"/>')
            c.text(gx, gy, s, 12, "start", layer=c.front)
        guard(x + tw + 14, f["top"] + 15, f["guard"])
        for sy, g in f["seps"]:
            c.back.append(f'<path d="M{x},{sy} H{x + w}" stroke="#000" stroke-dasharray="6 4"/>')
            guard(x + 10, sy + 15, g)
    c.save(path)
    return W, H


# ---------------- dữ liệu module + dựng fragment (dùng chung build_sds_a.py / build_sds_b.py) ----------------
import glob, os
import docxkit as K

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DIA = os.path.join(ROOT, "diagrams")
TPL = "Template3_SDS_Document.docx"
# mọi module SDS còn tồn tại (A: 1–7, B: 8–16); hình sds_cls_/sds_seq_ của key khác là phạm vi cũ → xóa
ALL_KEYS = ["auth", "elders", "cameras", "events", "incidents", "bands", "billing",
            "health", "homecare", "admin", "config", "audit", "jobs", "notifications", "files", "ai"]


def C(name, st, desc, attrs=(), methods=(), fields=()):
    """methods: [(chữ ký đầy đủ, mô tả)]; fields (schema/dto): [(thuộc tính, mô tả)]."""
    return dict(name=name, st=st, desc=desc, attrs=list(attrs), methods=list(methods), fields=list(fields))


def diag(classes):
    out = {}
    for c in classes:
        attrs = c["attrs"] + [f"+ {a}" for a, _ in c["fields"]]
        out[c["name"]] = dict(st=c["st"], attrs=attrs, methods=[short_sig(s) for s, _ in c["methods"]])
    return out


def render(modules, only=None):
    sizes = {}
    for m in modules:
        if only and m["key"] not in only: continue
        p = os.path.join(DIA, f"sds_cls_{m['key']}.png")
        sizes[p] = class_diagram(p, diag(m["classes"]), m["grid"], m["edges"], bottom_pad=m.get("pad", 30))
        for i, (_, _, parts, steps) in enumerate(m["seqs"], 1):
            p = os.path.join(DIA, f"sds_seq_{m['key']}_{i}.png")
            sizes[p] = sequence(p, parts, steps)
    return sizes


def cleanup(modules):
    """Xóa hình SDS của module đã bỏ và sequence thừa của module mình."""
    nseq = {m["key"]: len(m["seqs"]) for m in modules}
    gone = []
    for f in glob.glob(os.path.join(DIA, "sds_*_*.*")):
        b = os.path.splitext(os.path.basename(f))[0]
        m = re.match(r"sds_(cls|seq)_([a-z]+)(?:_(\d+))?$", b)
        if not m: continue
        kind, key, n = m.groups()
        if key not in ALL_KEYS or (kind == "seq" and key in nseq and int(n or 0) > nseq[key]):
            os.remove(f); gone.append(os.path.basename(f))
    return gone


def width_cm(w, h):
    return round(min(16.0, w / 72, 22.0 * w / h), 1)


def build_docx(modules, sizes, out, first_no, part_heading=None):
    doc = K.open_template(TPL)
    K.clear_body(doc)
    if part_heading: K.H(doc, part_heading, 1)
    for n, m in enumerate(modules, first_no):
        K.H(doc, f"{n}. {m['title']}", 2)
        K.P(doc, m["intro"].replace("`", ""))
        K.H(doc, "a. Class Diagram", 3)
        p = os.path.join(DIA, f"sds_cls_{m['key']}.png")
        K.image(doc, p, width_cm=width_cm(*sizes[p]), caption=f"Hình {n}.1 – Class diagram module {m['key']}")
        K.H(doc, "b. Class Specifications", 3)
        for c in m["classes"]:
            K.H(doc, f"{c['name']} Class", 4)
            K.P(doc, (f"«{c['st']}» – " if c["st"] else "") + c["desc"].replace("`", "")).paragraph_format.keep_with_next = True
            if c["methods"]:
                rows = [[f"{i:02d}", s.lstrip("+- "), d.replace("`", "")] for i, (s, d) in enumerate(c["methods"], 1)]
                K.table(doc, ["No", "Method", "Description"], rows, widths_cm=[1.0, 5.6, 9.4])
            else:
                rows = [[f"{i:02d}", a, d.replace("`", "")] for i, (a, d) in enumerate(c["fields"], 1)]
                K.table(doc, ["No", "Attribute", "Description"], rows, widths_cm=[1.0, 5.6, 9.4])
        K.H(doc, "c. Sequence Diagram(s)", 3)
        for i, (title, desc, _, _) in enumerate(m["seqs"], 1):
            K.P(doc, f"**{n}.{i} {title}**").paragraph_format.keep_with_next = True
            K.P(doc, desc.replace("`", "")).paragraph_format.keep_with_next = True
            p = os.path.join(DIA, f"sds_seq_{m['key']}_{i}.png")
            K.image(doc, p, width_cm=width_cm(*sizes[p]), caption=f"Hình {n}.{i + 1} – Sequence diagram: {title}")
        K.H(doc, "d. Database Queries", 3)
        for i, (t, q) in enumerate(m["queries"], 1):
            K.P(doc, f"{i}/ {t}").paragraph_format.keep_with_next = True
            K.code(doc, q)
            K.P(doc, "")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc.save(out)
    return out


def main(modules, out, first_no, part_heading=None):
    only = set(sys.argv[1:]) - {"--no-docx"}
    sizes = render(modules, only or None)
    for p, (w, h) in sizes.items(): print(f"{os.path.basename(p)}  {w}x{h}")
    if not only:
        print("removed:", cleanup(modules))
        if "--no-docx" not in sys.argv:
            print("docx:", build_docx(modules, sizes, out, first_no, part_heading))
