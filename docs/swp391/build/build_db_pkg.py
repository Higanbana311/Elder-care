# -*- coding: utf-8 -*-
"""Dựng ERD (7 nhóm g1..g7), package diagram và 2 fragment docx (rds_1_hld.docx, sds_1_overview.docx)
theo HLD.md / LLD.md v1.0 (CR-02). Dữ liệu collection đọc từ shared/collections.json (không ghi lại file đó).
Chạy: python -I -X utf8 build_db_pkg.py [erd|pkg|doc|g1..g7 ...]"""
import sys, os, json, glob
sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
from drawkit import Canvas, Node, text_w
import docxkit as K

ROOT = r"D:/duAnCaNhan/ElderCare/docs/swp391"
DIA = ROOT + "/diagrams"

# ---------------------------------------------------------------- dữ liệu (shared/collections.json, LLD §1)
with open(ROOT + "/shared/collections.json", encoding="utf-8") as _f:
    _RAW = json.load(_f)
COLL = {}      # name -> dict(group, module, description, fields=[(name, type, kind, ref)])
GROUPS = []    # [(gid, tên nhóm)] theo thứ tự xuất hiện
for _c in _RAW:
    gid, gname = [s.strip() for s in _c["group"].split("–", 1)]
    if gid not in dict(GROUPS):
        GROUPS.append((gid, gname))
    COLL[_c["name"]] = dict(group=gid, module=_c["module"], description=_c["description"],
                           fields=[(f["name"], f["type"], f["kind"], f.get("ref")) for f in _c["fields"]])
assert len(COLL) == 35 and len(GROUPS) == 7, (len(COLL), GROUPS)
GNAME = dict(GROUPS)
ERD_FILES = [("erd_1_account", "g1"), ("erd_2_event", "g2"), ("erd_3_incident", "g3"), ("erd_4_band", "g4"),
             ("erd_5_billing", "g5"), ("erd_6_health_homecare", "g6"), ("erd_7_platform", "g7")]
OLD_OUTPUTS = ["erd_3_health_monitor", "erd_4_appointment", "erd_5_record", "erd_6_platform"]

# Chỉ mục chính theo LLD §1 (mongosh). (collection, keys, options)
INDEXES = [
    ("users", '{ phone: 1 }', '{ unique: true }'),
    ("users", '{ fullName: "text" }', ''),
    ("users", '{ status: 1 }', ''),
    ("cms_users", '{ email: 1 }', '{ unique: true }'),
    ("cms_users", '{ role: 1, status: 1 }', ''),
    ("cms_users", '{ role: 1, onDuty: 1 }', ''),
    ("refresh_tokens", '{ tokenHash: 1 }', '{ unique: true }'),
    ("refresh_tokens", '{ ownerType: 1, ownerId: 1 }', ''),
    ("refresh_tokens", '{ expiresAt: 1 }', '{ expireAfterSeconds: 0 }'),
    ("consents", '{ subjectType: 1, subjectId: 1, type: 1 }', ''),
    ("elders", '{ fullName: "text" }', ''),
    ("elders", '{ status: 1 }', ''),
    ("elders", '{ plan: 1, premiumUntil: 1 }', ''),
    ("elders", '{ areaId: 1 }', ''),
    ("elders", '{ assignedStaffId: 1 }', ''),
    ("elders", '{ assignedSpecialistId: 1 }', ''),
    ("elder_devices", '{ elderId: 1 }', '{ unique: true, partialFilterExpression: { status: "ACTIVE" } }'),
    ("elder_devices", '{ deviceKeyHash: 1 }', '{ unique: true }'),
    ("elder_links", '{ elderId: 1, status: 1 }', ''),
    ("elder_links", '{ userId: 1, status: 1 }', ''),
    ("elder_links", '{ elderId: 1, userId: 1 }', '{ unique: true, partialFilterExpression: { status: "ACTIVE" } }'),
    ("invite_codes", '{ codeHash: 1 }', '{ unique: true }'),
    ("invite_codes", '{ elderId: 1 }', ''),
    ("invite_codes", '{ purgeAt: 1 }', '{ expireAfterSeconds: 0 }'),
    ("pair_codes", '{ codeHash: 1 }', '{ unique: true }'),
    ("pair_codes", '{ pollTokenHash: 1 }', '{ unique: true }'),
    ("pair_codes", '{ ipHash: 1 }', ''),
    ("pair_codes", '{ purgeAt: 1 }', '{ expireAfterSeconds: 0 }'),
    ("sos_contacts", '{ elderId: 1, order: 1 }', '{ unique: true }'),
    ("push_tokens", '{ fcmToken: 1, ownerType: 1 }', '{ unique: true }'),
    ("push_tokens", '{ ownerType: 1, ownerId: 1 }', ''),
    ("cameras", '{ elderId: 1, name: 1 }', '{ unique: true }'),
    ("cameras", '{ rtspKey: 1 }', '{ unique: true }'),
    ("cameras", '{ status: 1 }', ''),
    ("live_sessions", '{ elderId: 1 }', ''),
    ("live_sessions", '{ tokenHash: 1 }', '{ unique: true }'),
    ("live_sessions", '{ expiresAt: 1 }', '{ expireAfterSeconds: 0 }'),
    ("events", '{ elderId: 1, detectedAt: -1 }', ''),
    ("events", '{ elderId: 1, type: 1, status: 1 }', ''),
    ("events", '{ status: 1, countdownEndsAt: 1 }', ''),
    ("events", '{ caseId: 1 }', ''),
    ("events", '{ outcome: 1 }', ''),
    ("events", '{ elderId: 1, clientEventId: 1 }',
     '{ unique: true, partialFilterExpression: { clientEventId: { $type: "string" } } }'),
    ("alarm_deliveries", '{ eventId: 1 }', ''),
    ("alarm_deliveries", '{ purgeAt: 1 }', '{ expireAfterSeconds: 0 }'),
    ("incident_cases", '{ elderId: 1, createdAt: -1 }', ''),
    ("incident_cases", '{ elderId: 1 }', '{ unique: true, partialFilterExpression: { isOpen: true } }'),
    ("incident_cases", '{ status: 1, createdAt: 1 }', ''),
    ("incident_cases", '{ handlerId: 1, isOpen: 1 }', ''),
    ("incident_cases", '{ consultSpecialistId: 1, isOpen: 1 }', ''),
    ("incident_cases", '{ outcome: 1 }', ''),
    ("dispatches", '{ caseId: 1 }', ''),
    ("dispatches", '{ fieldTeamId: 1 }', ''),
    ("field_teams", '{ name: 1 }', '{ unique: true, collation: { locale: "vi" } }'),
    ("field_teams", '{ type: 1, active: 1 }', ''),
    ("duty_shifts", '{ cmsUserId: 1, startedAt: -1 }', ''),
    ("duty_shifts", '{ cmsUserId: 1 }', '{ unique: true, partialFilterExpression: { endedAt: null } }'),
    ("assignments", '{ elderId: 1 }', '{ unique: true, partialFilterExpression: { status: "ACTIVE" } }'),
    ("assignments", '{ staffId: 1, status: 1 }', ''),
    ("assignments", '{ specialistId: 1, status: 1 }', ''),
    ("bands", '{ code: 1 }', '{ unique: true }'),
    ("bands", '{ status: 1 }', ''),
    ("bands", '{ elderId: 1 }', '{ unique: true, partialFilterExpression: { elderId: { $type: "objectId" } } }'),
    ("vitals_hour", '{ elderId: 1, hour: 1 }', '{ unique: true }'),
    ("plans", '{ months: 1 }', '{ unique: true, partialFilterExpression: { active: true } }'),
    ("subscriptions", '{ elderId: 1 }', '{ unique: true, partialFilterExpression: { status: "ACTIVE" } }'),
    ("payments", '{ orderCode: 1 }', '{ unique: true }'),
    ("payments", '{ elderId: 1, createdAt: -1 }', ''),
    ("payments", '{ payerUserId: 1 }', ''),
    ("payments", '{ status: 1, expiresAt: 1 }', ''),
    ("payments", '{ provider: 1, providerTxnId: 1 }',
     '{ unique: true, partialFilterExpression: { providerTxnId: { $type: "string" } } }'),
    ("health_profiles", '{ elderId: 1 }', '{ unique: true }'),
    ("weekly_reports", '{ elderId: 1, weekStart: 1 }', '{ unique: true }'),
    ("weekly_reports", '{ status: 1, specialistId: 1 }', ''),
    ("home_visits", '{ elderId: 1, scheduledDate: -1 }', ''),
    ("home_visits", '{ elderId: 1, monthKey: 1, origin: 1, paid: 1 }', ''),
    ("home_visits", '{ status: 1, scheduledDate: 1 }', ''),
    ("home_visits", '{ fieldTeamId: 1 }', ''),
    ("home_visits", '{ elderId: 1, sessionKey: 1 }', '{ unique: true, partialFilterExpression: { sessionKey: { $exists: true } } }'),
    ("home_visits", '{ elderId: 1, monthKey: 1, quotaSlot: 1 }',
     '{ unique: true, partialFilterExpression: { quotaSlot: { $exists: true } } }'),
    ("home_visits", '{ paymentId: 1 }', '{ unique: true, partialFilterExpression: { paymentId: { $type: "objectId" } } }'),
    ("catalog_items", '{ kind: 1, name: 1 }', '{ unique: true, collation: { locale: "vi" } }'),
    ("configs", '{ key: 1 }', '{ unique: true }'),
    ("config_history", '{ key: 1, at: -1 }', ''),
    ("access_logs", '{ elderId: 1, at: -1 }', ''),
    ("access_logs", '{ "actor.id": 1, at: -1 }', ''),
    ("access_logs", '{ purgeAt: 1 }', '{ expireAfterSeconds: 0 }'),
    ("jobs", '{ status: 1, runAt: 1 }', ''),
    ("jobs", '{ dedupeKey: 1 }', '{ unique: true, partialFilterExpression: { status: "PENDING" } }'),
    ("jobs", '{ purgeAt: 1 }', '{ expireAfterSeconds: 0 }'),
    ("files", '{ purgeAt: 1 }', ''),
    ("files", '{ eventId: 1 }', ''),
]
assert {c for c, _, _ in INDEXES} <= set(COLL)


# ---------------------------------------------------------------- helpers vẽ ERD
EXTRA_DEFS = """<defs>
<marker id="erZeroOne" viewBox="0 0 24 20" refX="23" refY="10" markerWidth="24" markerHeight="20" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><circle cx="6" cy="10" r="4" fill="#fff" stroke="#000"/><path d="M10,10 L23,10 M16,4 L16,16" fill="none" stroke="#000" stroke-width="1"/></marker>
<linearGradient id="wbHeadGray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e3e3e3"/><stop offset="1" stop-color="#c4c4c4"/></linearGradient>
</defs>"""
MK = {"one": "erOne", "zmany": "erZeroMany", "many": "erMany", "zone": "erZeroOne"}
RH = 21
TW = 230


def new_canvas(w, h):
    c = Canvas(w, h)
    c.back.append(EXTRA_DEFS)
    return c


def tbl(c, name, x, y, keep=None, w=TW):
    """Bảng Workbench. keep=list tên trường -> bảng thu gọn (collection nhóm khác, đầu xám)."""
    fs = COLL[name]["fields"]
    if keep is not None:
        fs = [f for f in fs if f[0] == "_id" or f[0] in keep]
    t = c.table(x, y, name, [(k, f"{n} {ty}") for n, ty, k, _ in fs], w=w, gray=keep is not None)
    t.rows = {f[0]: y + 26 + i * RH + RH / 2 for i, f in enumerate(fs)}
    t.name = name
    return t


def ry(t, field):
    return t.rows[field]


def rel(c, pts, a="one", b="zmany"):
    """Quan hệ chân chim nét đứt; pts[0] ở bảng cha (bản số a), pts[-1] ở bảng con (bản số b)."""
    c.path(pts, dashed=True, dash="7 4", start=MK[a], end=MK[b])


def self_rel(c, t, f_parent, f_child, a="zone"):
    """Tự tham chiếu: vòng bên trái bảng từ dòng _id tới dòng khóa ngoại."""
    x = t.x
    rel(c, [(x, ry(t, f_parent)), (x - 28, ry(t, f_parent)), (x - 28, ry(t, f_child)), (x, ry(t, f_child))], a=a)


def hzh(p, q, xm=None):
    """Đường ngang - dọc - ngang từ p tới q, gấp tại xm."""
    if abs(p[1] - q[1]) < 0.5:
        return [p, q]
    xm = (p[0] + q[0]) / 2 if xm is None else xm
    return [p, (xm, p[1]), (xm, q[1]), q]


def L(t, f): return (t.x, ry(t, f))
def R(t, f): return (t.x + t.w, ry(t, f))


def crop_save(c, name, w, h, dy=0):
    """Cắt canvas (w, h); dy>0: đẩy toàn bộ nội dung lên dy px."""
    if dy:
        c.back.insert(0, f'<g transform="translate(0,{-dy})">'); c.front.append("</g>"); h -= dy
    c.w, c.h = w, h
    c.save(f"{DIA}/{name}.png")
    print("saved", name)


X5 = [50, 370, 690, 1010, 1330]


# ---------------------------------------------------------------- ERD theo nhóm
def erd_g1():
    c = new_canvas(1600, 1400)
    X = X5
    cu = tbl(c, "cms_users", X[0], 80)
    rt = tbl(c, "refresh_tokens", X[0], 480)
    us = tbl(c, "users", X[1], 80)
    pt = tbl(c, "push_tokens", X[1], 480)
    lk = tbl(c, "elder_links", X[2], 80)
    ic = tbl(c, "invite_codes", X[2], 290)
    sc = tbl(c, "sos_contacts", X[2], 520)
    co = tbl(c, "consents", X[2], 730)
    pc = tbl(c, "pair_codes", X[2], 960)
    el = tbl(c, "elders", X[3], 80)
    ed = tbl(c, "elder_devices", X[3], 560)
    ca = tbl(c, "catalog_items", X[4], 200, keep=["kind", "name"])
    # cms_users
    self_rel(c, cu, "_id", "createdBy")
    rel(c, [(cu.x + 60, cu.y), (cu.x + 60, 40), (el.x + 60, 40), (el.x + 60, el.y)], a="zone")
    rel(c, [(rt.cx, cu.y + cu.h), (rt.cx, rt.y)])
    self_rel(c, rt, "_id", "replacedById")
    # users ->
    rel(c, hzh((us.x, 330), R(rt, "ownerId"), xm=320))
    rel(c, [(pt.cx, us.y + us.h), (pt.cx, pt.y)])
    rel(c, [(us.x + us.w, ry(lk, "userId")), L(lk, "userId")])
    rel(c, hzh((us.x + us.w, 220), L(ic, "createdBy"), xm=670))
    rel(c, hzh((us.x + us.w, 250), L(sc, "userId"), xm=655), a="zone")
    rel(c, hzh((us.x + us.w, 280), L(co, "actorUserId"), xm=640))
    rel(c, hzh((us.x + us.w, 310), L(pc, "boundByUserId"), xm=625), a="zone")
    rel(c, [(us.x + us.w, 335), (610, 335), (610, 1300), (ed.x + 60, 1300), (ed.x + 60, ed.y + ed.h)])
    # refresh_tokens -> push_tokens
    rel(c, [(rt.x + rt.w, ry(pt, "refreshTokenId")), L(pt, "refreshTokenId")], a="zone")
    # elders ->
    rel(c, [(el.x, ry(lk, "elderId")), R(lk, "elderId")])
    rel(c, [(el.x, ry(ic, "elderId")), R(ic, "elderId")])
    rel(c, hzh((el.x, 440), R(sc, "elderId"), xm=925))
    rel(c, hzh((el.x, 470), R(co, "subjectId"), xm=950))
    rel(c, hzh((el.x, 495), R(pc, "elderId"), xm=975), a="zone")
    rel(c, [(el.cx, el.y + el.h), (el.cx, ed.y)])
    rel(c, hzh((ed.x, ed.y + ed.h - 26), R(pc, "deviceId"), xm=993), a="zone")
    rel(c, [(ed.x + 170, ed.y + ed.h), (ed.x + 170, 1325), (pt.cx, 1325), (pt.cx, pt.y + pt.h)])
    rel(c, [(ca.x, ry(el, "areaId")), R(el, "areaId")], a="zone")
    crop_save(c, "erd_1_account", 1580, 1345)


def erd_g2():
    c = new_canvas(1400, 1000)
    X = X5
    cam = tbl(c, "cameras", X[0], 80)
    ls = tbl(c, "live_sessions", X[0], 480)
    el = tbl(c, "elders", X[1], 95, keep=["fullName", "plan"])
    us = tbl(c, "users", X[1], 330, keep=["fullName", "phone", "status"])
    cu = tbl(c, "cms_users", X[1], 600, keep=["fullName", "role"])
    ev = tbl(c, "events", X[2], 80)
    ad = tbl(c, "alarm_deliveries", X[2], 690)
    ic = tbl(c, "incident_cases", X[3], 480, keep=["status"])
    ed = tbl(c, "elder_devices", X[3], 795, keep=["status"])
    # quanh cột 0
    rel(c, [(cam.cx, cam.y + cam.h), (cam.cx, ls.y)])
    rel(c, [(el.x + 40, el.y), (el.x + 40, 45), (25, 45), (25, ry(ls, "elderId")), L(ls, "elderId")])
    rel(c, [(el.x, ry(cam, "elderId")), R(cam, "elderId")])
    rel(c, [(us.x, ry(cam, "pausedBy")), R(cam, "pausedBy")], a="zone")
    rel(c, hzh((us.x, 425), R(ls, "viewerId"), xm=310))
    rel(c, [(cu.x, 670), (335, 670), (335, 740), (230, 740), (230, ls.y + ls.h)])
    # events, alarm_deliveries
    rel(c, [(el.x + el.w, ry(ev, "elderId")), L(ev, "elderId")])
    rel(c, [(us.x + us.w, ry(ev, "ackByUserId")), L(ev, "ackByUserId")], a="zone")
    rel(c, hzh((us.x + us.w, 435), L(ad, "recipientId"), xm=640))
    rel(c, [(ev.cx, ev.y + ev.h), (ev.cx, ad.y)])
    rel(c, [(ic.x, ry(ev, "caseId")), R(ev, "caseId")], a="zone")
    rel(c, hzh((ic.x, 540), R(ad, "caseId"), xm=950), a="zone")
    rel(c, [(ed.x, ry(ad, "recipientId")), R(ad, "recipientId")])
    rel(c, [(ic.x + ic.w, 500), (1270, 500), (1270, 965), (90, 965), (90, ls.y + ls.h)], a="zone")
    crop_save(c, "erd_2_event", 1290, 985)


def erd_g3():
    c = new_canvas(1400, 1000)
    X = X5
    asg = tbl(c, "assignments", X[0], 80)
    ds = tbl(c, "duty_shifts", X[0], 360)
    el = tbl(c, "elders", X[1], 100, keep=["fullName", "plan"])
    cu = tbl(c, "cms_users", X[1], 340, keep=["fullName", "role", "onDuty"])
    dp = tbl(c, "dispatches", X[2], 80)
    ic = tbl(c, "incident_cases", X[2], 450)
    ft = tbl(c, "field_teams", X[3], 80)
    ev = tbl(c, "events", X[3], 520, keep=["type"])
    ca = tbl(c, "catalog_items", X[3], 760, keep=["kind", "name"])
    rel(c, [(el.x, ry(asg, "elderId")), R(asg, "elderId")])
    rel(c, hzh((cu.x, 350), R(asg, "staffId"), xm=310))
    rel(c, [(cu.x, ry(ds, "cmsUserId")), R(ds, "cmsUserId")])
    rel(c, [(el.x + el.w, ry(dp, "elderId")), L(dp, "elderId")])
    rel(c, [(cu.x + cu.w, ry(dp, "createdBy")), L(dp, "createdBy")])
    rel(c, hzh((el.x + el.w, 185), L(ic, "elderId"), xm=650))
    rel(c, hzh((cu.x + cu.w, 445), L(ic, "handlerId"), xm=630), a="zone")
    rel(c, [(ic.cx, ic.y), (ic.cx, dp.y + dp.h)])
    rel(c, [(ft.x, ry(dp, "fieldTeamId")), R(dp, "fieldTeamId")])
    rel(c, [R(ic, "eventIds"), (ev.x, ry(ic, "eventIds"))], a="zone")
    rel(c, [(ca.x, ry(ic, "outcomeDetailId")), R(ic, "outcomeDetailId")], a="zone")
    rel(c, [(ca.x + ca.w, 790), (1270, 790), (1270, ry(ft, "areaIds")), R(ft, "areaIds")])
    crop_save(c, "erd_3_incident", 1290, 925, dy=60)


def erd_g4():
    c = new_canvas(1000, 700)
    X = [20, 340, 660]
    bd = tbl(c, "bands", X[0], 80)
    el = tbl(c, "elders", X[1], 120, keep=["fullName", "plan"])
    vh = tbl(c, "vitals_hour", X[1], 270)
    vm = tbl(c, "vitals_minute", X[2], 80)
    rel(c, [(el.x, ry(bd, "elderId")), R(bd, "elderId")], a="zone", b="zone")
    rel(c, [(el.x + el.w, ry(vm, "elderId")), L(vm, "elderId")])
    rel(c, [(el.cx, el.y + el.h), (el.cx, vh.y)])
    crop_save(c, "erd_4_band", 910, 625, dy=60)


def erd_g5():
    c = new_canvas(1000, 720)
    X = [50, 370, 690]
    el = tbl(c, "elders", X[0], 100, keep=["fullName", "plan"])
    pl = tbl(c, "plans", X[0], 240)
    sb = tbl(c, "subscriptions", X[0], 470)
    pm = tbl(c, "payments", X[1], 80)
    us = tbl(c, "users", X[2], 140, keep=["fullName", "phone"])
    hv = tbl(c, "home_visits", X[2], 255, keep=["status", "paid"])
    cu = tbl(c, "cms_users", X[2], 520, keep=["fullName", "role"])
    rel(c, [(el.x + el.w, ry(pm, "elderId")), L(pm, "elderId")])
    rel(c, [(el.x, 150), (25, 150), (25, ry(sb, "elderId")), L(sb, "elderId")])
    rel(c, hzh((pl.x + pl.w, 260), L(pm, "planId"), xm=320), a="zone")
    rel(c, [(pl.cx, pl.y + pl.h), (pl.cx, sb.y)])
    rel(c, [R(sb, "paymentIds"), (pm.x, ry(sb, "paymentIds"))], a="one", b="zmany")
    rel(c, [(us.x, ry(pm, "payerUserId")), R(pm, "payerUserId")])
    rel(c, [(hv.x, ry(pm, "visitId")), R(pm, "visitId")], a="zone", b="zone")
    rel(c, [(cu.x, ry(pm, "refundMarkedBy")), R(pm, "refundMarkedBy")], a="zone")
    crop_save(c, "erd_5_billing", 940, 700, dy=60)


def erd_g6():
    c = new_canvas(1000, 1000)
    X = [50, 370, 690]
    hp = tbl(c, "health_profiles", X[0], 80)
    ic = tbl(c, "incident_cases", X[0], 330, keep=["status"])
    ca = tbl(c, "catalog_items", X[0], 440, keep=["kind"])
    ft = tbl(c, "field_teams", X[0], 535, keep=["name", "type"])
    el = tbl(c, "elders", X[1], 100, keep=["fullName", "plan"])
    hv = tbl(c, "home_visits", X[1], 250)
    wr = tbl(c, "weekly_reports", X[2], 80)
    cu = tbl(c, "cms_users", X[2], 500, keep=["fullName", "role"])
    pm = tbl(c, "payments", X[2], 620, keep=["status", "amount"])
    rel(c, [(el.x, ry(hp, "elderId")), R(hp, "elderId")], a="one", b="zone")
    rel(c, [(el.cx, el.y + el.h), (el.cx, hv.y)])
    rel(c, [(el.x + el.w, ry(wr, "elderId")), L(wr, "elderId")])
    rel(c, [(ic.x + ic.w, ry(hv, "caseId")), L(hv, "caseId")], a="zone")
    rel(c, hzh((ca.x + ca.w, 460), L(hv, "serviceId"), xm=325))
    rel(c, [(ft.x + ft.w, ry(hv, "fieldTeamId")), L(hv, "fieldTeamId")], a="zone")
    rel(c, [(wr.x, ry(hv, "reportId")), R(hv, "reportId")], a="zone")
    rel(c, [(cu.cx, cu.y), (cu.cx, wr.y + wr.h)], a="zone")
    rel(c, [(cu.x, ry(hv, "scheduledBy")), R(hv, "scheduledBy")], a="zone")
    rel(c, [(pm.x, ry(hv, "paymentId")), R(hv, "paymentId")], a="zone", b="zone")
    crop_save(c, "erd_6_health_homecare", 940, 915, dy=60)


def erd_g7():
    c = new_canvas(1600, 800)
    X = [20, 340, 660, 980, 1300]
    cf = tbl(c, "configs", X[0], 80)
    ch = tbl(c, "config_history", X[0], 270)
    jb = tbl(c, "jobs", X[2], 380)
    cu = tbl(c, "cms_users", X[1], 150, keep=["fullName", "role"])
    ct = tbl(c, "catalog_items", X[1], 330)
    al = tbl(c, "access_logs", X[2], 80)
    el = tbl(c, "elders", X[3], 170, keep=["fullName"])
    ic = tbl(c, "incident_cases", X[3], 300, keep=["status"])
    fi = tbl(c, "files", X[4], 80)
    ev = tbl(c, "events", X[4], 350, keep=["type"])
    rel(c, [(cu.x, ry(cf, "updatedBy")), R(cf, "updatedBy")], a="zone")
    rel(c, hzh((cu.x, 235), R(ch, "byCmsUserId"), xm=300))
    rel(c, [(el.x, ry(al, "elderId")), R(al, "elderId")], a="zone")
    rel(c, hzh((ic.x, 320), R(al, "caseId"), xm=935), a="zone")
    rel(c, hzh((el.x + el.w, 180), L(fi, "elderId"), xm=1255))
    rel(c, [(ev.cx, ev.y), (ev.cx, fi.y + fi.h)], a="zone")
    crop_save(c, "erd_7_platform", 1550, 650, dy=60)


# ---------------------------------------------------------------- package diagram
TAB_W, TAB_H = 80, 20


def pkg(c, x, y, name, w=170, h=90, size=15):
    """Package có tab; (x, y) = góc trên-trái của TAB. Trả về Node thân, kèm .tx (mép phải tab)."""
    n = c.package(x, y, w, h, name, tab_w=TAB_W, tab_h=TAB_H, size=size)
    n.tx = x + TAB_W
    return n


def top(n, x):
    """Điểm chạm mép trên tại hoành độ x (rơi vào tab nếu x nằm trong tab)."""
    return (x, n.y - TAB_H if x <= n.tx else n.y)


def frame(c, x, y, w, h, name):
    """Package chứa package con (vẽ ở lớp nền); tab ghi tên in đậm."""
    tw = text_w(name, 14) + 30
    c.back.append(f'<rect x="{x}" y="{y}" width="{tw}" height="24" fill="#fff" stroke="#000"/>'
                  f'<rect x="{x}" y="{y+24}" width="{w}" height="{h-24}" fill="#fff" stroke="#000"/>')
    c.text(x + 12, y + 17, name, 14, "start", bold=True, layer=c.back)
    return Node(x, y + 24, w, h - 24)


def dep(c, pts, both=False):
    c.path(pts, dashed=True, dash="5 4", end="classic", start="classic" if both else None)


def pkg_system():
    c = new_canvas(1300, 760)
    band = pkg(c, 20, 200, "eldercare_band")
    frame(c, 220, 10, 470, 320, "mobile_app (Flutter, 1 APK)")
    eld = pkg(c, 240, 60, "elder_mode")
    fam = pkg(c, 470, 60, "family_mode")
    bg = pkg(c, 240, 200, "background")
    sh = pkg(c, 470, 200, "shared")
    mtx = pkg(c, 760, 60, "mediamtx")
    cms = pkg(c, 980, 60, "cms_web")
    cam = pkg(c, 760, 220, "ip_camera")
    ai = pkg(c, 980, 220, "ai_service")
    fcm = pkg(c, 20, 420, "fcm")
    be = pkg(c, 460, 420, "backend", w=200)
    db = pkg(c, 250, 600, "mongo_db")
    fs = pkg(c, 470, 600, "file_storage")
    pay = pkg(c, 690, 600, "vnpay_momo")
    # trong app
    dep(c, [(bg.x, bg.cy), (band.x + band.w, bg.cy)])
    dep(c, [(bg.x + bg.w, bg.cy), (sh.x, bg.cy)])
    dep(c, [(380, eld.y + eld.h), (380, 175), (520, 175), top(sh, 520)])
    dep(c, [(590, fam.y + fam.h), top(sh, 590)])
    dep(c, [(sh.x + 85, sh.y + sh.h), top(be, sh.x + 85)])
    dep(c, [(490, sh.y + sh.h), (490, 370), (105, 370), top(fcm, 105)])
    # camera, cms
    dep(c, [(fam.x + fam.w, 100), (mtx.x, 100)])
    dep(c, [(cms.x, 100), (mtx.x + mtx.w, 100)])
    dep(c, [(mtx.x, 125), (720, 125), (720, be.y + 15), (be.x + be.w, be.y + 15)])
    dep(c, [(mtx.cx, mtx.y + mtx.h), top(cam, mtx.cx)])
    dep(c, [(ai.x, ai.cy), (cam.x + cam.w, ai.cy)])
    dep(c, [(ai.cx, ai.y + ai.h), (ai.cx, be.y + 35), (be.x + be.w, be.y + 35)])
    dep(c, [(cms.x + cms.w, 100), (1180, 100), (1180, be.y + 55), (be.x + be.w, be.y + 55)])
    # backend ->
    dep(c, [(be.x, be.y + 35), (fcm.x + fcm.w, be.y + 35)])
    dep(c, [(480, be.y + be.h), (480, 560), (340, 560), top(db, 340)])
    dep(c, [(fs.cx, be.y + be.h), top(fs, fs.cx)])
    dep(c, [(640, be.y + be.h), (640, 560), (775, 560), top(pay, 775)])
    crop_save(c, "pkg_1_system", 1200, 700)


def pkg_backend():
    c = new_canvas(1300, 1120)
    pay = pkg(c, 790, 10, "vnpay_momo", w=140, h=70)
    frame(c, 20, 100, 1210, 870, "modules (backend/src)")
    adm = pkg(c, 970, 150, "admin", w=140, h=70)
    frame(c, 40, 250, 1130, 300, "modules nghiệp vụ")
    xs = [70 + i * 180 for i in range(6)]
    A = {n: pkg(c, x, 310, n, w=140, h=70) for n, x in zip(
        ["cameras", "events", "incidents", "bands", "billing", "homecare"], xs)}
    hl = pkg(c, 430, 440, "health", w=140, h=70)
    core = frame(c, 640, 590, 530, 150, "modules lõi")
    el = pkg(c, 690, 640, "elders", w=140, h=70)
    au = pkg(c, 950, 640, "auth", w=140, h=70)
    plat = frame(c, 40, 780, 1130, 150, "modules nền tảng")
    P = {n: pkg(c, x, 830, n, w=140, h=70) for n, x in zip(["config", "audit", "jobs", "notifications", "files"], xs)}
    com = pkg(c, 70, 1010, "common", w=140, h=70)
    db = pkg(c, 430, 1010, "mongo_db", w=140, h=70)
    fcm = pkg(c, 610, 1010, "fcm", w=140, h=70)
    vol = pkg(c, 790, 1010, "file_storage", w=140, h=70)
    a = A
    cy = a["cameras"].cy
    # trong khối nghiệp vụ
    dep(c, [(a["cameras"].x + 140, cy), (a["events"].x, cy)])
    dep(c, [(a["events"].x + 140, cy), (a["incidents"].x, cy)], both=True)
    dep(c, [(a["incidents"].x + 140, cy), (a["bands"].x, cy)], both=True)
    dep(c, [(a["billing"].x, cy), (a["bands"].x + 140, cy)])
    dep(c, [(a["billing"].x + 140, cy), (a["homecare"].x, cy)], both=True)
    dep(c, [(180, a["cameras"].y), (180, 290), (540, 290), (540, a["incidents"].y)])
    bot = a["cameras"].y + a["cameras"].h
    dep(c, [top(hl, 500), (500, bot)])
    dep(c, [(hl.x, hl.cy), (a["events"].cx, hl.cy), (a["events"].cx, bot)])
    dep(c, [(hl.x + hl.w, hl.cy), (a["bands"].cx, hl.cy), (a["bands"].cx, bot)])
    dep(c, [(860, a["billing"].y), (860, pay.y + pay.h)])
    # giữa các khối
    dep(c, [(adm.cx, adm.y + adm.h), (adm.cx, 274)])
    dep(c, [(adm.x + adm.w, 185), (1205, 185), (1205, plat.cy), (plat.x + plat.w, plat.cy)])
    dep(c, [(adm.x + adm.w, 200), (1190, 200), (1190, core.cy), (core.x + core.w, core.cy)])
    dep(c, [(el.cx, 550), (el.cx, el.y - TAB_H if el.cx <= el.tx else el.y)])
    dep(c, [(el.x + el.w, el.cy), (au.x, el.cy)])
    dep(c, [(300, 550), (300, plat.y)])
    dep(c, [(905, 740), (905, plat.y)])
    dep(c, [(com.cx, 970), top(com, com.cx)])
    dep(c, [(com.x + com.w, com.cy), (db.x, com.cy)])
    dep(c, [(P["notifications"].cx, P["notifications"].y + P["notifications"].h), top(fcm, P["notifications"].cx)])
    dep(c, [(P["files"].cx, P["files"].y + P["files"].h), top(vol, P["files"].cx)])
    crop_save(c, "pkg_2_backend", 1250, 1100)


# ---------------------------------------------------------------- nội dung tài liệu
def idx_summary(name):
    out = []
    for c, keys, opts in INDEXES:
        if c != name: continue
        k = keys.strip("{} ").replace(": 1", "").replace(": -1", " desc").replace(': "text"', " (text)")
        tags = []
        if "unique" in opts: tags.append("unique")
        if "partialFilterExpression" in opts: tags.append("một phần")
        if "expireAfterSeconds" in opts: tags.append("TTL")
        out.append(f"({k})" + (f" {', '.join(tags)}" if tags else ""))
    if name == "vitals_minute":
        out.append("time-series (timeField t, metaField elderId), hết hạn theo CFG-17")
    return "; ".join(out) if out else "chỉ _id"


def table_rows():
    rows, groups, i = [], [], 0
    for k, (gid, gname) in enumerate(GROUPS, 1):
        groups.append(len(rows)); rows.append([f"Nhóm {k} – {gname}"])
        for n, d in COLL.items():
            if d["group"] != gid: continue
            i += 1
            fks = [f"{f} (→ {r})" + ("" if kind == "fk" else ", tùy chọn")
                   for f, _, kind, r in d["fields"] if kind in ("fk", "fknull")]
            fields = ", ".join(f for f, _, _, _ in d["fields"] if f != "_id")
            rows.append([f"{i:02d}", n, d["description"] + f" Module: {d['module']}."
                         + "\n- Fields: " + fields
                         + "\n- Primary keys: _id"
                         + "\n- Foreign keys: " + ("; ".join(fks) if fks else "không có")
                         + "\n- Indexes: " + idx_summary(n)])
    return rows, groups


def sql_lines():
    out = ["// Collection time-series cho chỉ số theo phút (CFG-17 = 90 ngày)",
           'db.createCollection("vitals_minute", { timeseries: { timeField: "t", metaField: "elderId",',
           '  granularity: "minutes" }, expireAfterSeconds: 90 * 86400 })', ""]
    cur = None
    for gid, gname in GROUPS:
        out.append(f"// {gid} – {gname}")
        for c, keys, opts in INDEXES:
            if COLL[c]["group"] != gid: continue
            out.append(f"db.{c}.createIndex({keys}" + (f", {opts})" if opts else ")"))
        out.append("")
    out += ["// Ví dụ truy vấn Mongoose dùng các chỉ mục trên",
            "Case.findOneAndUpdate({ _id: caseId, status: { $in: ['WAITING', 'ESCALATED'] } },",
            "  { $set: { status: 'IN_PROGRESS', handlerId: me, takenAt: new Date() } }, { new: true })  // nhận ca",
            "Event.find({ elderId, detectedAt: { $gte: from, $lt: to } }).sort({ detectedAt: -1 })  // lịch sử sự kiện",
            "Payment.findOneAndUpdate({ orderCode, status: { $in: ['PENDING', 'EXPIRED'] } },",
            "  { $set: { status: 'PAID', paidAt: new Date(), providerTxnId } })  // IPN idempotent"]
    return out


DB_INTRO = ("CSDL vận hành là MongoDB 8.0 (replica set 1 node rs0 để dùng transaction), gồm 35 collection; mỗi \"table\" "
            "trong tài liệu này là một collection. Sơ đồ được tách thành 7 hình theo nhóm nghiệp vụ (g1–g7, trùng với "
            "nhóm module backend); collection thuộc nhóm khác được vẽ thu gọn (đầu bảng màu xám, chỉ khóa và vài trường) "
            "để nối quan hệ.")
DB_LEGEND = [
    "Ký hiệu: chìa khóa vàng = khóa chính _id; thoi đỏ đặc = khóa ngoại (ObjectId tham chiếu) bắt buộc; thoi đỏ rỗng = khóa ngoại "
    "tùy chọn; thoi xanh đặc = trường bắt buộc; thoi rỗng = trường tùy chọn.",
    "Quan hệ chân chim nét đứt: hai vạch = đúng một; vòng tròn + vạch = 0..1; vòng tròn + chân chim = 0..nhiều. Mỗi cặp "
    "collection vẽ một đường (gộp các khóa ngoại cùng trỏ tới một collection); khóa ngoại trỏ tới hai collection (vd "
    "ownerId → users | cms_users) vẽ đủ hai đường. MongoDB không có ràng buộc khóa ngoại — toàn vẹn tham chiếu được kiểm tra "
    "ở service, unique index và transaction.",
    "Kiểu dữ liệu theo Mongoose: ObjectId; String(n) = chuỗi tối đa n ký tự; String(enum) = chuỗi theo tập mã trạng thái; "
    "Int32; Double; Boolean; Date (UTC); Object; Array; Mixed; EncryptedString / EncryptedJson = trường mã hóa AES-256-GCM "
    "ở tầng ứng dụng (không truy vấn, không đánh chỉ mục).",
    "Mọi collection có thêm createdAt, updatedAt (Mongoose timestamps) — không vẽ lại trong sơ đồ. Collection có TTL index "
    "(refresh_tokens, invite_codes, pair_codes, live_sessions, alarm_deliveries, access_logs, jobs) tự xóa bản ghi hết hạn.",
]
SQL_INTRO = ("Lệnh khởi tạo tương đương DDL viết bằng MongoDB shell (mongosh); backend khai báo cùng các chỉ mục này trong "
             "schema Mongoose (schema.index(...)) và tạo khi khởi động. Cuối khối là vài truy vấn Mongoose tiêu biểu.")

PKG_INTRO = ("Hệ thống theo kiến trúc modular monolith + 1 dịch vụ AI tách riêng (HLD §1): một app Flutter (1 APK, hai chế độ "
             "NCT / người thân), Web CMS React cho 3 vai trò, backend NestJS chia 15 module theo miền dùng chung 1 CSDL "
             "MongoDB, dịch vụ AI Python phát hiện ngã từ camera và MediaMTX chuyển luồng camera sang HLS. Mũi tên nét đứt là "
             "quan hệ phụ thuộc (package nguồn sử dụng package đích).")
PKG_CAP1 = "Hình: Package diagram tổng thể hệ thống ElderCare"
PKG_CAP2 = ("Hình: Package diagram backend NestJS — mũi tên xuất phát từ / trỏ tới khung = áp dụng cho mọi module trong khung; "
            "mũi tên hai đầu = phụ thuộc hai chiều (forwardRef); chi tiết ở bảng Package descriptions")
PKG_ROWS = [
    ["Tổng thể hệ thống"],
    ["mobile_app", "App ElderCare (Flutter 3.50, Android, apps/mobile, 1 APK): chế độ chọn lúc chạy — không có phiên người thân "
                   "là Chế độ NCT, đăng nhập là Chế độ người thân; đăng xuất trở về Chế độ NCT. Gồm 4 package con bên dưới."],
    ["elder_mode", "Chế độ NCT (lib/elder_mode, E01–E07): chờ gắn máy (hiện QR + mã chữ), NCT đồng ý, kiểm tra quyền, màn chính "
                   "(nút SOS, trạng thái vòng tay, \"người hỗ trợ đang đến\"), \"Tôi ổn\"/SOS/\"Trung tâm đang xử lý\", Cài đặt có PIN, "
                   "kết nối vòng tay; gọi SOS bằng SIM. Phụ thuộc: shared."],
    ["family_mode", "Chế độ người thân (lib/family_mode, F01–F29): tài khoản, hồ sơ NCT, quét QR gắn máy, người thân, liên hệ SOS, "
                    "camera và xem trực tiếp, báo động, sự kiện và tiến trình ca, thống kê, gói & thanh toán (mở trang VNPay/MoMo "
                    "theo payUrl do backend trả), chỉ số & vòng tay, hồ sơ sức khỏe, thẻ y tế, báo cáo tuần, chăm sóc tại nhà. "
                    "Phụ thuộc: shared, mediamtx (phát HLS)."],
    ["background", "Dịch vụ nền Chế độ NCT (lib/background, foreground service) chạy khi máy đã gắn, độc lập giao diện: phát hiện "
                   "ngã bằng gia tốc kế (CFG-09/10), giữ BLE với vòng tay, gom chỉ số theo phút, đánh giá ngưỡng CFG-11..13 cục bộ, "
                   "hàng đợi offline 24 giờ (SQLite mã hóa). Phụ thuộc: shared, eldercare_band."],
    ["shared", "Phần dùng chung (lib/shared): API client (dio), model, lưu khóa thiết bị/token, router push theo audience, Socket.IO "
               "client (/family), theme, chuông toàn màn hình. Phụ thuộc: backend (HTTPS REST), fcm (firebase_messaging)."],
    ["eldercare_band", "Vòng tay ElderCare (firmware/band — nRF52840 SuperMini + MAX30102 + MPU6050, Arduino core nRF52/Bluefruit): "
                       "phát nhịp tim, SpO2, pin, trạng thái đeo, cảnh báo ngã, phút vận động qua BLE GATT; nhận CFG-09/10 qua đặc "
                       "tính config. Không kết nối Internet."],
    ["cms_web", "Web CMS (cms/, React 19 + Vite 8 + Ant Design 5 + TanStack Query + socket.io-client), C01–C16 cho 3 vai trò "
                "ADMIN, STAFF, SPECIALIST; build ra file tĩnh do backend phục vụ. Phụ thuộc: backend (/api/v1/admin/*, Socket.IO "
                "namespace /admin), mediamtx (nhân viên xem camera khi có ca mở)."],
    ["backend", "Ứng dụng NestJS 11 + Mongoose 8 + socket.io 4 (backend/): REST API cho app, CMS, dịch vụ AI và cổng thanh toán; "
                "Socket.IO gateway; nghiệp vụ, phân quyền, hẹn giờ bền vững, push, lưu tệp. Gồm 15 module (phần Backend NestJS "
                "bên dưới). Phụ thuộc: mongo_db, file_storage, fcm, vnpay_momo."],
    ["ai_service", "Dịch vụ AI phát hiện ngã (ai/, Python 3.12, PyTorch cu128, YOLO26-pose, OpenCV): đọc RTSP từng camera ≥ 5 fps, "
                   "pose + quy tắc CFG-03/04, bộ đệm vòng 10 giây, cắt ảnh + clip, gửi sự kiện, trạng thái camera và heartbeat; "
                   "không có CSDL. Gồm main.py, config_sync.py, camera_worker.py, detector.py, fall_rules.py, clip_writer.py, "
                   "reporter.py. Phụ thuộc: ip_camera (RTSP), backend (REST nội bộ /internal/*, X-Service-Token)."],
    ["mediamtx", "MediaMTX 1.x (deploy/): chuyển RTSP → HLS theo yêu cầu khi người thân hoặc nhân viên đang xử lý ca mở xem trực "
                 "tiếp (FR-16). Phụ thuộc: ip_camera, backend (hook xác thực POST /internal/live-auth)."],
    ["ip_camera", "Camera IP của gia đình (RTSP trong LAN, ≤ 4 camera/NCT); không mở cổng ra Internet."],
    ["mongo_db", "MongoDB 8.0, replica set 1 node rs0: 35 collection mô tả ở phần Database Design."],
    ["file_storage", "Docker volume /data/files: ảnh/clip sự kiện mã hóa AES-256-GCM; chỉ tải qua GET /files/{fileId} có kiểm tra "
                     "quyền; tự xóa sau CFG-07."],
    ["fcm", "Firebase Cloud Messaging HTTP v1 (firebase-admin ở backend, firebase_messaging ở app): push ALARM / NOTI / STATUS / "
            "dữ liệu im lặng; payload chỉ chứa mã sự kiện/ca, không chứa dữ liệu sức khỏe."],
    ["vnpay_momo", "Cổng thanh toán VNPay (sandbox, vnp_Version 2.1.0) và MoMo (test, API v2): backend tạo đơn/payUrl, app mở "
                   "trang thanh toán, cổng gọi IPN về backend; chỉ mở khóa Premium khi IPN đúng chữ ký và số tiền."],
    ["Backend NestJS"],
    ["auth", "Đăng ký, đăng nhập, refresh/thu hồi phiên, đổi mật khẩu người thân; đăng nhập CMS + TOTP cho 3 vai trò; khóa thiết "
             "bị máy NCT; ghi đồng ý (AuthService, CmsAuthService, DeviceAuthService, ConsentsService). Collection: users, cms_users, "
             "refresh_tokens, consents. Phụ thuộc: config, audit."],
    ["elders", "Hồ sơ NCT, gắn máy bằng QR, liên kết và mời người thân, liên hệ SOS, trạng thái máy NCT (EldersService, "
               "PairingService, LinksService, SosContactsService, ElderStatusService). Collection: elders, elder_devices, "
               "elder_links, invite_codes, pair_codes, sos_contacts. Phụ thuộc: auth, notifications, audit."],
    ["cameras", "Camera: kiểm tra kết nối, thêm/sửa/xóa, tạm dừng, vô hiệu hóa, trạng thái từ ai, xem trực tiếp cho người thân và "
                "nhân viên đang xử lý ca (CamerasService, LiveViewService). Collection: cameras, live_sessions. Phụ thuộc: elders, "
                "events, incidents, notifications, audit."],
    ["events", "Sự kiện ngã / chỉ số / SOS, gộp nguồn (CFG-05), đếm ngược \"Tôi ổn\", báo động lặp chuông, xác nhận và đóng "
               "(Free), thống kê (EventsService, AlarmService, MergeService). Collection: events, alarm_deliveries. Phụ thuộc: "
               "elders, incidents, jobs, notifications, files, config."],
    ["incidents", "Trung tâm theo dõi: ca sự cố, hàng chờ, nhận ca nguyên tử, leo thang, tư vấn chuyên viên, điều đội, ca trực, đội "
                  "hiện trường, bảng theo dõi realtime (CasesService, DispatchService, DutyService, FieldTeamsService, MonitorService). "
                  "Collection: incident_cases, dispatches, field_teams, duty_shifts. Phụ thuộc: events, elders, bands, "
                  "notifications, audit."],
    ["bands", "Kho vòng tay, gán/thu hồi, ghép BLE từ máy NCT, trạng thái kết nối/đeo/pin, nhận lô chỉ số, chỉ số realtime và lịch "
              "sử, tổng hợp theo giờ (BandsService, VitalsService). Collection: bands, vitals_minute, vitals_hour. Phụ thuộc: "
              "elders, notifications, config, incidents (gateway)."],
    ["billing", "Gói cước, tạo đơn VNPay/MoMo, xử lý IPN, kích hoạt/gia hạn/hết hạn Premium, hoàn tiền thủ công (PlansService, "
                "PaymentsService, SubscriptionsService, VnpayGateway, MomoGateway). Collection: plans, subscriptions, payments. "
                "Phụ thuộc: elders, homecare, bands, admin (phân công), jobs, notifications, vnpay_momo."],
    ["health", "Hồ sơ sức khỏe, thẻ y tế khẩn cấp, báo cáo tuần tự sinh, nhận xét và phát hành, quyền xem dữ liệu sức khỏe trên CMS "
               "(HealthProfileService, CardService, WeeklyReportsService, HealthAccessService). Collection: health_profiles, "
               "weekly_reports. Phụ thuộc: elders, bands, events, incidents, notifications, audit."],
    ["homecare", "Chăm sóc tại nhà: hạn mức lượt miễn phí, đặt/hủy lượt, tạo lượt từ thanh toán, xếp lịch và ghi kết quả "
                 "(HomeVisitsService). Collection: home_visits. Phụ thuộc: elders, billing (giá), admin (danh mục), notifications."],
    ["admin", "API quản trị CMS: nhân sự CMS, người dùng, hồ sơ NCT (chỉ metadata), phân công phụ trách, danh mục, báo cáo CSV "
              "(CmsUsersService, AdminUsersService, AdminEldersService, AssignmentsService, CatalogService, ReportsService). "
              "Collection: catalog_items, assignments. Phụ thuộc: mọi module khác (qua service export)."],
    ["config", "Tham số CFG-01..31, cache RAM, lịch sử thay đổi (ConfigService). Collection: configs, config_history. "
               "Không phụ thuộc module khác."],
    ["audit", "Ghi và tra cứu nhật ký truy cập dữ liệu nhạy cảm (AuditService). Collection: access_logs. Không phụ thuộc module khác."],
    ["jobs", "Hẹn giờ bền vững: lên lịch/hủy job, bộ chạy quét mỗi 2 giây, registry handler theo type (JobsService, JobRunner, "
             "JobHandlers). Collection: jobs. Không phụ thuộc module khác."],
    ["notifications", "Gửi push ALARM/NOTI/STATUS, đăng ký/xóa FCM token, Socket.IO gateway namespace /admin và /family "
                      "(PushService, RealtimeGateway). Collection: push_tokens. Phụ thuộc: fcm (firebase-admin), socket.io."],
    ["files", "Lưu tệp có mã hóa, mở giải mã có kiểm tra quyền, xóa (FilesService). Collection: files. Phụ thuộc: file_storage."],
    ["common", "Thành phần dùng chung của backend: JwtAuthGuard, CmsJwtGuard, CmsRolesGuard, DeviceKeyGuard, ServiceTokenGuard, "
               "ElderAccessGuard, PremiumGuard, HealthDataGuard, OnDutyGuard, ValidationPipe, envelope lỗi, kiểu EncryptedString / "
               "EncryptedJson, kết nối Mongoose. Phụ thuộc: mongo_db."],
]
NAMING = [
    "Backend chia module theo nghiệp vụ (package-by-feature); mỗi module gồm *.module.ts, *.controller.ts (REST; controller CMS "
    "tách riêng admin-*.controller.ts), *.service.ts, schemas/*.schema.ts (Mongoose), dto/*.dto.ts. Tên class PascalCase theo "
    "vai trò: CasesService, PaymentsService, CmsJwtGuard… Module khác chỉ được gọi service đã export, không đọc thẳng collection "
    "của module khác.",
    "Phân lớp trong module: controller (validate DTO) / gateway (chỉ ở notifications) → service (nghiệp vụ, trạng thái) → model "
    "Mongoose inject trực tiếp; phân quyền ở Guard trước controller.",
    "Collection đặt tên snake_case số nhiều tiếng Anh; trường camelCase; khóa _id: ObjectId, tham chiếu <thucThe>Id; "
    "giá trị enum là mã tiếng Anh viết hoa (COUNTDOWN, WAITING, PAID…).",
    "App ở apps/mobile (1 app, định danh vn.eldercare.app): lib/elder_mode, lib/family_mode, lib/background, lib/shared; "
    "định dạng dart format + flutter_lints.",
    "CMS ở cms/ (React + TypeScript, ESLint + Prettier); dịch vụ AI ở ai/ (Python, ruff); firmware vòng tay ở firmware/band/; "
    "cấu hình triển khai (docker-compose, MediaMTX) ở deploy/.",
]


def add_db(doc, h_schema, h_desc, lv):
    K.H(doc, h_schema, lv)
    K.P(doc, DB_INTRO)
    K.bullets(doc, DB_LEGEND)
    for k, (f, gid) in enumerate(ERD_FILES, 1):
        names = ", ".join(n for n, d in COLL.items() if d["group"] == gid)
        K.image(doc, f"{DIA}/{f}.png", width_cm=16, caption=f"Hình: ERD nhóm {k} – {GNAME[gid]} ({names})")
    K.H(doc, h_desc, lv)
    rows, groups = table_rows()
    K.table(doc, ["No", "Table", "Description"], rows, widths_cm=[1.0, 3.4, 11.6], group_rows=groups)
    K.P(doc, "SQL Commands", bold=True)
    K.P(doc, SQL_INTRO)
    K.code(doc, sql_lines(), size=8)


def add_pkg(doc):
    K.P(doc, PKG_INTRO)
    K.image(doc, f"{DIA}/pkg_1_system.png", width_cm=16, caption=PKG_CAP1)
    K.image(doc, f"{DIA}/pkg_2_backend.png", width_cm=15, caption=PKG_CAP2)
    K.P(doc, "Package descriptions")
    rows, groups, i = [], [], 0
    for r in PKG_ROWS:
        if len(r) == 1:
            groups.append(len(rows)); rows.append(r)
        else:
            i += 1; rows.append([f"{i:02d}"] + r)
    K.table(doc, ["No", "Package", "Description"], rows, widths_cm=[1.0, 3.2, 11.8], group_rows=groups)
    K.P(doc, "Quy ước đặt tên package / class:")
    K.bullets(doc, NAMING)


def build_docs():
    d = K.open_template("Template2_RDS_Document.docx"); K.clear_body(d)
    K.H(d, "3. System High Level Design", 2)
    K.H(d, "3.1 Database Design", 3)
    add_db(d, "a. Database Schema", "b. Table Descriptions", 4)
    K.H(d, "3.2 Code Packages", 3)
    add_pkg(d)
    d.save(ROOT + "/parts/rds_1_hld.docx")
    d = K.open_template("Template3_SDS_Document.docx"); K.clear_body(d)
    K.H(d, "I. Overview", 1)
    K.H(d, "1. Code Packages", 2)
    add_pkg(d)
    K.H(d, "2. Database Design", 2)
    add_db(d, "a. Database Schema", "b. Table Description", 3)
    d.save(ROOT + "/parts/sds_1_overview.docx")
    print("saved docx")


def clean_old():
    for n in OLD_OUTPUTS:
        for f in glob.glob(f"{DIA}/{n}.*"):
            os.remove(f); print("removed", f)


if __name__ == "__main__":
    what = sys.argv[1:] or ["erd", "pkg", "doc"]
    if "erd" in what: clean_old()
    for g in ("g1", "g2", "g3", "g4", "g5", "g6", "g7"):
        if "erd" in what or g in what: globals()["erd_" + g]()
    if "pkg" in what: pkg_system(); pkg_backend()
    if "doc" in what: build_docs()
