"""Sinh bộ biểu đồ UML (lớp, hoạt động, tuần tự) cho dự án Thuyết minh bảo tàng Vĩ tuyến 17 → 1 file .drawio nhiều trang."""
from html import escape
from PIL import ImageFont

F12 = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 12)
F12B = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 13)

NAVY = "#2F2C7C"
C_ENT = ("#EEF2FF", "#4F46E5")     # thực thể SQLite
C_JSON = ("#ECFDF5", "#0F766E")    # nội dung JSON
C_SES = ("#FFF7ED", "#C2410C")     # phiên / cache
C_PLAN = ("#F5F3FF", "#7C3AED")    # dự kiến
C_FE = ("#EFF6FF", "#1D4ED8")      # frontend
C_BE = ("#F0FDF4", "#15803D")      # backend
C_EXT = ("#F3F4F6", "#4B5563")     # bên ngoài


class Page:
    def __init__(self, name, w, h):
        self.name, self.w, self.h, self.cells, self.n = name, w, h, [], 0

    def nid(self, p="c"):
        self.n += 1
        return f"{p}{self.n}"

    def v(self, value, style, x, y, w, h, parent="1", cid=None, raw=False):
        cid = cid or self.nid()
        val = value if raw else escape(value, quote=True)
        self.cells.append(f'<mxCell id="{cid}" value="{val}" style="{style}" vertex="1" parent="{parent}">'
                          f'<mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
        return cid

    def e(self, src, dst, style, value="", pts=(), sp=None, tp=None, labels=(), cid=None):
        cid = cid or self.nid("e")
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
        for pos, text, dx, dy in labels:  # pos -1 = đầu nguồn, 1 = đầu đích
            self.cells.append(f'<mxCell id="{self.nid("l")}" value="{escape(text)}" style="edgeLabel;html=1;resizable=0;fontSize=11;labelBackgroundColor=#FFFFFF;" '
                              f'vertex="1" connectable="0" parent="{cid}"><mxGeometry x="{pos}" relative="1" as="geometry">'
                              f'<mxPoint x="{dx}" y="{dy}" as="offset"/></mxGeometry></mxCell>')
        return cid

    def xml(self, idx):
        return (f'<diagram name="{escape(self.name)}" id="p{idx}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" guides="1" '
                f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0">'
                '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells) + "</root></mxGraphModel></diagram>")


# ============================================================ tiện ích UML lớp
def tw(s, f=F12):
    return f.getlength(s)


def uml_class(pg, name, attrs, methods=None, x=0, y=0, col=C_ENT, stereo=None, parent="1", w=None, dashed=False):
    head = (f'<p style="margin:0;margin-top:4px;text-align:center;font-size:11px;color:#555">«{escape(stereo)}»</p>' if stereo else "") + \
           f'<p style="margin:0;margin-top:{2 if stereo else 5}px;text-align:center;"><b>{escape(name)}</b></p>'
    body = '<hr size="1" style="border-style:solid;"/><p style="margin:0;margin-left:6px;">' + "<br/>".join(escape(a) for a in attrs) + "</p>"
    if methods is not None:
        body += '<hr size="1" style="border-style:solid;"/><p style="margin:0;margin-left:6px;">' + "<br/>".join(escape(m) for m in methods) + "</p>"
    lines = list(attrs) + list(methods or [])
    W = w or max([tw(l) for l in lines] + [tw(name, F12B) + 10, tw(f"«{stereo}»") if stereo else 0]) + 22
    H = 26 + (14 if stereo else 0) + 16 * len(attrs) + 10 + ((16 * len(methods) + 10) if methods is not None else 0)
    st = (f"verticalAlign=top;align=left;overflow=fill;html=1;whiteSpace=wrap;fontSize=12;fillColor={col[0]};strokeColor={col[1]};"
          f"strokeWidth=1.5;" + ("dashed=1;" if dashed else ""))
    cid = pg.v(head + body, st, x, y, W, H, parent=parent, raw=True)
    return cid, W, H


def package(pg, label, x, y, w, h, col):
    return pg.v(label, f"shape=folder;tabWidth=170;tabHeight=24;tabPosition=left;html=1;fontStyle=1;fontSize=14;verticalAlign=top;align=left;"
                       f"spacingLeft=10;spacingTop=2;fillColor={col[0]};strokeColor={col[1]};fontColor={col[1]};container=1;collapsible=0;opacity=60;",
                x, y, w, h)


ASSOC = "endArrow=none;html=1;rounded=0;strokeColor=#374151;strokeWidth=1.3;fontSize=11;"
COMPO = "endArrow=none;startArrow=diamondThin;startFill=1;startSize=14;html=1;rounded=0;strokeColor=#374151;strokeWidth=1.3;fontSize=11;"
AGGR = "endArrow=none;startArrow=diamondThin;startFill=0;startSize=14;html=1;rounded=0;strokeColor=#374151;strokeWidth=1.3;fontSize=11;"
DEP = "endArrow=open;endSize=10;dashed=1;html=1;rounded=0;strokeColor=#6B7280;strokeWidth=1.2;fontSize=11;"
NAV = "endArrow=open;endSize=10;html=1;rounded=0;strokeColor=#374151;strokeWidth=1.3;fontSize=11;"
ORTH = "edgeStyle=orthogonalEdgeStyle;"


def title(pg, text, sub=""):
    pg.v(f'<b style="font-size:22px;color:{NAVY}">{escape(text)}</b>' + (f'<br><span style="font-size:13px;color:#555">{escape(sub)}</span>' if sub else ""),
         "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;", 20, 10, pg.w - 40, 56, raw=True)


def note(pg, text, x, y, w, h):
    return pg.v(text, "shape=note;size=14;whiteSpace=wrap;html=1;fillColor=#FFFBEB;strokeColor=#D97706;fontSize=11;align=left;spacingLeft=6;spacingRight=4;",
                x, y, w, h)


pages = []

# ============================================================ 1. Lớp – dữ liệu
p = Page("1. Biểu đồ lớp – Dữ liệu", 1660, 1180)
title(p, "Biểu đồ lớp – Mô hình dữ liệu", "SQLite (museum.db) lưu kho tư liệu, phiên chat, cache giọng đọc; JSON (zones.json) lưu nội dung trưng bày đã biên soạn; nhóm vé/tài khoản là phần mở rộng dự kiến.")

pk1 = package(p, "Kho tư liệu – SQLite (museum.db)", 20, 76, 1040, 640, C_ENT)
src, w, _ = uml_class(p, "Source", ["+ source_id: str «PK»", "+ title: str", "+ author: str", "+ source_type: str", "+ classification: str", "+ url: str", "+ verification_status: str"],
                      x=20, y=40, parent=pk1, stereo="entity")
chap, _, _ = uml_class(p, "Chapter", ["+ chapter_id: str «PK»", "+ order: int", "+ title_vi / en / zh: str", "+ printed_start: int", "+ printed_end: int"],
                       x=420, y=40, parent=pk1, stereo="entity")
page, _, _ = uml_class(p, "Page", ["+ id: int «PK»", "+ source_id: str «FK»", "+ chapter_id: str «FK»", "+ printed_page: int", "+ ocr_text: text", "+ needs_review: bool"],
                       x=230, y=290, parent=pk1, stereo="entity")
topic, _, _ = uml_class(p, "Topic", ["+ topic_id: str «PK»", "+ order: int", "+ title_vi / en / zh: str", "+ chapter_ids: list"],
                        x=790, y=40, parent=pk1, stereo="entity")
chunk, _, _ = uml_class(p, "Chunk", ["+ chunk_id: str «PK»", "+ source_id: str «FK»", "+ chapter_id: str", "+ printed_page: int", "+ content: text",
                                     "+ image_ids: list", "+ keywords: list", "+ confidence: str"], x=20, y=420, parent=pk1, stereo="entity")
event, _, _ = uml_class(p, "Event", ["+ event_id: str «PK»", "+ date_iso: str", "+ title_vi / en / zh: str", "+ summary_vi: text", "+ source_id: str «FK»",
                                     "+ printed_page: int", "+ topic_ids: list"], x=790, y=300, parent=pk1, stereo="entity")
image, _, _ = uml_class(p, "Image", ["+ image_id: str «PK»", "+ kind: str", "+ source_id: str", "+ title / title_en / title_zh: str", "+ image_path: str",
                                     "+ historical_context: text", "+ rights_status: str"], x=420, y=430, parent=pk1, stereo="entity")
rel, _, _ = uml_class(p, "Relation", ["+ id: int «PK»", "+ from_type, from_id: str", "+ to_type, to_id: str", "+ relation: str", "+ confidence: str"],
                      x=790, y=510, parent=pk1, stereo="entity")

pk2 = package(p, "Phiên & cache – SQLite", 1080, 76, 560, 330, C_SES)
msg, _, _ = uml_class(p, "ChatMessage", ["+ id: int «PK»", "+ session_id: str", "+ role: str (user | assistant)", "+ content: text", "+ language: str", "+ created_at: datetime"],
                      x=20, y=40, parent=pk2, col=C_SES, stereo="entity")
narr, _, _ = uml_class(p, "Narration", ["+ audio_id: str «PK» (hash)", "+ language: str", "+ voice_id: str", "+ model: str", "+ path: str (mp3)", "+ status: str",
                                        "+ created_at: datetime"], x=290, y=40, parent=pk2, col=C_SES, stereo="entity")

pk3 = package(p, "Nội dung trưng bày – JSON (zones.json)", 20, 740, 1040, 420, C_JSON)
hall, _, _ = uml_class(p, "TopicsHall", ["+ background: str", "+ width, height: int", "+ intro: Intro", "+ needs_label: L3"], x=20, y=50, parent=pk3, col=C_JSON, stereo="JSON")
etop, _, _ = uml_class(p, "ExhibitTopic", ["+ id: str (topic-1..4)", "+ no: int", "+ title, subtitle: L3", "+ room: [x, y]", "+ focus: [x, y, zoom]", "+ scene: Scene"],
                       x=270, y=50, parent=pk3, col=C_JSON, stereo="JSON")
item, _, _ = uml_class(p, "TopicItem", ["+ id: str", "+ label: L3", "+ paragraphs: L3<list>", "+ images: list", "+ needs_source: bool", "+ needs_note: L3", "+ links: list"],
                       x=530, y=50, parent=pk3, col=C_JSON, stereo="JSON")
cite, _, _ = uml_class(p, "Citation", ["+ source_id: str", "+ printed_page: int", "+ provision: str", "+ anchor: str", "+ verified_anchor: bool"],
                       x=800, y=50, parent=pk3, col=C_JSON, stereo="JSON")
note(p, "L3 = nội dung 3 ngôn ngữ { vi, en, zh }.<br>needs_source = true → giao diện gắn nhãn “Cần bổ sung nguồn”.<br>verified_anchor: trích dẫn sách đã đối chiếu với OCR của trang.",
     120, 1060, 560, 70)

pk4 = package(p, "Mở rộng – bán vé & tài khoản (dự kiến)", 1080, 430, 560, 730, C_PLAN)
user, _, _ = uml_class(p, "UserAccount", ["+ user_id: str «PK»", "+ email: str", "+ password_hash: str", "+ role: str (visitor | admin, tối đa 2 admin)", "+ created_at: datetime"],
                       x=20, y=46, parent=pk4, col=C_PLAN, stereo="entity", dashed=True)
ttype, _, _ = uml_class(p, "TicketType", ["+ type_id: str «PK»", "+ name: str", "+ price: int", "+ valid_days: int"], x=330, y=300, parent=pk4, col=C_PLAN,
                        stereo="entity", dashed=True)
order, _, _ = uml_class(p, "TicketOrder", ["+ order_id: str «PK»", "+ user_id: str «FK»", "+ total: int", "+ status: str", "+ created_at: datetime"],
                        x=20, y=280, parent=pk4, col=C_PLAN, stereo="entity", dashed=True)
etk, _, _ = uml_class(p, "ETicket", ["+ ticket_id: str «PK»", "+ order_id: str «FK»", "+ type_id: str «FK»", "+ qr_code: str", "+ status: str", "+ checked_at: datetime"],
                      ["+ check_in(): bool"], x=180, y=500, parent=pk4, col=C_PLAN, stereo="entity", dashed=True)

O = ORTH
p.e(src, page, ASSOC + O, labels=[(-1, "1", -8, 10), (1, "0..*", -16, -10)])
p.e(chap, page, ASSOC + O, labels=[(-1, "0..1", 18, 10), (1, "0..*", 16, -10)])
p.e(src, chunk, ASSOC + O + "exitX=0.15;exitY=1;entryX=0.15;entryY=0;", value="được cắt thành", labels=[(-1, "1", 10, 10), (1, "0..*", 18, -10)])
p.e(src, chap, ASSOC, value="gồm", labels=[(-1, "1", 10, -10), (1, "1..*", -16, -10)])
p.e(topic, chap, ASSOC, value="bao gồm", labels=[(-1, "0..*", -16, -10), (1, "1..*", 16, -10)])
p.e(event, topic, ASSOC, value="thuộc", labels=[(-1, "0..*", 18, 8), (1, "0..*", 18, -8)])
p.e(chunk, image, ASSOC, value="minh hoạ", labels=[(-1, "0..*", 10, -10), (1, "0..*", -16, -10)])
p.e(src, event, ASSOC + O + "exitX=1;exitY=0.85;entryX=0;entryY=0.2;", value="làm căn cứ", pts=[(400, 291), (400, 410)], labels=[(-1, "1", 8, -8), (1, "0..*", -18, -8)])
p.e(rel, image, DEP, value="liên kết đa hình")
p.e(rel, chunk, DEP + O + "exitX=0.5;exitY=1;entryX=0.5;entryY=1;", pts=[(894, 702), (125, 702)])
p.e(hall, etop, COMPO, labels=[(-1, "1", 6, -10), (1, "4", -8, -10)])
p.e(etop, item, COMPO, labels=[(-1, "1", 6, -10), (1, "1..*", -14, -10)])
p.e(item, cite, COMPO, labels=[(-1, "1", 6, -10), (1, "0..*", -14, -10)])
p.e(cite, src, NAV + O + "exitX=1;exitY=0.3;entryX=0;entryY=0.5;", value="trỏ tới", pts=[(1070, 830), (1070, 730), (30, 730), (30, 255)],
    labels=[(-1, "0..*", 18, -10), (1, "1", -10, -10)])
p.e(item, image, NAV + O + "exitX=0.5;exitY=0;entryX=0.5;entryY=1;", value="ảnh tư liệu", labels=[(-1, "0..*", 16, -8), (1, "0..*", 16, 10)])
p.e(user, order, ASSOC, value="đặt", labels=[(-1, "1", 10, 8), (1, "0..*", 16, -8)])
p.e(order, etk, COMPO + O + "exitX=0.5;exitY=1;entryX=0;entryY=0.4;", labels=[(-1, "1", 10, 10), (1, "1..*", -16, -10)])
p.e(etk, ttype, ASSOC + O + "exitX=1;exitY=0.3;entryX=0.5;entryY=1;", value="thuộc loại", labels=[(-1, "0..*", 16, -8), (1, "1", 10, 10)])
p.e(msg, user, ASSOC + "dashed=1;" + O + "exitX=0.5;exitY=1;entryX=0.5;entryY=0;", value="thuộc (dự kiến)", labels=[(-1, "0..*", 18, 10), (1, "0..1", 18, -10)])
pages.append(p)

# ============================================================ 2. Lớp – thành phần hệ thống
p = Page("2. Biểu đồ lớp – Thành phần", 1700, 1060)
title(p, "Biểu đồ lớp – Thành phần hệ thống", "Frontend React gọi backend museum-guide qua đường /mg (Vite proxy → cổng 8077). Backend FastAPI chia lớp API → Service → dữ liệu.")
fe = package(p, "Frontend – React + Vite (frontend/src)", 20, 76, 690, 960, C_FE)
app, _, _ = uml_class(p, "App", ["- lang: Lang", "- active: Zone | null", "- homePanel: string"], ["+ openZone(zone)", "+ backHome()", "+ renderChat(suggestions)"],
                      x=230, y=40, parent=fe, col=C_FE, stereo="component")
nav, _, _ = uml_class(p, "useZoneNavigation", ["- phase: idle | zooming | returning", "- zone: Zone"], ["+ openZone(zone)", "+ backHome()"],
                      x=20, y=40, parent=fe, col=C_FE, stereo="hook")
mt, _, _ = uml_class(p, "MuseumTopics", ["- route: Route", "- entering: string | null"], ["+ openTopic(id, item)", "+ toRoom(intro)"],
                     x=60, y=270, parent=fe, col=C_FE, stereo="component")
room, _, _ = uml_class(p, "RoomView", ["- hall: TopicsHall", "- intro: bool"], ["+ onTopic(id)", "+ onIntro(open)"], x=20, y=470, parent=fe, col=C_FE, stereo="component")
tv, _, _ = uml_class(p, "TopicView", ["- topic: ExhibitTopic", "- itemId: string"], ["+ onItem(id)", "+ step(d)"], x=220, y=470, parent=fe, col=C_FE, stereo="component")
chat, _, _ = uml_class(p, "ChatDock", ["- messages: ChatMessage[]", "- busy: bool"], ["+ send(text)", "+ openImage(i)"], x=450, y=270, parent=fe, col=C_FE, stereo="component")
lb, _, _ = uml_class(p, "Lightbox", ["- images: ChatImage[]", "- index: int"], ["+ next() / prev()", "+ close()"], x=470, y=470, parent=fe, col=C_FE, stereo="component")
audio, _, _ = uml_class(p, "AudioController", ["- status: idle | loading | playing", "- engine: eleven | browser | file", "- muted: bool"],
                        ["+ speak(key, text, lang, voiceId)", "+ toggle(key, text, lang)", "+ stopAll()"], x=60, y=700, parent=fe, col=C_FE, stereo="module audio.ts")
mg, _, _ = uml_class(p, "MgClient", ["+ MG = '/mg'"], ["+ mgGet(path): T", "+ mgChat(message, lang, sessionId)"], x=400, y=720, parent=fe, col=C_FE, stereo="module mg.ts")

be = package(p, "Backend – FastAPI museum-guide (museum-guide/backend/app)", 740, 76, 700, 960, C_BE)
chr_, _, _ = uml_class(p, "ChatRouter", ["POST /api/chat", "GET /api/search"], ["+ chat(req): ChatResponse", "+ search(q, k)"], x=20, y=40, parent=be, col=C_BE, stereo="API")
zr, _, _ = uml_class(p, "ZoneRouter", ["GET /api/zones/{id}", "GET /api/images/{id}/file"], ["+ zone(id)", "+ image_file(id, size)"], x=250, y=40, parent=be, col=C_BE, stereo="API")
nr, _, _ = uml_class(p, "NarrationRouter", ["POST /api/narration/generate", "GET /api/narration/{audio_id}"], ["+ generate(req)", "+ get_audio(audio_id)"],
                     x=470, y=40, parent=be, col=C_BE, stereo="API")
rag, _, _ = uml_class(p, "RagService", ["- index: RetrievalIndex", "- image_index: ImageIndex", "- llm: LLMService", "- min_cov, min_cos: float"],
                      ["+ answer(message, lang, history): RagResult", "- _pick_images(chunks, query)", "- _sources(ctx, cited)"], x=20, y=250, parent=be, col=C_BE, stereo="service")
ri, _, _ = uml_class(p, "RetrievalIndex", ["- chunks: list", "- bm25: BM25", "- dense: Embedder | None"], ["+ search(query, k): Hit[]", "+ expand_with_neighbors(chunks)",
                                                                                                "+ unknown_entities(query)"], x=20, y=520, parent=be, col=C_BE, stereo="service")
bm, _, _ = uml_class(p, "BM25", ["- k1, b: float"], ["+ scores(tokens)"], x=60, y=760, parent=be, col=C_BE)
ii, _, _ = uml_class(p, "ImageIndex", ["- images: list"], ["+ search(query, k)"], x=280, y=560, parent=be, col=C_BE, stereo="service")
llm, _, _ = uml_class(p, "LLMService", ["- settings: Settings"], ["+ chat(messages): LLMResult"], x=280, y=400, parent=be, col=C_BE, stereo="service")
ns, _, _ = uml_class(p, "NarrationService", ["- settings: Settings", "- tts: TTSService"], ["+ generate(db, text, lang, voice)", "+ file_path(db, audio_id)"],
                     x=470, y=250, parent=be, col=C_BE, stereo="service")
tts, _, _ = uml_class(p, "TTSService", ["- settings: Settings"], ["+ available(): bool", "+ synthesize(text, lang, voice): bytes"], x=470, y=470, parent=be, col=C_BE, stereo="service")
repo, _, _ = uml_class(p, "Repository", [], ["+ recent_messages(db, session, n)", "+ save_message(db, …)", "+ load_chunks(db)"], x=260, y=760, parent=be, col=C_BE, stereo="module")

EXS = f"rounded=1;whiteSpace=wrap;html=1;fillColor={C_EXT[0]};strokeColor={C_EXT[1]};fontSize=12;"
oll = p.v("«external»<br><b>Ollama Cloud</b><br>(LLM)", EXS, 1480, 470, 190, 70, raw=True)
el = p.v("«external»<br><b>ElevenLabs API</b><br>(giọng đọc)", EXS, 1480, 560, 190, 70, raw=True)
db = p.v("<b>museum.db</b><br>(SQLite)", "shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;size=10;fillColor=#EEF2FF;strokeColor=#4F46E5;", 1500, 820, 150, 80, raw=True)
zj = p.v("<b>zones.json</b><br>knowledge_base/", "shape=note;size=14;whiteSpace=wrap;html=1;fillColor=#ECFDF5;strokeColor=#0F766E;", 1500, 130, 150, 70, raw=True)
br = p.v("«external»<br><b>Web Speech API</b><br>(giọng trình duyệt)", EXS, 60, 960, 210, 60, raw=True)

p.e(app, nav, NAV, value="dùng")
p.e(app, mt, COMPO + O + "exitX=0.3;exitY=1;entryX=0.5;entryY=0;")
p.e(app, chat, COMPO + O + "exitX=0.8;exitY=1;entryX=0.5;entryY=0;")
p.e(mt, room, COMPO + O + "exitX=0.25;exitY=1;entryX=0.5;entryY=0;")
p.e(mt, tv, COMPO + O + "exitX=0.75;exitY=1;entryX=0.5;entryY=0;")
p.e(chat, lb, COMPO)
p.e(tv, audio, DEP + O + "exitX=0.5;exitY=1;entryX=0.8;entryY=0;", value="speak()")
p.e(app, audio, DEP + O + "exitX=0;exitY=0.75;entryX=0;entryY=0.3;", value="stopAll()", pts=[(50, 270), (50, 780)])
p.e(mt, mg, DEP + O + "exitX=1;exitY=0.7;entryX=0.3;entryY=0;", value="mgGet()")
p.e(chat, mg, DEP + O + "exitX=0.7;exitY=1;entryX=0.7;entryY=0;", value="mgChat()", pts=[(620, 640)])
p.e(audio, br, DEP, value="dự phòng")
HTTP = "endArrow=open;endSize=10;dashed=1;html=1;strokeColor=#1D4ED8;strokeWidth=1.6;fontSize=11;fontColor=#1D4ED8;" + O
p.e(mg, chr_, HTTP + "exitX=1;exitY=0.3;entryX=0;entryY=0.5;", value="HTTP /mg/api/chat", pts=[(740, 820), (740, 175)])
p.e(mg, zr, HTTP + "exitX=1;exitY=0.7;entryX=0.5;entryY=0;", value="HTTP /mg/api/zones", pts=[(730, 840), (730, 106), (1090, 106)])
p.e(audio, nr, HTTP + "exitX=1;exitY=0.85;entryX=0.5;entryY=0;", value="HTTP /mg/api/narration", pts=[(720, 900), (720, 96), (1320, 96)])
p.e(chr_, rag, NAV, value="answer()")
p.e(chr_, repo, NAV + O + "exitX=0;exitY=0.8;entryX=0;entryY=0.5;", pts=[(750, 218), (750, 990), (990, 990)], value="lưu / đọc lịch sử")
p.e(rag, ri, AGGR)
p.e(ri, bm, COMPO)
p.e(rag, ii, AGGR + O + "exitX=1;exitY=0.85;entryX=0;entryY=0.5;")
p.e(rag, llm, AGGR + O + "exitX=1;exitY=0.45;entryX=0;entryY=0.5;")
p.e(nr, ns, NAV, value="generate()")
p.e(ns, tts, AGGR)
p.e(llm, oll, DEP + O + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;", value="HTTPS", pts=[(1460, 446), (1460, 505)])
p.e(tts, el, DEP + O + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;", value="HTTPS")
p.e(repo, db, DEP + O + "exitX=1;exitY=0.5;entryX=0;entryY=0.5;", value="SQLAlchemy")
p.e(ns, db, DEP + O + "exitX=1;exitY=0.8;entryX=0.5;entryY=0;", value="cache Narration")
p.e(zr, zj, DEP + O + "exitX=1;exitY=0.4;entryX=0;entryY=0.5;", value="đọc (lru_cache)")
pages.append(p)


# ============================================================ hoạt động – tiện ích
ACT = "rounded=1;arcSize=30;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#374151;strokeWidth=1.4;fontSize=12;"
DEC = "rhombus;whiteSpace=wrap;html=1;fillColor=#FEF3C7;strokeColor=#B45309;strokeWidth=1.4;fontSize=11;"
FLOW = "endArrow=block;endFill=1;endSize=8;html=1;rounded=1;strokeColor=#374151;strokeWidth=1.4;fontSize=11;labelBackgroundColor=#FFFFFF;edgeStyle=orthogonalEdgeStyle;"


def lanes(pg, names, x0, y0, widths, h, cols):
    xs, x = [], x0
    for n, w, c in zip(names, widths, cols):
        pg.v(n, f"swimlane;html=1;startSize=34;fontStyle=1;fontSize=14;fillColor={c[0]};strokeColor={c[1]};fontColor={c[1]};swimlaneFillColor=#FCFCFD;collapsible=0;",
             x, y0, w, h)
        xs.append((x, w))
        x += w
    return xs


def act(pg, text, cx, cy, w=200, h=46, style=ACT):
    return pg.v(text, style, cx - w / 2, cy - h / 2, w, h)


def dec(pg, text, cx, cy, w=150, h=76):
    return pg.v(text, DEC, cx - w / 2, cy - h / 2, w, h)


def start(pg, cx, cy):
    return pg.v("", "ellipse;html=1;fillColor=#111827;strokeColor=none;", cx - 14, cy - 14, 28, 28)


def end(pg, cx, cy):
    return pg.v("", "ellipse;html=1;shape=endState;fillColor=#111827;strokeColor=#111827;", cx - 16, cy - 16, 32, 32)


def merge(pg, cx, cy):
    return pg.v("", DEC.replace("#FEF3C7", "#FFFFFF"), cx - 18, cy - 18, 36, 36)


def f(pg, a, b, label="", ext="", pts=(), lbl_at=None):
    st = FLOW + ext
    return pg.e(a, b, st, value=label, pts=pts)


# ============================================================ 3. Hoạt động – tham quan & thuyết minh
p = Page("3. Hoạt động – Tham quan & thuyết minh", 1300, 1700)
title(p, "Biểu đồ hoạt động – Tham quan nhà trưng bày và nghe thuyết minh",
      "Khách chọn khu vực trên bản đồ, xem 4 chủ đề và hiện vật, nghe giọng đọc ElevenLabs (có cache, lỗi thì dùng giọng trình duyệt).")
L = lanes(p, ["Khách tham quan", "Giao diện web (frontend)", "Backend museum-guide"], 20, 76, [330, 520, 410], 1600, [C_PLAN, C_FE, C_BE])
K, W, B = (L[0][0] + L[0][1] / 2), (L[1][0] + L[1][1] / 2), (L[2][0] + L[2][1] / 2)
s = start(p, K, 140)
a1 = act(p, "Mở trang web", K, 200)
a2 = act(p, "Hiển thị bản đồ khu di tích, người hướng dẫn chào", W, 200, 260)
a3 = act(p, "Chọn ngôn ngữ (vi / en / zh) và khu vực trên bản đồ", K, 290, 260, 54)
a4 = act(p, "Dừng âm thanh cũ, camera phóng vào khu vực", W, 290, 260)
a5 = act(p, "GET /mg/api/zones/{id}", W, 370, 260)
a6 = act(p, "Đọc zones.json, trả nội dung 3 ngôn ngữ (ảnh, nguồn trích)", B, 370, 300, 54)
d1 = dec(p, "Nhà trưng bày?", W, 470)
a7 = act(p, "Hiển thị phòng 4 chủ đề + Gian khánh tiết", W - 80, 570, 250)
a7b = act(p, "Hiển thị trang khu vực khác (cầu, kỳ đài, …)", W + 150, 570, 200, 54)
a8 = act(p, "Chọn chủ đề / hiện vật", K, 660)
a9 = act(p, "Phóng vào chủ đề, hiển thị lời kể, ảnh tư liệu, nguồn; gắn nhãn “Cần bổ sung nguồn” nếu thiếu tư liệu", W - 80, 660, 300, 70)
m1 = merge(p, W, 770)
d2 = dec(p, "Khách muốn làm gì?", K, 860, 170, 86)
# nghe thuyết minh
a10 = act(p, "Bấm “Nghe thuyết minh”", K - 70, 990, 170)
a11 = act(p, "speak(): POST /mg/api/narration/generate", W, 990, 280)
d3 = dec(p, "Đã có trong cache?", B, 990, 160, 80)
a12 = act(p, "Gọi ElevenLabs theo từng đoạn, ghép mp3, lưu cache + bản ghi Narration", B, 1110, 300, 60)
d4 = dec(p, "ElevenLabs thành công?", B, 1220, 170, 84)
a13 = act(p, "Trả audio_url", B, 1330, 200)
a14 = act(p, "Trả lỗi 503", B + 130, 1220 + 110, 120, 40)
d5 = dec(p, "Có audio_url?", W, 1330, 150, 76)
a15 = act(p, "Phát mp3, người hướng dẫn nhép miệng, thanh tiến trình chạy", W - 110, 1440, 260, 56)
a16 = act(p, "Đọc bằng giọng trình duyệt, tạm ngưng gọi server 5 phút", W + 140, 1440, 220, 56)
m2 = merge(p, W, 1530)
# nhánh khác
a17 = act(p, "Gửi câu hỏi ở thanh chat ⋔<br>(xem biểu đồ Hỏi đáp)", W + 160, 860, 200, 54)
a18 = act(p, "Mở ảnh lớn (Lightbox): phóng to, kéo, chuyển ảnh", W + 160, 940, 200, 54)
a19 = act(p, "Dừng mọi âm thanh, quay về bản đồ", W - 150, 1610, 220)
d6 = dec(p, "Tham quan tiếp?", K, 1610, 150, 76)
e = end(p, K - 110, 1610)

f(p, s, a1)
f(p, a1, a2)
f(p, a2, a3, ext="exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
f(p, a3, a4)
f(p, a4, a5)
f(p, a5, a6)
f(p, a6, d1, ext="exitX=0.5;exitY=1;entryX=1;entryY=0.5;", pts=[(B, 470)])
f(p, d1, a7, "[có]", ext="exitX=0;exitY=0.5;entryX=0.5;entryY=0;")
f(p, d1, a7b, "[không]", ext="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")
f(p, a7, a8, ext="exitX=0;exitY=0.5;entryX=0.5;entryY=0;")
f(p, a8, a9)
f(p, a9, m1, ext="exitX=0.5;exitY=1;entryX=0;entryY=0.5;")
f(p, a7b, m1, ext="exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
f(p, m1, d2, ext="exitX=0.5;exitY=1;entryX=1;entryY=0.5;", pts=[(W, 860)])
f(p, d2, a10, "[nghe]", ext="exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
f(p, a10, a11)
f(p, a11, d3)
f(p, d3, a12, "[chưa]", ext="exitX=0.5;exitY=1;entryX=0.5;entryY=0;")
f(p, d3, a13, "[có]", ext="exitX=1;exitY=0.5;entryX=1;entryY=0.5;", pts=[(B + 190, 990), (B + 190, 1330)])
f(p, a12, d4)
f(p, d4, a13, "[có]")
f(p, d4, a14, "[không]", ext="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")
f(p, a13, d5)
f(p, a14, d5, ext="exitX=0.5;exitY=1;entryX=0.5;entryY=1;", pts=[(B + 130, 1380), (W, 1380)])
f(p, d5, a15, "[có]", ext="exitX=0;exitY=0.5;entryX=0.5;entryY=0;")
f(p, d5, a16, "[không]", ext="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")
f(p, a15, m2, ext="exitX=0.5;exitY=1;entryX=0;entryY=0.5;")
f(p, a16, m2, ext="exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
f(p, m2, m1, ext="exitX=1;exitY=0.5;entryX=1;entryY=0.5;", pts=[(L[1][0] + L[1][1] - 14, 1530), (L[1][0] + L[1][1] - 14, 770)])
f(p, d2, a17, "[hỏi trợ lý]", ext="exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
f(p, d2, a18, "[xem ảnh]", ext="exitX=1;exitY=0.75;entryX=0;entryY=0.5;", pts=[(K + 120, 940)])
f(p, a17, m1, ext="exitX=0.5;exitY=0;entryX=1;entryY=0.5;", pts=[(W + 160, 770)])
f(p, a18, m1, ext="exitX=1;exitY=0.5;entryX=1;entryY=0.5;", pts=[(W + 280, 940), (W + 280, 770)])
f(p, d2, a8, "[đổi hiện vật]", ext="exitX=0;exitY=0.5;entryX=0;entryY=0.5;", pts=[(K - 140, 860), (K - 140, 660)])
f(p, d2, a19, "[rời khu vực]", ext="exitX=0;exitY=0.75;entryX=0.5;entryY=0;", pts=[(K - 120, 880), (K - 120, 1560), (W - 150, 1560)])
f(p, a19, d6, ext="exitX=0;exitY=0.5;entryX=1;entryY=0.5;")
f(p, d6, e, "[không]")
f(p, d6, a3, "[có]", ext="exitX=0.5;exitY=0;entryX=0;entryY=0.5;", pts=[(K, 1500), (L[0][0] + 16, 1500), (L[0][0] + 16, 290)])
pages.append(p)

# ============================================================ 4. Hoạt động – hỏi đáp
p = Page("4. Hoạt động – Hỏi đáp trợ lý ảo", 1300, 1500)
title(p, "Biểu đồ hoạt động – Hỏi đáp với trợ lý ảo (RAG)", "Câu trả lời chỉ dựa trên tư liệu có nguồn; thiếu bằng chứng thì từ chối, LLM lỗi thì trả lời trích xuất.")
L = lanes(p, ["Khách tham quan", "Giao diện web (ChatDock)", "Backend museum-guide (RAG)"], 20, 76, [330, 420, 510], 1400, [C_PLAN, C_FE, C_BE])
K, W, B = (L[0][0] + L[0][1] / 2), (L[1][0] + L[1][1] / 2), (L[2][0] + L[2][1] / 2)
s = start(p, K, 140)
a1 = act(p, "Nhập câu hỏi (hoặc chọn câu gợi ý), bấm Gửi", K, 210, 240, 54)
a2 = act(p, "Hiển thị câu hỏi, trạng thái “đang trả lời”", W, 210, 260)
a3 = act(p, "POST /mg/api/chat (message, language, session_id)", W, 300, 280)
a4 = act(p, "Lấy 6 tin nhắn gần nhất của phiên (ChatMessage)", B, 300, 300)
a5 = act(p, "Phân loại câu hỏi; ghép với câu trước nếu là câu hỏi nối tiếp", B, 390, 320, 54)
a6 = act(p, "Tìm kiếm lai BM25 + TF-IDF ký tự, mở rộng từ điển thuật ngữ", B, 480, 320, 54)
d1 = dec(p, "Đủ bằng chứng?", B, 580, 160, 80)
a7 = act(p, "Trả lời “chưa đủ tư liệu”", B + 175, 680, 150, 54)
a8 = act(p, "Mở rộng đoạn lân cận, chọn ảnh liên quan, dựng ngữ cảnh có đánh số nguồn", B - 60, 680, 300, 60)
a9 = act(p, "Gọi LLM (Ollama) sinh câu trả lời dạng JSON", B - 60, 780, 300)
d2 = dec(p, "LLM lỗi?", B - 60, 870, 130, 70)
a10 = act(p, "Trả lời trích xuất từ tư liệu (dự phòng)", B + 150, 960, 170, 54)
a11 = act(p, "Kiểm tra trích dẫn, bỏ nguồn / ảnh không có trong ngữ cảnh", B - 60, 960, 280, 54)
m1 = merge(p, B, 1060)
a12 = act(p, "Lưu câu hỏi + câu trả lời vào ChatMessage", B, 1140, 290)
a13 = act(p, "Hiển thị câu trả lời, danh sách nguồn, ảnh thu nhỏ", W, 1140, 280)
d3 = dec(p, "Bấm vào ảnh?", K, 1240, 150, 76)
a14 = act(p, "Mở Lightbox: xem ảnh lớn, phóng to, chuyển ảnh", W, 1240, 270)
m2 = merge(p, K, 1330)
d4 = dec(p, "Hỏi tiếp?", K, 1410, 130, 70)
e = end(p, K + 130, 1410)

f(p, s, a1)
f(p, a1, a2)
f(p, a2, a3)
f(p, a3, a4)
f(p, a4, a5)
f(p, a5, a6)
f(p, a6, d1)
f(p, d1, a7, "[không]", ext="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")
f(p, d1, a8, "[có]", ext="exitX=0;exitY=0.5;entryX=0.5;entryY=0;")
f(p, a8, a9)
f(p, a9, d2)
f(p, d2, a10, "[có]", ext="exitX=1;exitY=0.5;entryX=0.5;entryY=0;")
f(p, d2, a11, "[không]")
f(p, a11, m1, ext="exitX=0.5;exitY=1;entryX=0;entryY=0.5;")
f(p, a10, m1, ext="exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
f(p, a7, m1, ext="exitX=1;exitY=0.5;entryX=1;entryY=0.5;", pts=[(L[2][0] + L[2][1] - 14, 680), (L[2][0] + L[2][1] - 14, 1060)])
f(p, m1, a12)
f(p, a12, a13)
f(p, a13, d3, ext="exitX=0.5;exitY=1;entryX=0.5;entryY=0;", pts=[(W, 1190), (K, 1190)])
f(p, d3, a14, "[có]")
f(p, d3, m2, "[không]")
f(p, a14, m2, ext="exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
f(p, m2, d4)
f(p, d4, e, "[không]")
f(p, d4, a1, "[có]", ext="exitX=0;exitY=0.5;entryX=0;entryY=0.5;", pts=[(L[0][0] + 20, 1410), (L[0][0] + 20, 210)])
pages.append(p)


# ============================================================ tuần tự – tiện ích
class Seq:
    def __init__(self, pg, parts, x0=40, gap=170, top=90, h=1200):
        self.pg, self.x, self.top, self.h = pg, {}, top, h
        for i, (key, label, kind) in enumerate(parts):
            cx = x0 + i * gap + gap / 2
            self.x[key] = cx
            if kind == "actor":
                st = "shape=umlLifeline;participant=umlActor;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;recursiveResize=0;verticalAlign=top;spacingTop=36;outlineConnect=0;fontSize=12;size=50;fillColor=#FFFFFF;strokeColor=#374151;"
                pg.v(label, st, cx - 20, top, 40, h)
            else:
                col = {"fe": C_FE, "be": C_BE, "ext": C_EXT, "data": C_ENT}[kind]
                st = (f"shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;recursiveResize=0;outlineConnect=0;"
                      f"fontSize=12;size=50;fillColor={col[0]};strokeColor={col[1]};fontStyle=1;")
                pg.v(label, st, cx - 72, top, 144, h, raw=True)

    def act(self, key, y1, y2, dx=0):
        self.pg.v("", "html=1;points=[];fillColor=#FFFFFF;strokeColor=#374151;", self.x[key] - 6 + dx, y1, 12, y2 - y1)

    def msg(self, a, b, y, text, ret=False, dxa=6, dxb=-6):
        xa, xb = self.x[a], self.x[b]
        if xa > xb:
            dxa, dxb = -dxa, -dxb
        st = ("html=1;verticalAlign=bottom;fontSize=11;labelBackgroundColor=none;" +
              ("dashed=1;endArrow=open;endSize=8;strokeColor=#6B7280;" if ret else "endArrow=block;endFill=1;endSize=8;strokeColor=#111827;"))
        self.pg.e(None, None, st, value=text, sp=(xa + dxa, y), tp=(xb + dxb, y))

    def self_msg(self, a, y, text, h=26):
        x = self.x[a] + 6
        st = "html=1;align=left;spacingLeft=4;verticalAlign=middle;fontSize=11;endArrow=block;endFill=1;endSize=8;strokeColor=#111827;labelBackgroundColor=none;"
        self.pg.e(None, None, st, value=text, sp=(x, y), tp=(x + 6, y + h), pts=[(x + 34, y), (x + 34, y + h)])

    def frame(self, kind, x1, y1, x2, y2, guard="", seps=()):
        self.pg.v(kind, "shape=umlFrame;whiteSpace=wrap;html=1;width=60;height=24;fontStyle=1;fontSize=12;fillColor=none;strokeColor=#7C3AED;fontColor=#7C3AED;"
                        "swimlaneFillColor=none;", x1, y1, x2 - x1, y2 - y1)
        if guard:
            self.pg.v(guard, "text;html=1;fontSize=11;fontColor=#7C3AED;align=left;", x1 + 66, y1 + 2, 360, 20)
        for y, g in seps:
            self.pg.e(None, None, "endArrow=none;dashed=1;html=1;strokeColor=#7C3AED;", sp=(x1, y), tp=(x2, y))
            self.pg.v(g, "text;html=1;fontSize=11;fontColor=#7C3AED;align=left;", x1 + 8, y + 2, 360, 20)


# ============================================================ 5. Tuần tự – hỏi đáp
p = Page("5. Tuần tự – Hỏi đáp chatbot", 1640, 1260)
title(p, "Biểu đồ tuần tự – Hỏi đáp với trợ lý ảo", "Luồng POST /mg/api/chat: lịch sử phiên → truy hồi tư liệu → cổng bằng chứng → LLM → kiểm tra trích dẫn → lưu phiên.")
S = Seq(p, [("u", "Khách", "actor"), ("cd", "ChatDock", "fe"), ("mg", "MgClient", "fe"), ("cr", "ChatRouter", "be"), ("rp", "Repository<br>(SQLite)", "be"),
            ("rag", "RagService", "be"), ("ri", "RetrievalIndex", "be"), ("llm", "LLMService", "be"), ("ol", "Ollama Cloud", "ext")], x0=20, gap=176, top=80, h=1160)
y = 170
S.msg("u", "cd", y, "1: nhập câu hỏi, bấm Gửi"); y += 36
S.self_msg("cd", y, "2: hiện câu hỏi, “đang trả lời”"); y += 50
S.msg("cd", "mg", y, "3: mgChat(message, lang, sessionId)"); y += 36
S.msg("mg", "cr", y, "4: POST /mg/api/chat"); y += 36
S.msg("cr", "rp", y, "5: recent_messages(session_id, 6)"); y += 30
S.msg("rp", "cr", y, "6: history", ret=True); y += 36
S.msg("cr", "rag", y, "7: answer(message, lang, history)"); ya = y; y += 24
S.self_msg("rag", y, "8: classify(), ghép câu nối tiếp"); y += 50
S.msg("rag", "ri", y, "9: search(query, k)"); y += 30
S.msg("ri", "rag", y, "10: hits (điểm, độ phủ)", ret=True); y += 24
S.self_msg("rag", y, "11: evidence_ok(hits)"); y += 52
fa = y; y += 34
S.msg("rag", "cr", y, "12: payload “chưa đủ tư liệu”", ret=True); y += 26
sep1 = y; y += 34
S.msg("rag", "ri", y, "13: expand_with_neighbors(chunks)"); y += 24
S.self_msg("rag", y, "14: _pick_images(), build_context()"); y += 50
S.msg("rag", "llm", y, "15: chat(messages)"); yl = y; y += 30
S.msg("llm", "ol", y, "16: POST /api/chat (JSON mode)"); y += 30
S.msg("ol", "llm", y, "17: nội dung JSON", ret=True); y += 30
S.msg("llm", "rag", y, "18: LLMResult", ret=True); S.act("llm", yl - 4, y + 4); y += 20
fb = y; y += 34
S.self_msg("rag", y, "19: _fallback(): trả lời trích xuất"); y += 44
sep2 = y; y += 30
S.self_msg("rag", y, "20: validate_llm_output(): kiểm trích dẫn"); y += 46
p_fb2 = y; y += 20
S.msg("rag", "cr", y, "21: RagResult(answer, sources, images)", ret=True); y += 20
fa2 = y
S.act("rag", ya - 4, y - 16)
S.frame("alt", S.x["cr"] - 40, fa, S.x["ol"] + 70, fa2, "[không đủ bằng chứng]", [(sep1, "[đủ bằng chứng]")])
S.frame("alt", S.x["rag"] - 30, fb, S.x["ol"] + 50, p_fb2, "[LLM lỗi / hết thời gian]", [(sep2, "[LLM trả lời]")])
y += 30
S.msg("cr", "rp", y, "22: save_message(user), save_message(assistant)"); y += 34
S.msg("cr", "mg", y, "23: JSON (answer, sources, images)", ret=True); S.act("cr", 268, y + 4); y += 34
S.msg("mg", "cd", y, "24: ChatResult", ret=True); y += 34
S.msg("cd", "u", y, "25: câu trả lời + nguồn + ảnh thu nhỏ", ret=True); S.act("cd", 166, y + 4); y += 40
o1 = y; y += 34
S.msg("u", "cd", y, "26: bấm ảnh"); y += 24
S.self_msg("cd", y, "27: mở Lightbox (phóng to, chuyển ảnh)"); y += 46
S.frame("opt", S.x["u"] - 40, o1, S.x["mg"] + 40, y, "[khách bấm vào ảnh]")
pages.append(p)

# ============================================================ 6. Tuần tự – xem hiện vật & thuyết minh
p = Page("6. Tuần tự – Hiện vật & thuyết minh", 1780, 1340)
title(p, "Biểu đồ tuần tự – Xem hiện vật trong nhà trưng bày và nghe thuyết minh",
      "Nội dung chủ đề lấy từ zones.json; giọng đọc ElevenLabs có cache theo hash(model, giọng, ngôn ngữ, văn bản); lỗi thì dùng giọng trình duyệt.")
S = Seq(p, [("u", "Khách", "actor"), ("mt", "MuseumTopics /<br>TopicView", "fe"), ("au", "AudioController", "fe"), ("mg", "MgClient", "fe"),
            ("zr", "ZoneRouter", "be"), ("nr", "NarrationRouter", "be"), ("ns", "NarrationService", "be"), ("tts", "TTSService", "be"),
            ("el", "ElevenLabs API", "ext")], x0=20, gap=190, top=80, h=1240)
y = 170
S.msg("u", "mt", y, "1: vào Nhà trưng bày"); y += 36
S.msg("mt", "mg", y, "2: mgGet('/api/zones/museum')"); y += 34
S.msg("mg", "zr", y, "3: GET /mg/api/zones/museum"); y += 24
S.self_msg("zr", y, "4: đọc zones.json (cache)"); y += 48
S.msg("zr", "mg", y, "5: museum.topics", ret=True); y += 30
S.msg("mg", "mt", y, "6: TopicsHall", ret=True); y += 24
S.self_msg("mt", y, "7: vẽ phòng, ghim 4 chủ đề"); y += 52
S.msg("u", "mt", y, "8: bấm chủ đề / hiện vật"); y += 34
S.msg("mt", "au", y, "9: stopAll()"); y += 24
S.self_msg("mt", y, "10: camera phóng, route #museum/topic-N"); y += 46
S.self_msg("mt", y, "11: hiện lời kể, ảnh, nguồn, nhãn “Cần bổ sung nguồn”"); y += 56
S.msg("u", "mt", y, "12: bấm “Nghe thuyết minh”"); y += 34
S.msg("mt", "au", y, "13: speak(key, text, lang, voiceId)"); ya = y; y += 34
S.msg("au", "nr", y, "14: POST /mg/api/narration/generate"); yn = y; y += 34
S.msg("nr", "ns", y, "15: generate(db, text, lang, voice)"); yns = y; y += 24
S.self_msg("ns", y, "16: audio_id = hash(…)"); y += 50
f1 = y; y += 34
S.msg("ns", "nr", y, "17: thông tin audio (cached)", ret=True); y += 26
sp1 = y; y += 34
l1 = y; y += 30
S.msg("ns", "tts", y, "18: synthesize(seg, lang, voice)"); yt = y; y += 30
S.msg("tts", "el", y, "19: POST text-to-speech"); y += 30
S.msg("el", "tts", y, "20: mp3", ret=True); y += 30
S.msg("tts", "ns", y, "21: bytes", ret=True); S.act("tts", yt - 4, y + 4); y += 20
l2 = y; y += 16
S.self_msg("ns", y, "22: ghi mp3 + bản ghi Narration"); y += 50
S.msg("ns", "nr", y, "23: thông tin audio", ret=True); S.act("ns", yns - 4, y + 4); y += 20
f2 = y
S.frame("loop", S.x["ns"] - 40, l1, S.x["el"] + 80, l2, "[mỗi đoạn văn bản ≤ tts_chunk_chars]")
S.frame("alt", S.x["nr"] - 40, f1, S.x["el"] + 96, f2, "[đã có trong cache]", [(sp1, "[chưa có]")])
y += 30
S.msg("nr", "au", y, "24: { audio_id, audio_url }  hoặc 503 nếu lỗi", ret=True); S.act("nr", yn - 4, y + 4); y += 30
g1 = y; y += 34
S.msg("au", "nr", y, "25: GET audio_url"); y += 30
S.msg("nr", "au", y, "26: mp3", ret=True); y += 24
S.self_msg("au", y, "27: phát audio, cập nhật trạng thái"); y += 50
gs = y; y += 30
S.self_msg("au", y, "28: speechSynthesis (giọng trình duyệt),<br>ngưng gọi server 5 phút"); y += 56
S.frame("alt", S.x["au"] - 40, g1, S.x["nr"] + 80, y, "[có audio_url]", [(gs, "[503 / lỗi mạng]")])
S.msg("au", "mt", y + 20, "29: trạng thái “đang đọc” (người hướng dẫn nhép miệng)", ret=True); S.act("au", ya - 4, y + 24); y += 64
S.msg("u", "mt", y, "30: Esc / về phòng / đổi khu vực"); y += 34
S.msg("mt", "au", y, "31: stopAll()"); y += 30
S.act("mt", 166, y)
pages.append(p)

out = "/home/claude/out/bieu-do-uml-vi-tuyen-17.drawio"
open(out, "w", encoding="utf-8").write('<mxfile host="app.diagrams.net">' + "".join(pg.xml(i) for i, pg in enumerate(pages)) + "</mxfile>")
print("ok", out, [len(pg.cells) for pg in pages])
