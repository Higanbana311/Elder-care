"""Vá tại chỗ word/document.xml (lxml) cho các CR: thay chữ xuyên nhiều run, thêm dòng bảng, nhân bản khối.
Giữ định dạng ngoài phần chữ bị thay. Dùng chung cho patch_rds_sds_cr05_band.py."""
import copy, re
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
XS = "{http://www.w3.org/XML/1998/namespace}space"


def ptext(p):
    return "".join(t.text or "" for t in p.iter(W + "t"))


def _strip_ids(el):
    """Bản sao không được trùng bookmark / paraId với bản gốc."""
    for b in list(el.iter(W + "bookmarkStart", W + "bookmarkEnd")):
        b.getparent().remove(b)
    for e in el.iter():
        for a in (W14 + "paraId", W14 + "textId"):
            e.attrib.pop(a, None)
    return el


class Doc:
    def __init__(self, xml):
        self.root = etree.fromstring(xml)
        self.body = self.root.find(W + "body")

    def bytes(self):
        return etree.tostring(self.root, xml_declaration=True, encoding="UTF-8", standalone=True)

    def pars(self):
        return list(self.root.iter(W + "p"))

    # ---------------------------------------------------------------- chữ
    @staticmethod
    def _rep_in(p, old, new):
        """Thay mọi lần old trong đoạn p (old có thể nằm trên nhiều run). Trả số lần thay."""
        n, start = 0, 0
        while True:
            ts = list(p.iter(W + "t"))
            full = "".join(t.text or "" for t in ts)
            i = full.find(old, start)
            if i < 0: return n
            start = i + len(new)  # tìm tiếp sau phần vừa thay (new có thể chứa old)
            pos, spans = 0, []
            for t in ts:
                l = len(t.text or ""); spans.append((pos, pos + l)); pos += l
            j = i + len(old)
            a = next(k for k, (s, e) in enumerate(spans) if s <= i < e)
            b = next(k for k, (s, e) in enumerate(spans) if s < j <= e)
            ta, tb = ts[a], ts[b]
            la, lb = i - spans[a][0], j - spans[b][0]
            tail = (tb.text or "")[lb:]
            if a == b:
                ta.text = (ta.text or "")[:la] + new + tail
            else:
                ta.text = (ta.text or "")[:la] + new
                for k in range(a + 1, b): ts[k].text = ""
                tb.text = tail
            ta.set(XS, "preserve"); tb.set(XS, "preserve")
            n += 1

    def rep(self, old, new, n=1):
        """n = số đoạn phải chứa old (None = ít nhất 1)."""
        hits = [p for p in self.pars() if old in ptext(p)]
        assert hits and (n is None or len(hits) == n), (old, len(hits))
        for p in hits: self._rep_in(p, old, new)

    def find(self, text, exact=True, after=None, k=0):
        """Đoạn thứ k có chữ = text (hoặc chứa text), nằm sau đoạn có chữ = after (nếu có)."""
        ps = self.pars()
        if after is not None:
            i0 = next(i for i, p in enumerate(ps) if ptext(p) == after)
            ps = ps[i0 + 1:]
        hits = [p for p in ps if (ptext(p) == text if exact else text in ptext(p))]
        assert len(hits) > k, (text, after, len(hits))
        return hits[k]

    @staticmethod
    def set_text(p, text):
        ts = list(p.iter(W + "t"))
        assert ts, "đoạn không có run"
        ts[0].text = text; ts[0].set(XS, "preserve")
        for t in ts[1:]: t.text = ""

    def par_after(self, p, text):
        """Chèn đoạn mới (chép định dạng p) ngay sau p."""
        q = _strip_ids(copy.deepcopy(p)); self.set_text(q, text); p.addnext(q); return q

    # ---------------------------------------------------------------- bảng
    @staticmethod
    def cells(tr):
        return tr.findall(W + "tc")

    def row_of(self, anchor, k=0, after=None):
        p = self.find(anchor, after=after, k=k)
        tr = next(a for a in p.iterancestors(W + "tr"))
        return tr

    def set_cell(self, tc, value, tpl_idx=None):
        """tpl_idx[i] = đoạn mẫu (theo thứ tự trong ô) cho dòng i; mặc định đoạn i (hết thì đoạn cuối)."""
        lines = value if isinstance(value, list) else [value]
        ps = tc.findall(W + "p")
        tpl = [copy.deepcopy(p) for p in ps]
        for p in ps: tc.remove(p)
        for i, line in enumerate(lines):
            q = _strip_ids(copy.deepcopy(tpl[tpl_idx[i] if tpl_idx else min(i, len(tpl) - 1)]))
            self.set_text(q, line); tc.append(q)

    def add_row(self, anchor, values, k=0, after=None):
        """Chép dòng có ô chứa đúng chữ anchor, ghi values (None = giữ ô), chèn ngay sau."""
        tr = self.row_of(anchor, k=k, after=after)
        new = _strip_ids(copy.deepcopy(tr))
        cs = self.cells(new); assert len(cs) == len(values), (anchor, len(cs), values)
        for c, v in zip(cs, values):
            if v is not None: self.set_cell(c, v)
        tr.addnext(new)
        return new

    def set_row(self, tr, values):
        for c, v in zip(self.cells(tr), values):
            if v is not None: self.set_cell(c, v)

    # ---------------------------------------------------------------- khối
    def block(self, start_text, end_text):
        """Các phần tử con của body từ đoạn start_text tới trước đoạn end_text."""
        kids = list(self.body)
        txt = lambda e: ptext(e) if e.tag == W + "p" else None
        i = next(i for i, e in enumerate(kids) if txt(e) == start_text)
        j = next(j for j, e in enumerate(kids) if j > i and txt(e) == end_text)
        return kids[i:j]
