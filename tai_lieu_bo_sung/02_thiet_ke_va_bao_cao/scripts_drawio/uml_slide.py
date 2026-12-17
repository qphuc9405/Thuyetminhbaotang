"""Bộ biểu đồ UML bản dành cho slide: chữ to, mỗi trang vừa khung 16:9 (tách các biểu đồ dày thành nhiều trang)."""
from html import escape
from PIL import ImageFont

LS = "/usr/share/fonts/truetype/liberation/"
FA = ImageFont.truetype(LS + "LiberationSans-Regular.ttf", 17)   # thuộc tính / phương thức
FN = ImageFont.truetype(LS + "LiberationSans-Bold.ttf", 19)      # tên lớp
LH = 22                                                           # cao 1 dòng
NAVY = "#2F2C7C"
C_ENT, C_JSON, C_SES, C_PLAN = ("#EEF2FF", "#4F46E5"), ("#ECFDF5", "#0F766E"), ("#FFF7ED", "#C2410C"), ("#F5F3FF", "#7C3AED")
C_FE, C_BE, C_EXT = ("#EFF6FF", "#1D4ED8"), ("#F0FDF4", "#15803D"), ("#F3F4F6", "#4B5563")


class Page:
    def __init__(self, name, w, h):
        self.name, self.w, self.h, self.cells, self.n = name, w, h, [], 0
        self.pos = {}

    def nid(self, p="c"):
        self.n += 1
        return f"{p}{self.n}"

    def v(self, value, style, x, y, w, h, cid=None, front=False):
        cid = cid or self.nid()
        c = (f'<mxCell id="{cid}" value="{escape(value, quote=True)}" style="{style}" vertex="1" parent="1">'
             f'<mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
        self.cells.insert(0, c) if front else self.cells.append(c)
        self.pos[cid] = (x, y, w, h)
        return cid

    def e(self, src, dst, style, value="", pts=(), sp=None, tp=None, labels=()):
        cid = self.nid("e")
        s = f' source="{src}"' if src else ""
        t = f' target="{dst}"' if dst else ""
        geo = ""
        if sp:
            geo += f'<mxPoint x="{sp[0]:.0f}" y="{sp[1]:.0f}" as="sourcePoint"/>'
        if tp:
            geo += f'<mxPoint x="{tp[0]:.0f}" y="{tp[1]:.0f}" as="targetPoint"/>'
        if pts:
            geo += '<Array as="points">' + "".join(f'<mxPoint x="{x:.0f}" y="{y:.0f}"/>' for x, y in pts) + "</Array>"
        self.cells.append(f'<mxCell id="{cid}" value="{escape(value, quote=True)}" style="{style}" edge="1" parent="1"{s}{t}>'
                          f'<mxGeometry relative="1" as="geometry">{geo}</mxGeometry></mxCell>')
        for pos, text, dx, dy in labels:
            self.cells.append(f'<mxCell id="{self.nid("l")}" value="{escape(text)}" style="edgeLabel;html=1;resizable=0;fontSize=15;labelBackgroundColor=#FFFFFF;" '
                              f'vertex="1" connectable="0" parent="{cid}"><mxGeometry x="{pos}" relative="1" as="geometry">'
                              f'<mxPoint x="{dx}" y="{dy}" as="offset"/></mxGeometry></mxCell>')
        return cid

    # toạ độ tiện dụng
    def cx(self, c): x, y, w, h = self.pos[c]; return x + w / 2
    def cy(self, c): x, y, w, h = self.pos[c]; return y + h / 2
    def top(self, c): return self.pos[c][1]
    def bot(self, c): x, y, w, h = self.pos[c]; return y + h
    def left(self, c): return self.pos[c][0]
    def right(self, c): x, y, w, h = self.pos[c]; return x + w

    def xml(self, idx):
        return (f'<diagram name="{escape(self.name)}" id="s{idx}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" guides="1" '
                f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0">'
                '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells) + "</root></mxGraphModel></diagram>")


def EX(ex, ey, nx, ny):
    return f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;entryX={nx};entryY={ny};entryDx=0;entryDy=0;"


def title(pg, text, sub=""):
    pg.v(f'<b style="font-size:34px;color:{NAVY}">{escape(text)}</b>' + (f'<br><span style="font-size:19px;color:#555">{escape(sub)}</span>' if sub else ""),
         "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;", 30, 14, pg.w - 60, 80)


# ============================================================ lớp
def measure(name, attrs, methods, stereo):
    lines = list(attrs) + list(methods or [])
    w = max([FA.getlength(l) for l in lines] + [FN.getlength(name) + 12, FA.getlength(f"«{stereo}»") if stereo else 0]) + 28
    h = 34 + (20 if stereo else 0) + LH * len(attrs) + 12 + ((LH * len(methods) + 12) if methods is not None else 0)
    return w, h


def klass(pg, name, attrs, methods, x, y, col, stereo=None, dashed=False):
    head = (f'<p style="margin:0;margin-top:5px;text-align:center;font-size:15px;color:#555">«{escape(stereo)}»</p>' if stereo else "") + \
           f'<p style="margin:0;margin-top:{2 if stereo else 7}px;text-align:center;font-size:19px;"><b>{escape(name)}</b></p>'
    body = '<hr size="1" style="border-style:solid;"/><p style="margin:0;margin-left:8px;line-height:1.25;">' + "<br/>".join(escape(a) for a in attrs) + "</p>"
    if methods is not None:
        body += '<hr size="1" style="border-style:solid;"/><p style="margin:0;margin-left:8px;line-height:1.25;">' + "<br/>".join(escape(m) for m in methods) + "</p>"
    w, h = measure(name, attrs, methods, stereo)
    st = (f"verticalAlign=top;align=left;overflow=fill;html=1;whiteSpace=wrap;fontSize=17;fillColor={col[0]};strokeColor={col[1]};strokeWidth=2;"
          + ("dashed=1;" if dashed else ""))
    return pg.v(head + body, st, x, y, w, h)


def grid(pg, rows, x0, y0, colgap, rowgap, valign="top"):
    """rows: list hàng; mỗi ô là dict(key, name, attrs, methods, col, stereo, dashed) hoặc None. Trả về dict key → id."""
    ncol = max(len(r) for r in rows)
    sz = [[measure(s["name"], s["attrs"], s.get("methods"), s.get("stereo")) if s else (0, 0) for s in r] + [(0, 0)] * (ncol - len(r)) for r in rows]
    cw = [max(sz[r][c][0] for r in range(len(rows))) for c in range(ncol)]
    rh = [max(sz[r][c][1] for c in range(ncol)) for r in range(len(rows))]
    out, y = {}, y0
    for r, row in enumerate(rows):
        x = x0
        for c in range(ncol):
            s = row[c] if c < len(row) else None
            if s:
                w, h = sz[r][c]
                yy = y + (rh[r] - h) / 2 if valign == "middle" else y + s.get("dy", 0)
                out[s["key"]] = klass(pg, s["name"], s["attrs"], s.get("methods"), x + (cw[c] - w) / 2 + s.get("dx", 0), yy, s["col"], s.get("stereo"), s.get("dashed", False))
            x += cw[c] + colgap
        y += rh[r] + rowgap
    return out


def package_bg(pg, label, ids, col, pad=26, top=46):
    xs = [pg.pos[i] for i in ids]
    x1 = min(p[0] for p in xs) - pad
    y1 = min(p[1] for p in xs) - top
    x2 = max(p[0] + p[2] for p in xs) + pad
    y2 = max(p[1] + p[3] for p in xs) + pad
    pg.v(label, f"shape=folder;tabWidth=260;tabHeight=30;tabPosition=left;html=1;fontStyle=1;fontSize=18;verticalAlign=top;align=left;spacingLeft=12;spacingTop=3;"
                f"fillColor={col[0]};strokeColor={col[1]};fontColor={col[1]};opacity=55;", x1, y1, x2 - x1, y2 - y1, front=True)


def S(key, name, attrs, methods=None, col=C_ENT, stereo="entity", **kw):
    return dict(key=key, name=name, attrs=attrs, methods=methods, col=col, stereo=stereo, **kw)


LBL = "fontSize=15;labelBackgroundColor=#FFFFFF;"
ASSOC = "endArrow=none;html=1;rounded=0;strokeColor=#374151;strokeWidth=2;" + LBL
COMPO = "endArrow=none;startArrow=diamond;startFill=1;startSize=16;html=1;rounded=0;strokeColor=#374151;strokeWidth=2;" + LBL
AGGR = "endArrow=none;startArrow=diamond;startFill=0;startSize=16;html=1;rounded=0;strokeColor=#374151;strokeWidth=2;" + LBL
DEP = "endArrow=open;endSize=12;dashed=1;html=1;rounded=0;strokeColor=#6B7280;strokeWidth=1.8;" + LBL
NAV = "endArrow=open;endSize=12;html=1;rounded=0;strokeColor=#374151;strokeWidth=2;" + LBL
HTTP = "endArrow=open;endSize=12;dashed=1;html=1;strokeColor=#1D4ED8;strokeWidth=2.2;fontColor=#1D4ED8;" + LBL
O = "edgeStyle=orthogonalEdgeStyle;"
EXS = f"rounded=1;whiteSpace=wrap;html=1;fillColor={C_EXT[0]};strokeColor={C_EXT[1]};strokeWidth=2;fontSize=17;"


def mult(a, b, sa=(14, -12), sb=(14, -12)):
    return [(-1, a, *sa), (1, b, *sb)]


pages = []

# ------------------------------------------------------------ A. Lớp – kho tư liệu (SQLite)
p = Page("Lớp 1 – Kho tư liệu (SQLite)", 1720, 960)
title(p, "Biểu đồ lớp (1/3) – Kho tư liệu trong SQLite", "Sách, bài báo được OCR theo trang, cắt thành đoạn (Chunk) để chatbot truy hồi; ảnh, sự kiện, chủ đề liên kết về nguồn.")
k = grid(p, [
    [S("topic", "Topic", ["+ topic_id: str «PK»", "+ order: int", "+ title_vi / en / zh", "+ chapter_ids: list"]),
     S("chap", "Chapter", ["+ chapter_id: str «PK»", "+ order: int", "+ title_vi / en / zh", "+ printed_start: int", "+ printed_end: int"]),
     S("src", "Source", ["+ source_id: str «PK»", "+ title: str", "+ author: str", "+ source_type: str", "+ url: str", "+ verification_status"]),
     S("chunk", "Chunk", ["+ chunk_id: str «PK»", "+ source_id «FK»", "+ printed_page: int", "+ content: text", "+ image_ids: list", "+ keywords: list"])],
    [S("event", "Event", ["+ event_id: str «PK»", "+ date_iso: str", "+ title_vi / en / zh", "+ source_id «FK»", "+ topic_ids: list"]),
     S("page", "Page", ["+ id: int «PK»", "+ source_id «FK»", "+ chapter_id «FK»", "+ printed_page: int", "+ ocr_text: text"]),
     S("rel", "Relation", ["+ id: int «PK»", "+ from_type, from_id", "+ to_type, to_id", "+ relation: str"]),
     S("image", "Image", ["+ image_id: str «PK»", "+ source_id: str", "+ title (vi / en / zh)", "+ image_path: str", "+ rights_status: str"])],
], 70, 160, 110, 110)
p.e(k["topic"], k["chap"], ASSOC, "bao gồm", labels=mult("0..*", "1..*", (10, -14), (-10, -14)))
p.e(k["src"], k["chap"], ASSOC, "gồm", labels=mult("1", "1..*", (-8, -14), (10, -14)))
p.e(k["src"], k["chunk"], ASSOC, "cắt thành", labels=mult("1", "0..*", (8, -14), (-12, -14)))
p.e(k["event"], k["topic"], ASSOC, "thuộc", labels=mult("0..*", "0..*", (20, 10), (20, -10)))
p.e(k["chap"], k["page"], ASSOC, labels=mult("0..1", "0..*", (20, 10), (20, -10)))
p.e(k["src"], k["page"], ASSOC + EX(0, 0.92, 0.92, 0), labels=mult("1", "0..*", (-10, 10), (18, -6)))
p.e(k["chunk"], k["image"], ASSOC, "minh hoạ", labels=mult("0..*", "0..*", (20, 10), (20, -10)))
p.e(k["rel"], k["image"], DEP, "liên kết")
p.e(k["rel"], k["chunk"], DEP + EX(1, 0.15, 0, 0.9))
yl = p.top(k["src"]) - 26
p.e(k["src"], k["event"], ASSOC + O + EX(0.5, 0, 0, 0.5), "làm căn cứ", pts=[(p.cx(k["src"]), yl), (40, yl), (40, p.cy(k["event"]))], labels=mult("1", "0..*", (12, -4), (-16, -12)))
pages.append(p)

# ------------------------------------------------------------ B. Lớp – nội dung JSON
p = Page("Lớp 2 – Nội dung trưng bày (JSON)", 1720, 900)
title(p, "Biểu đồ lớp (2/3) – Nội dung trưng bày trong zones.json", "Nhà trưng bày 4 chủ đề: mỗi hiện vật có lời kể 3 ngôn ngữ (L3 = vi, en, zh), ảnh tư liệu và trích dẫn trỏ về nguồn.")
k = grid(p, [
    [S("hall", "TopicsHall", ["+ background: str", "+ width, height: int", "+ intro: Intro", "+ needs_label: L3"], col=C_JSON, stereo="JSON"),
     S("etop", "ExhibitTopic", ["+ id: str (topic-1..4)", "+ no: int", "+ title, subtitle: L3", "+ room: [x, y]", "+ focus: [x, y, zoom]"], col=C_JSON, stereo="JSON"),
     S("item", "TopicItem", ["+ id: str", "+ label: L3", "+ paragraphs: L3<list>", "+ images: list", "+ needs_source: bool", "+ needs_note: L3", "+ links: list"],
       col=C_JSON, stereo="JSON"),
     S("cite", "Citation", ["+ source_id: str", "+ printed_page: int", "+ anchor: str", "+ verified_anchor: bool"], col=C_JSON, stereo="JSON")],
    [None, None,
     S("img2", "Image", ["(xem biểu đồ lớp 1/3)"], col=C_ENT, stereo="entity – SQLite"),
     S("src2", "Source", ["(xem biểu đồ lớp 1/3)"], col=C_ENT, stereo="entity – SQLite")],
], 70, 170, 110, 120)
p.e(k["hall"], k["etop"], COMPO, labels=mult("1", "4", (6, -14), (-6, -14)))
p.e(k["etop"], k["item"], COMPO, labels=mult("1", "1..*", (6, -14), (-14, -14)))
p.e(k["item"], k["cite"], COMPO, labels=mult("1", "0..*", (6, -14), (-14, -14)))
p.e(k["item"], k["img2"], NAV, "ảnh tư liệu", labels=mult("0..*", "0..*", (22, 10), (22, -10)))
p.e(k["cite"], k["src2"], NAV, "trỏ tới", labels=mult("0..*", "1", (22, 10), (16, -10)))
p.v("<b>Ghi chú</b><br>• L3 = nội dung 3 ngôn ngữ { vi, en, zh }<br>• needs_source = true → giao diện gắn nhãn<br>&nbsp;&nbsp;“Cần bổ sung nguồn”<br>"
    "• verified_anchor: trích dẫn sách đã đối chiếu<br>&nbsp;&nbsp;với chữ OCR của đúng trang",
    "shape=note;size=18;whiteSpace=wrap;html=1;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=2;fontSize=17;align=left;verticalAlign=top;spacingLeft=12;spacingTop=6;",
    70, p.top(k["img2"]), 520, 190)
pages.append(p)

# ------------------------------------------------------------ C. Lớp – phiên & mở rộng
p = Page("Lớp 3 – Phiên chat & mở rộng", 1720, 960)
title(p, "Biểu đồ lớp (3/3) – Phiên chat, cache giọng đọc và phần mở rộng", "Nhóm tài khoản / vé điện tử là thiết kế dự kiến (viền nét đứt), chưa có trong mã nguồn.")
k = grid(p, [
    [S("msg", "ChatMessage", ["+ id: int «PK»", "+ session_id: str", "+ role: user | assistant", "+ content: text", "+ language: str", "+ created_at"], col=C_SES),
     S("user", "UserAccount", ["+ user_id: str «PK»", "+ email: str", "+ password_hash: str", "+ role: visitor | admin (tối đa 2)", "+ created_at"], col=C_PLAN, dashed=True),
     S("ttype", "TicketType", ["+ type_id: str «PK»", "+ name: str", "+ price: int", "+ valid_days: int"], col=C_PLAN, dashed=True)],
    [S("narr", "Narration", ["+ audio_id: str «PK» (hash)", "+ language: str", "+ voice_id: str", "+ path: str (mp3)", "+ status: str"], col=C_SES),
     S("order", "TicketOrder", ["+ order_id: str «PK»", "+ user_id «FK»", "+ total: int", "+ status: str", "+ created_at"], col=C_PLAN, dashed=True),
     S("etk", "ETicket", ["+ ticket_id: str «PK»", "+ order_id «FK»", "+ type_id «FK»", "+ qr_code: str", "+ status, checked_at"], ["+ check_in(): bool"],
       col=C_PLAN, dashed=True)],
], 90, 190, 170, 110)
package_bg(p, "Phiên & cache – SQLite", [k["msg"], k["narr"]], C_SES)
package_bg(p, "Mở rộng – tài khoản & vé (dự kiến)", [k["user"], k["ttype"], k["order"], k["etk"]], C_PLAN)
p.e(k["msg"], k["user"], ASSOC + "dashed=1;", "thuộc (dự kiến)", labels=mult("0..*", "0..1", (12, -14), (-14, -14)))
p.e(k["user"], k["order"], ASSOC, "đặt", labels=mult("1", "0..*", (14, 10), (20, -10)))
p.e(k["order"], k["etk"], COMPO, labels=mult("1", "1..*", (8, -14), (-14, -14)))
p.e(k["etk"], k["ttype"], ASSOC, "thuộc loại", labels=mult("0..*", "1", (22, -10), (14, 10)))
pages.append(p)

# ------------------------------------------------------------ D. Lớp thành phần – Frontend
p = Page("Thành phần 1 – Frontend", 1720, 1000)
title(p, "Biểu đồ lớp thành phần (1/2) – Frontend React", "App điều hướng các khu vực; MuseumTopics dựng nhà trưng bày; ChatDock hỏi đáp; AudioController phát thuyết minh.")
k = grid(p, [
    [S("nav", "useZoneNavigation", ["- phase: idle | zooming", "- zone: Zone"], ["+ openZone(zone)", "+ backHome()"], col=C_FE, stereo="hook"),
     S("app", "App", ["- lang: Lang", "- active: Zone"], ["+ openZone(zone)", "+ backHome()", "+ renderChat()"], col=C_FE, stereo="component"),
     S("chat", "ChatDock", ["- messages: ChatMessage[]", "- busy: bool"], ["+ send(text)", "+ openImage(i)"], col=C_FE, stereo="component"),
     S("lb", "Lightbox", ["- images: ChatImage[]", "- index: int"], ["+ next() / prev()", "+ close()"], col=C_FE, stereo="component")],
    [S("room", "RoomView", ["- hall: TopicsHall"], ["+ onTopic(id)", "+ onIntro(open)"], col=C_FE, stereo="component"),
     S("mt", "MuseumTopics", ["- route: Route"], ["+ openTopic(id, item)", "+ toRoom()"], col=C_FE, stereo="component"),
     None,
     S("mg", "MgClient", ["+ MG = '/mg'"], ["+ mgGet(path)", "+ mgChat(msg, lang, session)"], col=C_FE, stereo="module mg.ts")],
    [None,
     S("tv", "TopicView", ["- topic: ExhibitTopic", "- itemId: string"], ["+ onItem(id)", "+ step(d)"], col=C_FE, stereo="component"),
     S("audio", "AudioController", ["- status: idle | loading | playing", "- engine: eleven | browser"], ["+ speak(key, text, lang)", "+ stopAll()"],
       col=C_FE, stereo="module audio.ts"),
     None],
], 60, 130, 120, 70)
bk = p.v("«boundary»<br><b>Backend museum-guide</b><br>(qua Vite proxy /mg → :8077)", EXS.replace(C_EXT[0], C_BE[0]).replace(C_EXT[1], C_BE[1]),
         p.cx(k["mg"]) - 125, p.top(k["audio"]) + 10, 250, 90)
ws = p.v("«external»<br><b>Web Speech API</b> (giọng trình duyệt)", EXS, p.cx(k["audio"]) - 150, p.bot(k["audio"]) + 60, 300, 64)
p.e(k["app"], k["nav"], NAV, "dùng")
p.e(k["app"], k["chat"], COMPO)
p.e(k["chat"], k["lb"], COMPO)
p.e(k["app"], k["mt"], COMPO)
p.e(k["mt"], k["room"], COMPO)
p.e(k["mt"], k["tv"], COMPO)
p.e(k["mt"], k["mg"], DEP, "mgGet()")
ym = (p.bot(k["chat"]) + p.top(k["mg"])) / 2
p.e(k["chat"], k["mg"], DEP + O + EX(0.5, 1, 0.5, 0), "mgChat()", pts=[(p.cx(k["chat"]), ym), (p.cx(k["mg"]), ym)])
p.e(k["tv"], k["audio"], DEP, "speak() / stopAll()")
p.e(k["mg"], bk, HTTP, "/mg/api/zones, /mg/api/chat")
p.e(k["audio"], bk, HTTP + O + EX(1, 0.5, 0, 0.5), "/mg/api/narration")
p.e(k["audio"], ws, DEP, "dự phòng")
pages.append(p)

# ------------------------------------------------------------ E. Lớp thành phần – Backend
p = Page("Thành phần 2 – Backend", 1840, 1060)
title(p, "Biểu đồ lớp thành phần (2/2) – Backend FastAPI museum-guide", "3 nhóm API → các service → dữ liệu (SQLite, zones.json) và dịch vụ ngoài (Ollama, ElevenLabs).")
k = grid(p, [
    [S("zr", "ZoneRouter", ["GET /api/zones/{id}"], ["+ zone(id)", "+ image_file(id)"], col=C_BE, stereo="API"),
     None,
     S("repo", "Repository", [], ["+ recent_messages()", "+ save_message()"], col=C_BE, stereo="module"),
     None],
    [S("chr", "ChatRouter", ["POST /api/chat"], ["+ chat(req)"], col=C_BE, stereo="API"),
     S("rag", "RagService", ["- index, image_index, llm"], ["+ answer(msg, lang, history)", "- _pick_images()", "- _sources()"], col=C_BE, stereo="service"),
     S("llm", "LLMService", [], ["+ chat(messages)"], col=C_BE, stereo="service"),
     None],
    [None,
     S("ri", "RetrievalIndex", ["- chunks, bm25"], ["+ search(query, k)", "+ expand_with_neighbors()"], col=C_BE, stereo="service"),
     S("bm", "BM25", ["- k1, b"], ["+ scores(tokens)"], col=C_BE, stereo=None),
     None],
    [S("nr", "NarrationRouter", ["POST /api/narration/generate"], ["+ generate(req)", "+ get_audio(id)"], col=C_BE, stereo="API"),
     S("ns", "NarrationService", ["- cache: Narration + mp3"], ["+ generate(text, lang, voice)"], col=C_BE, stereo="service"),
     S("tts", "TTSService", [], ["+ synthesize(text, lang, voice)"], col=C_BE, stereo="service"),
     None],
], 290, 120, 90, 46, valign="middle")
X4 = p.right(k["tts"]) + 90
zj = p.v("<b>zones.json</b><br>(nội dung trưng bày)", "shape=note;size=16;whiteSpace=wrap;html=1;fillColor=#ECFDF5;strokeColor=#0F766E;strokeWidth=2;fontSize=17;",
         p.left(k["rag"]) + 10, p.cy(k["zr"]) - 36, 220, 72)
db = p.v("<b>museum.db</b><br>(SQLite)", "shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;size=12;fillColor=#EEF2FF;strokeColor=#4F46E5;strokeWidth=2;fontSize=17;",
         X4, p.cy(k["repo"]) - 45, 190, 90)
ol = p.v("«external»<br><b>Ollama Cloud</b><br>(mô hình ngôn ngữ)", EXS, X4, p.cy(k["llm"]) - 45, 190, 90)
el = p.v("«external»<br><b>ElevenLabs API</b><br>(giọng đọc)", EXS, X4, p.cy(k["tts"]) - 45, 190, 90)
ii = p.v("", "", 0, 0, 1, 1)  # chỗ trống (không dùng)
p.cells.pop()
img = klass(p, "ImageIndex", [], ["+ search(query, k)"], p.left(k["llm"]), p.bot(k["llm"]) + 26, C_BE, "service")
fe = p.v("«boundary»<br><b>Frontend</b><br>MgClient<br>AudioController", EXS.replace(C_EXT[0], C_FE[0]).replace(C_EXT[1], C_FE[1]),
         40, p.top(k["zr"]), 170, p.bot(k["nr"]) - p.top(k["zr"]))
p.e(fe, k["zr"], HTTP + EX(1, (p.cy(k["zr"]) - p.top(fe)) / p.pos[fe][3], 0, 0.5), "/mg/api/zones")
p.e(fe, k["chr"], HTTP + EX(1, (p.cy(k["chr"]) - p.top(fe)) / p.pos[fe][3], 0, 0.5), "/mg/api/chat")
p.e(fe, k["nr"], HTTP + EX(1, (p.cy(k["nr"]) - p.top(fe)) / p.pos[fe][3], 0, 0.5), "/mg/api/narration")
p.e(k["zr"], zj, DEP, "đọc")
xr = (p.right(k["chr"]) + p.left(k["rag"])) / 2
p.e(k["chr"], k["repo"], NAV + O + EX(1, 0.25, 0, 0.5), "lịch sử phiên", pts=[(xr, p.top(k["chr"]) + 0.25 * p.pos[k["chr"]][3]), (xr, p.cy(k["repo"]))])
p.e(k["chr"], k["rag"], NAV + EX(1, 0.7, 0, 0.7), "answer()")
p.e(k["rag"], k["llm"], AGGR + EX(1, 0.3, 0, 0.5))
p.e(k["rag"], img, AGGR + O + EX(1, 0.8, 0, 0.5))
p.e(k["rag"], k["ri"], AGGR)
p.e(k["ri"], k["bm"], COMPO)
p.e(k["nr"], k["ns"], NAV, "generate()")
p.e(k["ns"], k["tts"], AGGR)
p.e(k["repo"], db, DEP, "SQLAlchemy")
p.e(k["llm"], ol, DEP, "HTTPS")
p.e(k["tts"], el, DEP, "HTTPS")
pages.append(p)


# ============================================================ hoạt động (làn ngang)
ACT = "rounded=1;arcSize=24;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#374151;strokeWidth=2;fontSize=18;"
CALL = ACT + "fillColor=#EEF2FF;strokeColor=#4F46E5;"
DEC = "rhombus;whiteSpace=wrap;html=1;fillColor=#FEF3C7;strokeColor=#B45309;strokeWidth=2;fontSize=16;"
FLOW = "endArrow=block;endFill=1;endSize=10;html=1;rounded=1;strokeColor=#374151;strokeWidth=2;fontSize=16;labelBackgroundColor=#FFFFFF;edgeStyle=orthogonalEdgeStyle;"


class Act:
    def __init__(self, pg, lanes, x0, step, aw=180, ah=74):
        """lanes: list (tên, chiều cao, màu); toạ độ cột c → x = x0 + c*step."""
        self.pg, self.x0, self.step, self.aw, self.ah = pg, x0, step, aw, ah
        self.y = {}
        y = 120
        for name, h, col in lanes:
            pg.v(name, f"swimlane;horizontal=0;html=1;startSize=46;fontStyle=1;fontSize=19;fillColor={col[0]};strokeColor={col[1]};fontColor={col[1]};"
                       f"swimlaneFillColor=#FCFCFD;collapsible=0;", 30, y, pg.w - 60, h)
            self.y[name] = (y, h)
            y += h

    def X(self, c):
        return self.x0 + c * self.step

    def act(self, text, c, y, w=None, style=ACT, h=None):
        w, h = w or self.aw, h or self.ah
        return self.pg.v(text, style, self.X(c) - w / 2, y - h / 2, w, h)

    def dec(self, text, c, y, w=150, h=90):
        return self.pg.v(text, DEC, self.X(c) - w / 2, y - h / 2, w, h)

    def start(self, c, y):
        return self.pg.v("", "ellipse;html=1;fillColor=#111827;strokeColor=none;", self.X(c) - 17, y - 17, 34, 34)

    def end(self, c, y):
        return self.pg.v("", "ellipse;html=1;shape=endState;fillColor=#111827;strokeColor=#111827;", self.X(c) - 19, y - 19, 38, 38)

    def merge(self, c, y):
        return self.pg.v("", DEC.replace("#FEF3C7", "#FFFFFF"), self.X(c) - 22, y - 22, 44, 44)

    def f(self, a, b, label="", ex="", pts=()):
        return self.pg.e(a, b, FLOW + ex, value=label, pts=pts)


# ------------------------------------------------------------ F. Hoạt động – tham quan
p = Page("Hoạt động 1 – Tham quan", 2280, 1000)
title(p, "Biểu đồ hoạt động (1/3) – Tham quan nhà trưng bày", "Khách chọn khu vực trên bản đồ, xem 4 chủ đề và từng hiện vật; nghe thuyết minh và hỏi đáp là hai hoạt động con (⋔).")
A = Act(p, [("Khách tham quan", 300, C_PLAN), ("Giao diện web", 380, C_FE), ("Backend", 160, C_BE)], 150, 192)
yK, yW1, yW2, yB = 120 + 190, 420 + 100, 420 + 230, 800 + 80
yL1, yL2 = 120 + 70, 120 + 30
s = A.start(0, yK)
a1 = A.act("Mở trang web", 1, yK)
a2 = A.act("Hiện bản đồ, người hướng dẫn chào", 1, yW1)
a3 = A.act("Chọn ngôn ngữ và khu vực", 2, yK)
a4 = A.act("Dừng âm thanh cũ, camera phóng vào", 2, yW1)
a5 = A.act("GET /mg/api/zones/{id}", 3, yW1)
a6 = A.act("Đọc zones.json, trả nội dung 3 ngôn ngữ", 3, yB, w=210)
d1 = A.dec("Nhà trưng bày?", 4, yW1)
a7 = A.act("Hiện phòng 4 chủ đề", 5, yW1)
a7b = A.act("Hiện trang khu vực khác", 5, yW2)
a8 = A.act("Chọn chủ đề / hiện vật", 5, yK)
a9 = A.act("Hiện lời kể, ảnh, nguồn; nhãn “Cần bổ sung nguồn”", 6, yW1, w=200, h=96)
m1 = A.merge(7, yW1)
d2 = A.dec("Khách muốn làm gì?", 7, yK, w=170, h=100)
c1 = A.act("⋔ Nghe thuyết minh<br>(hoạt động 2/3)", 8, yW1, style=CALL)
c2 = A.act("⋔ Hỏi trợ lý ảo<br>(hoạt động 3/3)", 8, yW2, style=CALL)
a19 = A.act("Dừng âm thanh, về bản đồ", 9.3, yW1)
d7 = A.dec("Tham quan tiếp?", 10.3, yK, w=160)
e = A.end(11, yK)
yWb = yW2 + 70
A.f(s, a1)
A.f(a1, a2)
xm12 = (A.X(1) + A.X(2)) / 2
A.f(a2, a3, ex=EX(1, 0.5, 0.5, 1), pts=[(xm12, yW1), (xm12, yK + 90), (A.X(2), yK + 90)])
A.f(a3, a4)
A.f(a4, a5)
A.f(a5, a6)
A.f(a6, d1, ex=EX(1, 0.5, 0.5, 1), pts=[(A.X(4), yB)])
A.f(d1, a7, "[có]")
A.f(d1, a7b, "[không]", ex=EX(0.75, 0.75, 0, 0.5), pts=[(A.X(4) + 38, yW2)])
A.f(a7, a8)
A.f(a8, a9, ex=EX(1, 0.5, 0.5, 0), pts=[(A.X(6), yK)])
A.f(a9, m1)
A.f(a7b, m1, ex=EX(1, 0.5, 0.5, 1), pts=[(A.X(7), yW2)])
A.f(m1, d2)
A.f(d2, a8, "[xem hiện vật khác]", ex=EX(0.5, 0, 0.5, 0), pts=[(A.X(7), yL1), (A.X(5), yL1)])
A.f(d2, c1, "[nghe]", ex=EX(1, 0.5, 0.5, 0), pts=[(A.X(8), yK)])
A.f(d2, c2, "[hỏi]", ex=EX(0.75, 0.75, 0, 0.5), pts=[(A.X(7) + 44, yW2)])
xr = A.X(8) + 125
A.f(c1, m1, ex=EX(1, 0.5, 0.5, 1), pts=[(xr, yW1), (xr, yWb), (A.X(7), yWb)])
A.f(c2, m1, ex=EX(1, 0.5, 0.5, 1), pts=[(xr, yW2), (xr, yWb), (A.X(7), yWb)])
A.f(d2, a19, "[rời khu vực]", ex=EX(0.75, 0.25, 0.5, 0), pts=[(A.X(7) + 44, yL1), (A.X(9.3), yL1)])
A.f(a19, d7, ex=EX(1, 0.5, 0.5, 1), pts=[(A.X(10.3), yW1)])
A.f(d7, e, "[không]")
A.f(d7, a3, "[có]", ex=EX(0.5, 0, 0.5, 0), pts=[(A.X(10.3), yL2), (A.X(2), yL2)])
pages.append(p)

# ------------------------------------------------------------ G. Hoạt động – nghe thuyết minh
p = Page("Hoạt động 2 – Nghe thuyết minh", 2280, 1000)
title(p, "Biểu đồ hoạt động (2/3) – Nghe thuyết minh", "Giọng đọc ElevenLabs được lưu cache theo hash (model, giọng, ngôn ngữ, văn bản); lỗi thì dùng giọng của trình duyệt.")
A = Act(p, [("Khách tham quan", 200, C_PLAN), ("Giao diện web", 330, C_FE), ("Backend", 330, C_BE)], 160, 196)
yK, yW1, yW2, yB1, yB2 = 120 + 100, 320 + 95, 320 + 235, 650 + 100, 650 + 240
s = A.start(0, yK)
a1 = A.act("Bấm “Nghe thuyết minh”", 1, yK)
a2 = A.act("speak(): POST /mg/api/narration/generate", 1, yW2, w=200, h=84)
d3 = A.dec("Đã có trong cache?", 2, yB1, w=170, h=100)
a12 = A.act("Gọi ElevenLabs từng đoạn, ghép mp3, lưu cache", 3, yB1, w=200, h=96)
d4 = A.dec("Thành công?", 4, yB1)
a14 = A.act("Trả lỗi 503", 5, yB1, w=150)
a13 = A.act("Trả audio_url", 5, yB2, w=160)
d5 = A.dec("Có audio_url?", 6, yW2)
a16 = A.act("Đọc bằng giọng trình duyệt, ngưng gọi server 5 phút", 7, yW1, w=210, h=96)
a15 = A.act("Phát mp3, người hướng dẫn nhép miệng", 7, yW2, w=200, h=84)
m2 = A.merge(8, yW2)
a20 = A.act("Nghe hết, hoặc bấm dừng / rời khu vực", 9, yK, w=200, h=84)
a21 = A.act("stopAll(): dừng âm thanh", 10, yW2)
e = A.end(10.9, yW2)
A.f(s, a1)
A.f(a1, a2)
A.f(a2, d3, ex=EX(0.5, 1, 0, 0.5), pts=[(A.X(1), yB1)])
A.f(d3, a12, "[chưa]")
A.f(a12, d4)
A.f(d4, a14, "[không]")
A.f(d4, a13, "[có]", ex=EX(0.5, 1, 0, 0.5), pts=[(A.X(4), yB2)])
A.f(d3, a13, "[có]", ex=EX(0.5, 1, 0, 0.5), pts=[(A.X(2), yB2)])
xs = A.X(5) + 110
A.f(a14, d5, ex=EX(1, 0.5, 0.5, 1), pts=[(xs, yB1), (xs, yB1 - 120), (A.X(6), yB1 - 120)])
A.f(a13, d5, ex=EX(1, 0.5, 0.5, 1), pts=[(xs, yB2), (xs, yB1 - 120), (A.X(6), yB1 - 120)])
A.f(d5, a15, "[có]")
A.f(d5, a16, "[không]", ex=EX(0.5, 0, 0, 0.5), pts=[(A.X(6), yW1)])
A.f(a15, m2)
A.f(a16, m2, ex=EX(1, 0.5, 0.5, 0), pts=[(A.X(8), yW1)])
A.f(m2, a20, ex=EX(1, 0.5, 0.5, 1), pts=[(A.X(9), yW2)])
A.f(a20, a21, ex=EX(1, 0.5, 0.5, 0), pts=[(A.X(10), yK)])
A.f(a21, e)
pages.append(p)

# ------------------------------------------------------------ H. Hoạt động – hỏi đáp
p = Page("Hoạt động 3 – Hỏi đáp", 2280, 1000)
title(p, "Biểu đồ hoạt động (3/3) – Hỏi đáp với trợ lý ảo (RAG)", "Chỉ trả lời dựa trên tư liệu có nguồn: thiếu bằng chứng thì từ chối, LLM lỗi thì trả lời trích xuất từ tư liệu.")
A = Act(p, [("Khách tham quan", 260, C_PLAN), ("Giao diện web", 200, C_FE), ("Backend (RAG)", 400, C_BE)], 160, 172)
yK, yW, yB1, yB2 = 120 + 160, 380 + 100, 580 + 130, 580 + 290
yL = 120 + 40
s = A.start(0, yK)
a1 = A.act("Nhập câu hỏi, bấm Gửi", 1, yK, w=170)
a2 = A.act("Hiện câu hỏi, POST /mg/api/chat", 1, yW, w=170, h=84)
a3 = A.act("Lấy 6 tin nhắn gần nhất của phiên", 1, yB1, w=170, h=84)
a4 = A.act("Phân loại câu hỏi, tìm kiếm lai BM25 + TF-IDF", 2, yB1, w=170, h=110)
d1 = A.dec("Đủ bằng chứng?", 3, yB1)
a5 = A.act("Trả lời “chưa đủ tư liệu”", 4, yB2, w=170, h=84)
a6 = A.act("Dựng ngữ cảnh có đánh số nguồn, chọn ảnh, gọi LLM", 4, yB1, w=170, h=120)
d2 = A.dec("LLM lỗi?", 5, yB1, w=130, h=84)
a7 = A.act("Trả lời trích xuất (dự phòng)", 6, yB2, w=170, h=84)
a8 = A.act("Kiểm tra trích dẫn, bỏ nguồn / ảnh sai", 6, yB1, w=170, h=96)
m1 = A.merge(7, yB1)
a9 = A.act("Lưu câu hỏi + trả lời (ChatMessage)", 8, yB1, w=170, h=84)
a10 = A.act("Hiện câu trả lời, nguồn, ảnh thu nhỏ", 8, yW, w=180, h=84)
d3 = A.dec("Bấm vào ảnh?", 9, yK, w=150)
a11 = A.act("Mở Lightbox xem ảnh lớn", 10, yW, w=170, h=84)
m2 = A.merge(10.9, yK)
d4 = A.dec("Hỏi tiếp?", 11.8, yK, w=130, h=84)
e = A.end(12.6, yK)
A.f(s, a1)
A.f(a1, a2)
A.f(a2, a3)
A.f(a3, a4)
A.f(a4, d1)
A.f(d1, a6, "[có]")
A.f(d1, a5, "[không]", ex=EX(0.5, 1, 0, 0.5), pts=[(A.X(3), yB2)])
A.f(a6, d2)
A.f(d2, a8, "[không]")
A.f(d2, a7, "[có]", ex=EX(0.5, 1, 0, 0.5), pts=[(A.X(5), yB2)])
A.f(a8, m1)
A.f(a7, m1, ex=EX(1, 0.5, 0.5, 1), pts=[(A.X(7), yB2)])
yb3 = yB2 + 70
A.f(a5, m1, ex=EX(0.5, 1, 0.5, 1), pts=[(A.X(4), yb3), (A.X(7), yb3)])
A.f(m1, a9)
A.f(a9, a10)
A.f(a10, d3, ex=EX(1, 0.5, 0.5, 1), pts=[(A.X(9), yW)])
A.f(d3, a11, "[có]", ex=EX(1, 0.5, 0.5, 0), pts=[(A.X(10), yK)])
A.f(d3, m2, "[không]", ex=EX(0.5, 0, 0.5, 0), pts=[(A.X(9), yK - 80), (A.X(10.9), yK - 80)])
A.f(a11, m2, ex=EX(1, 0.5, 0.5, 1), pts=[(A.X(10.9), yW)])
A.f(m2, d4)
A.f(d4, e, "[không]")
A.f(d4, a1, "[có]", ex=EX(0.5, 0, 0.5, 0), pts=[(A.X(11.8), yL), (A.X(1), yL)])
pages.append(p)


# ============================================================ tuần tự
class Seq:
    def __init__(self, pg, parts, x0, gap, top, h):
        self.pg, self.x = pg, {}
        for i, (key, label, kind) in enumerate(parts):
            cx = x0 + i * gap + gap / 2
            self.x[key] = cx
            if kind == "actor":
                st = ("shape=umlLifeline;participant=umlActor;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;recursiveResize=0;"
                      "verticalAlign=top;spacingTop=42;outlineConnect=0;fontSize=18;fontStyle=1;size=60;fillColor=#FFFFFF;strokeColor=#374151;strokeWidth=2;")
                pg.v(label, st, cx - 24, top, 48, h)
            else:
                col = {"fe": C_FE, "be": C_BE, "ext": C_EXT}[kind]
                st = (f"shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;recursiveResize=0;outlineConnect=0;"
                      f"fontSize=17;size=62;fillColor={col[0]};strokeColor={col[1]};strokeWidth=2;fontStyle=1;")
                pg.v(label, st, cx - gap / 2 + 14, top, gap - 28, h)

    def act(self, key, y1, y2):
        self.pg.v("", "html=1;points=[];fillColor=#FFFFFF;strokeColor=#374151;strokeWidth=1.5;", self.x[key] - 8, y1, 16, y2 - y1)

    def msg(self, a, b, y, text, ret=False):
        xa, xb = self.x[a], self.x[b]
        d = 8 if xb > xa else -8
        st = ("html=1;verticalAlign=bottom;fontSize=16;labelBackgroundColor=none;strokeWidth=1.8;" +
              ("dashed=1;endArrow=open;endSize=10;strokeColor=#6B7280;" if ret else "endArrow=block;endFill=1;endSize=10;strokeColor=#111827;"))
        self.pg.e(None, None, st, value=text, sp=(xa + d, y), tp=(xb - d, y))

    def self_msg(self, a, y, text, h=30):
        x = self.x[a] + 8
        st = "html=1;align=left;spacingLeft=6;verticalAlign=middle;fontSize=16;endArrow=block;endFill=1;endSize=10;strokeColor=#111827;strokeWidth=1.8;labelBackgroundColor=#FFFFFF;"
        self.pg.e(None, None, st, value=text, sp=(x, y), tp=(x + 8, y + h), pts=[(x + 40, y), (x + 40, y + h)])

    def frame(self, kind, x1, y1, x2, y2, guard="", seps=()):
        self.pg.v(kind, "shape=umlFrame;whiteSpace=wrap;html=1;width=64;height=28;fontStyle=1;fontSize=17;fillColor=none;strokeColor=#7C3AED;strokeWidth=2;fontColor=#7C3AED;",
                  x1, y1, x2 - x1, y2 - y1)
        G = "text;html=1;fontSize=16;fontColor=#7C3AED;fontStyle=1;align=left;labelBackgroundColor=#FFFFFF;"
        if guard:
            self.pg.v(guard, G, x1 + 70, y1 + 3, 300, 24)
        for y, g in seps:
            self.pg.e(None, None, "endArrow=none;dashed=1;html=1;strokeColor=#7C3AED;strokeWidth=1.5;", sp=(x1, y), tp=(x2, y))
            self.pg.v(g, G, x1 + 8, y + 3, 300, 24)


def note_seq(pg, text, x, y, w=420):
    pg.v(text, "shape=note;size=14;whiteSpace=wrap;html=1;fillColor=#FFFBEB;strokeColor=#D97706;strokeWidth=1.5;fontSize=16;align=left;spacingLeft=8;",
         x, y, w, 44)


PARTS_CHAT = [("u", "Khách", "actor"), ("cd", "ChatDock", "fe"), ("mg", "MgClient", "fe"), ("cr", "ChatRouter", "be"), ("rp", "Repository<br>(SQLite)", "be"),
              ("rag", "RagService", "be"), ("ri", "Retrieval<br>Index", "be"), ("llm", "LLMService", "be"), ("ol", "Ollama Cloud", "ext")]

# ------------------------------------------------------------ I. Tuần tự – chatbot (1/2)
p = Page("Tuần tự 1 – Hỏi đáp (1/2)", 1900, 980)
title(p, "Biểu đồ tuần tự – Hỏi đáp với trợ lý ảo (phần 1/2)", "Gửi câu hỏi → lấy lịch sử phiên → truy hồi tư liệu → kiểm tra đủ bằng chứng.")
Q = Seq(p, PARTS_CHAT, 30, 204, 110, 850)
y = 215
Q.msg("u", "cd", y, "1: nhập câu hỏi, bấm Gửi"); y += 44
Q.self_msg("cd", y, "2: hiện câu hỏi, “đang trả lời”"); y += 64
Q.msg("cd", "mg", y, "3: mgChat(msg, lang, session)"); y += 46
Q.msg("mg", "cr", y, "4: POST /mg/api/chat"); ycr = y; y += 46
Q.msg("cr", "rp", y, "5: recent_messages(session, 6)"); y += 40
Q.msg("rp", "cr", y, "6: lịch sử phiên", ret=True); y += 48
Q.msg("cr", "rag", y, "7: answer(msg, lang, history)"); yr = y; y += 34
Q.self_msg("rag", y, "8: phân loại, ghép câu nối tiếp"); y += 64
Q.msg("rag", "ri", y, "9: search(query, k)"); y += 40
Q.msg("ri", "rag", y, "10: hits (điểm, độ phủ)", ret=True); y += 34
Q.self_msg("rag", y, "11: evidence_ok(hits)"); y += 60
Q.act("cd", 205, y); Q.act("cr", ycr - 6, y); Q.act("rag", yr - 6, y)
note_seq(p, "→ tiếp tục ở phần 2/2", Q.x["rag"] - 200, y + 10, 300)
pages.append(p)

# ------------------------------------------------------------ J. Tuần tự – chatbot (2/2)
p = Page("Tuần tự 2 – Hỏi đáp (2/2)", 1900, 1180)
title(p, "Biểu đồ tuần tự – Hỏi đáp với trợ lý ảo (phần 2/2)", "Cổng bằng chứng → gọi LLM (có phương án dự phòng) → kiểm tra trích dẫn → lưu phiên → hiển thị.")
Q = Seq(p, PARTS_CHAT, 30, 204, 110, 1050)
y = 200
fa = y; y += 56
Q.msg("rag", "cr", y, "12: “chưa đủ tư liệu”", ret=True); y += 34
sep1 = y; y += 56
Q.msg("rag", "ri", y, "13: expand_with_neighbors()"); y += 34
Q.self_msg("rag", y, "14: chọn ảnh, dựng ngữ cảnh"); y += 64
Q.msg("rag", "llm", y, "15: chat(messages)"); yl = y; y += 40
Q.msg("llm", "ol", y, "16: POST /api/chat (JSON)"); y += 40
Q.msg("ol", "llm", y, "17: nội dung JSON", ret=True); y += 40
Q.msg("llm", "rag", y, "18: LLMResult", ret=True); Q.act("llm", yl - 6, y + 6); y += 26
fb = y; y += 50
Q.self_msg("rag", y, "19: trả lời trích xuất"); y += 56
sep2 = y; y += 46
Q.self_msg("rag", y, "20: kiểm tra trích dẫn"); y += 60
fb2 = y; y += 34
Q.msg("rag", "cr", y, "21: RagResult (trả lời, nguồn, ảnh)", ret=True); y += 26
fa2 = y
Q.act("rag", 180, y - 20)
Q.frame("alt", Q.x["mg"] + 16, fa, Q.x["ol"] + 90, fa2, "[không đủ bằng chứng]", [(sep1, "[đủ bằng chứng]")])
Q.frame("alt", Q.x["rp"] + 16, fb, Q.x["ol"] + 70, fb2, "[LLM lỗi]", [(sep2, "[LLM trả lời]")])
y += 40
Q.msg("cr", "rp", y, "22: save_message() × 2"); y += 44
Q.msg("cr", "mg", y, "23: JSON trả lời", ret=True); Q.act("cr", 180, y + 6); y += 44
Q.msg("mg", "cd", y, "24: ChatResult", ret=True); y += 44
Q.msg("cd", "u", y, "25: trả lời + nguồn + ảnh", ret=True); Q.act("cd", 180, y + 6); y += 46
o1 = y; y += 56
Q.msg("u", "cd", y, "26: bấm vào ảnh"); y += 30
Q.self_msg("cd", y, "27: mở Lightbox"); y += 60
Q.frame("opt", Q.x["u"] - 40, o1, Q.x["mg"] - 20, y, "[khách bấm ảnh]")
pages.append(p)

PARTS_N = [("u", "Khách", "actor"), ("mt", "MuseumTopics<br>/ TopicView", "fe"), ("au", "Audio<br>Controller", "fe"), ("mg", "MgClient", "fe"),
           ("zr", "ZoneRouter", "be"), ("nr", "Narration<br>Router", "be"), ("ns", "Narration<br>Service", "be"), ("tts", "TTSService", "be"), ("el", "ElevenLabs", "ext")]

# ------------------------------------------------------------ K. Tuần tự – hiện vật (1/2)
p = Page("Tuần tự 3 – Xem hiện vật (1/2)", 1900, 960)
title(p, "Biểu đồ tuần tự – Xem hiện vật trong nhà trưng bày (phần 1/2)", "Tải nội dung 4 chủ đề từ zones.json, chọn chủ đề / hiện vật, hiển thị lời kể và nguồn.")
Q = Seq(p, PARTS_N, 30, 204, 110, 830)
y = 215
Q.msg("u", "mt", y, "1: vào Nhà trưng bày"); y += 46
Q.msg("mt", "mg", y, "2: mgGet('/api/zones/museum')"); y += 46
Q.msg("mg", "zr", y, "3: GET /mg/api/zones/museum"); yz = y; y += 34
Q.self_msg("zr", y, "4: đọc zones.json"); y += 64
Q.msg("zr", "mg", y, "5: museum.topics", ret=True); Q.act("zr", yz - 6, y + 6); y += 40
Q.msg("mg", "mt", y, "6: TopicsHall", ret=True); y += 34
Q.self_msg("mt", y, "7: vẽ phòng, ghim 4 chủ đề"); y += 66
Q.msg("u", "mt", y, "8: bấm chủ đề / hiện vật"); y += 44
Q.msg("mt", "au", y, "9: stopAll()"); y += 34
Q.self_msg("mt", y, "10: camera phóng, đổi route"); y += 60
Q.self_msg("mt", y, "11: hiện lời kể, ảnh, nguồn, nhãn “Cần bổ sung nguồn”"); y += 66
Q.act("mt", 205, y)
note_seq(p, "→ nghe thuyết minh: phần 2/2", Q.x["mt"] + 20, y + 10, 330)
pages.append(p)

# ------------------------------------------------------------ L. Tuần tự – thuyết minh (2/2)
p = Page("Tuần tự 4 – Nghe thuyết minh (2/2)", 1900, 1220)
title(p, "Biểu đồ tuần tự – Nghe thuyết minh (phần 2/2)", "Cache theo hash; nếu chưa có thì gọi ElevenLabs từng đoạn; lỗi thì đọc bằng giọng trình duyệt.")
Q = Seq(p, PARTS_N, 30, 204, 110, 1090)
y = 215
Q.msg("u", "mt", y, "12: bấm “Nghe thuyết minh”"); y += 44
Q.msg("mt", "au", y, "13: speak(key, text, lang)"); ya = y; y += 44
Q.msg("au", "nr", y, "14: POST /mg/api/narration/generate"); yn = y; y += 44
Q.msg("nr", "ns", y, "15: generate(text, lang, voice)"); yns = y; y += 34
Q.self_msg("ns", y, "16: audio_id = hash(…)"); y += 62
f1 = y; y += 54
Q.msg("ns", "nr", y, "17: audio (đã có)", ret=True); y += 32
sp1 = y; y += 50
l1 = y; y += 52
Q.msg("ns", "tts", y, "18: synthesize(đoạn)"); yt = y; y += 40
Q.msg("tts", "el", y, "19: POST text-to-speech"); y += 40
Q.msg("el", "tts", y, "20: mp3", ret=True); y += 40
Q.msg("tts", "ns", y, "21: bytes", ret=True); Q.act("tts", yt - 6, y + 6); y += 26
l2 = y; y += 24
Q.self_msg("ns", y, "22: lưu mp3 + Narration"); y += 62
Q.msg("ns", "nr", y, "23: audio mới", ret=True); Q.act("ns", yns - 6, y + 6); y += 26
f2 = y
Q.frame("loop", Q.x["nr"] + 16, l1, Q.x["el"] + 92, l2, "[mỗi đoạn văn bản]")
Q.frame("alt", Q.x["zr"] + 16, f1, Q.x["el"] + 100, f2, "[đã có trong cache]", [(sp1, "[chưa có]")])
y += 40
Q.msg("nr", "au", y, "24: { audio_url } hoặc 503", ret=True); Q.act("nr", yn - 6, y + 6); y += 26
g1 = y; y += 54
Q.msg("au", "nr", y, "25: GET audio_url"); y += 40
Q.msg("nr", "au", y, "26: mp3", ret=True); y += 32
Q.self_msg("au", y, "27: phát audio"); y += 58
gs = y; y += 44
Q.self_msg("au", y, "28: giọng trình duyệt"); y += 58
Q.frame("alt", Q.x["mt"] + 16, g1, Q.x["zr"] + 70, y, "[có audio_url]", [(gs, "[503 / lỗi mạng]")])
y += 30
Q.msg("au", "mt", y, "29: trạng thái “đang đọc”", ret=True); Q.act("au", ya - 6, y + 6); y += 46
Q.msg("u", "mt", y, "30: Esc / về phòng"); y += 44
Q.msg("mt", "au", y, "31: stopAll()"); y += 20
Q.act("mt", 205, y)
pages.append(p)

out = "/home/claude/out/bieu-do-uml-cho-slide.drawio"
open(out, "w", encoding="utf-8").write('<mxfile host="app.diagrams.net">' + "".join(pg.xml(i) for i, pg in enumerate(pages)) + "</mxfile>")
print("ok", len(pages), "pages")
