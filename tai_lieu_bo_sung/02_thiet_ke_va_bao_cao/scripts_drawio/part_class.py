POS = {}


def K_(pg, name, attrs, methods=None, *, col, pkg, rx, ry, stereo=None, dashed=False):
    """Đặt lớp tại toạ độ tương đối (rx, ry) trong package pkg=(id, ax, ay); lưu toạ độ tuyệt đối vào POS."""
    pid, ax, ay = pkg
    cid, w, h = uml_class(pg, name, attrs, methods, x=rx, y=ry, col=col, stereo=stereo, parent=pid, dashed=dashed)
    POS[cid] = (ax + rx, ay + ry, w, h)
    return cid


def cx(c):
    x, y, w, h = POS[c]
    return x + w / 2


def cy(c):
    x, y, w, h = POS[c]
    return y + h / 2


def top(c):
    return POS[c][1]


def bot(c):
    x, y, w, h = POS[c]
    return y + h


def left(c):
    return POS[c][0]


def right(c):
    x, y, w, h = POS[c]
    return x + w


def EX(ex, ey, nx, ny):
    return f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;entryX={nx};entryY={ny};entryDx=0;entryDy=0;"


COMPO = COMPO.replace("diamondThin", "diamond").replace("startSize=14", "startSize=12")
AGGR = AGGR.replace("diamondThin", "diamond").replace("startSize=14", "startSize=12")

# ============================================================ 1. Lớp – dữ liệu
p = Page("1. Biểu đồ lớp – Dữ liệu", 1640, 1220)
title(p, "Biểu đồ lớp – Mô hình dữ liệu", "SQLite (museum.db) lưu kho tư liệu, phiên chat và cache giọng đọc; JSON (zones.json) lưu nội dung trưng bày đã biên soạn; "
                                         "nhóm tài khoản / vé là phần mở rộng dự kiến (viền nét đứt).")
P1 = (package(p, "Kho tư liệu – SQLite (museum.db)", 20, 76, 900, 690, C_ENT), 20, 76)
c0, c1, c2, r1, r2, r3 = 20, 330, 640, 44, 290, 500
topic = K_(p, "Topic", ["+ topic_id: str «PK»", "+ order: int", "+ title_vi / en / zh: str", "+ chapter_ids: list"], col=C_ENT, pkg=P1, rx=c0, ry=r1, stereo="entity")
chap = K_(p, "Chapter", ["+ chapter_id: str «PK»", "+ order: int", "+ title_vi / en / zh: str", "+ printed_start: int", "+ printed_end: int"],
          col=C_ENT, pkg=P1, rx=c1, ry=r1, stereo="entity")
src = K_(p, "Source", ["+ source_id: str «PK»", "+ title: str", "+ author: str", "+ source_type: str", "+ classification: str", "+ url: str", "+ verification_status: str"],
         col=C_ENT, pkg=P1, rx=c2, ry=r1, stereo="entity")
event = K_(p, "Event", ["+ event_id: str «PK»", "+ date_iso: str", "+ title_vi / en / zh: str", "+ summary_vi: text", "+ source_id: str «FK»", "+ printed_page: int",
                        "+ topic_ids: list"], col=C_ENT, pkg=P1, rx=c0, ry=r2, stereo="entity")
page = K_(p, "Page", ["+ id: int «PK»", "+ source_id: str «FK»", "+ chapter_id: str «FK»", "+ printed_page: int", "+ ocr_text: text", "+ needs_review: bool"],
          col=C_ENT, pkg=P1, rx=c1, ry=r2, stereo="entity")
chunk = K_(p, "Chunk", ["+ chunk_id: str «PK»", "+ source_id: str «FK»", "+ chapter_id: str", "+ printed_page: int", "+ content: text", "+ image_ids: list",
                        "+ keywords: list", "+ confidence: str"], col=C_ENT, pkg=P1, rx=c2, ry=r2, stereo="entity")
rel = K_(p, "Relation", ["+ id: int «PK»", "+ from_type, from_id: str", "+ to_type, to_id: str", "+ relation: str", "+ confidence: str"],
         col=C_ENT, pkg=P1, rx=c1, ry=r3, stereo="entity")
image = K_(p, "Image", ["+ image_id: str «PK»", "+ kind: str", "+ source_id: str", "+ title / title_en / title_zh: str", "+ image_path: str", "+ historical_context: text",
                        "+ rights_status: str"], col=C_ENT, pkg=P1, rx=c2, ry=r3 + 40, stereo="entity")

P2 = (package(p, "Phiên & cache – SQLite", 950, 76, 670, 330, C_SES), 950, 76)
msg = K_(p, "ChatMessage", ["+ id: int «PK»", "+ session_id: str", "+ role: str (user | assistant)", "+ content: text", "+ language: str", "+ created_at: datetime"],
         col=C_SES, pkg=P2, rx=30, ry=44, stereo="entity")
narr = K_(p, "Narration", ["+ audio_id: str «PK» (hash)", "+ language: str", "+ voice_id: str", "+ model: str", "+ path: str (mp3)", "+ status: str", "+ created_at: datetime"],
          col=C_SES, pkg=P2, rx=360, ry=44, stereo="entity")

P3 = (package(p, "Nội dung trưng bày – JSON (zones.json)", 20, 790, 900, 410, C_JSON), 20, 790)
hall = K_(p, "TopicsHall", ["+ background: str", "+ width, height: int", "+ intro: Intro", "+ needs_label: L3"], col=C_JSON, pkg=P3, rx=20, ry=60, stereo="JSON")
etop = K_(p, "ExhibitTopic", ["+ id: str (topic-1..4)", "+ no: int", "+ title, subtitle: L3", "+ room: [x, y]", "+ focus: [x, y, zoom]", "+ scene: Scene"],
          col=C_JSON, pkg=P3, rx=225, ry=60, stereo="JSON")
item = K_(p, "TopicItem", ["+ id: str", "+ label: L3", "+ paragraphs: L3<list>", "+ images: list", "+ needs_source: bool", "+ needs_note: L3", "+ links: list"],
          col=C_JSON, pkg=P3, rx=455, ry=60, stereo="JSON")
cite = K_(p, "Citation", ["+ source_id: str", "+ printed_page: int", "+ provision: str", "+ anchor: str", "+ verified_anchor: bool"],
          col=C_JSON, pkg=P3, rx=690, ry=60, stereo="JSON")
note(p, "L3 = nội dung 3 ngôn ngữ { vi, en, zh }.<br>needs_source = true → giao diện gắn nhãn “Cần bổ sung nguồn”.<br>verified_anchor: trích dẫn sách đã đối chiếu với OCR của trang.",
     60, 1110, 560, 66)

P4 = (package(p, "Mở rộng – tài khoản & bán vé (dự kiến)", 950, 430, 670, 770, C_PLAN), 950, 430)
user = K_(p, "UserAccount", ["+ user_id: str «PK»", "+ email: str", "+ password_hash: str", "+ role: str (visitor | admin, tối đa 2 admin)", "+ created_at: datetime"],
          col=C_PLAN, pkg=P4, rx=30, ry=50, stereo="entity", dashed=True)
order = K_(p, "TicketOrder", ["+ order_id: str «PK»", "+ user_id: str «FK»", "+ total: int", "+ status: str", "+ created_at: datetime"],
           col=C_PLAN, pkg=P4, rx=30, ry=300, stereo="entity", dashed=True)
ttype = K_(p, "TicketType", ["+ type_id: str «PK»", "+ name: str", "+ price: int", "+ valid_days: int"], col=C_PLAN, pkg=P4, rx=420, ry=300, stereo="entity", dashed=True)
etk = K_(p, "ETicket", ["+ ticket_id: str «PK»", "+ order_id: str «FK»", "+ type_id: str «FK»", "+ qr_code: str", "+ status: str", "+ checked_at: datetime"],
         ["+ check_in(): bool"], col=C_PLAN, pkg=P4, rx=220, ry=530, stereo="entity", dashed=True)

O = ORTH
p.e(topic, chap, ASSOC, value="bao gồm", labels=[(-1, "0..*", 0, -10), (1, "1..*", 0, -10)])
p.e(src, chap, ASSOC, value="gồm", labels=[(-1, "1", 0, -10), (1, "1..*", 0, -10)])
p.e(event, topic, ASSOC, value="thuộc", labels=[(-1, "0..*", 18, 6), (1, "0..*", 18, -6)])
p.e(chap, page, ASSOC, labels=[(-1, "0..1", 18, 6), (1, "0..*", 18, -6)])
p.e(src, page, ASSOC + EX(0.25, 1, 1, 0.25), labels=[(-1, "1", 10, 4), (1, "0..*", 6, -10)])
p.e(src, chunk, ASSOC, value="được cắt thành", labels=[(-1, "1", 12, 6), (1, "0..*", 18, -6)])
p.e(chunk, image, ASSOC, value="minh hoạ", labels=[(-1, "0..*", 18, 6), (1, "0..*", 18, -6)])
p.e(src, event, ASSOC + O + EX(0.5, 0, 0, 0.5), value="làm căn cứ", pts=[(cx(src), top(src) - 18), (30, top(src) - 18), (30, cy(event))],
    labels=[(-1, "1", 10, -6), (1, "0..*", -14, -8)])
p.e(rel, image, DEP + EX(1, 0.7, 0, 0.45), value="liên kết đa hình")
p.e(rel, chunk, DEP + EX(1, 0.15, 0, 0.85))
p.e(hall, etop, COMPO, labels=[(-1, "1", 4, -10), (1, "4", -6, -10)])
p.e(etop, item, COMPO, labels=[(-1, "1", 4, -10), (1, "1..*", -12, -10)])
p.e(item, cite, COMPO, labels=[(-1, "1", 4, -10), (1, "0..*", -12, -10)])
p.e(cite, src, NAV + O + EX(1, 0.3, 1, 0.5), value="trỏ tới", pts=[(935, top(cite) + 0.3 * POS[cite][3]), (935, cy(src))],
    labels=[(-1, "0..*", 14, -10), (1, "1", 12, -10)])
p.e(item, image, NAV + O + EX(0.5, 0, 0.5, 1), value="ảnh tư liệu", pts=[(cx(item), 776), (cx(image), 776)],
    labels=[(-1, "0..*", 18, -12), (1, "0..*", 18, 12)])
p.e(msg, user, ASSOC + "dashed=1;" + O + EX(0.5, 1, 0.5, 0), value="thuộc (dự kiến)", labels=[(-1, "0..*", 18, 10), (1, "0..1", 18, -10)])
p.e(user, order, ASSOC, value="đặt", labels=[(-1, "1", 10, 8), (1, "0..*", 16, -8)])
p.e(order, etk, COMPO + O + EX(0.5, 1, 0, 0.5), labels=[(-1, "1", 10, 10), (1, "1..*", -14, -10)])
p.e(etk, ttype, ASSOC + O + EX(1, 0.5, 0.5, 1), value="thuộc loại", labels=[(-1, "0..*", 14, -10), (1, "1", 10, 10)])
pages.append(p)

# ============================================================ 2. Lớp – thành phần hệ thống
p = Page("2. Biểu đồ lớp – Thành phần", 1920, 1060)
title(p, "Biểu đồ lớp – Thành phần hệ thống", "Frontend React gọi backend museum-guide qua đường /mg (Vite proxy → cổng 8077). Backend FastAPI chia lớp API → Service → dữ liệu.")
FE = (package(p, "Frontend – React + Vite (frontend/src)", 20, 76, 910, 960, C_FE), 20, 76)
q1, q2, q3, q4 = 20, 240, 460, 680
s1, s2, s3, s4, s5 = 44, 250, 480, 700, 880
nav = K_(p, "useZoneNavigation", ["- phase: idle | zooming | returning", "- zone: Zone"], ["+ openZone(zone)", "+ backHome()"], col=C_FE, pkg=FE, rx=q1, ry=s1, stereo="hook")
app = K_(p, "App", ["- lang: Lang", "- active: Zone | null"], ["+ openZone(zone)", "+ backHome()", "+ renderChat(suggestions)"], col=C_FE, pkg=FE, rx=q2 + 20, ry=s1,
         stereo="component")
chat = K_(p, "ChatDock", ["- messages: ChatMessage[]", "- busy: bool"], ["+ send(text)", "+ openImage(i)"], col=C_FE, pkg=FE, rx=q3, ry=s1, stereo="component")
lb = K_(p, "Lightbox", ["- images: ChatImage[]", "- index: int"], ["+ next() / prev()", "+ close()"], col=C_FE, pkg=FE, rx=q4 + 20, ry=s1, stereo="component")
mt = K_(p, "MuseumTopics", ["- route: Route", "- entering: string | null"], ["+ openTopic(id, item)", "+ toRoom(intro)"], col=C_FE, pkg=FE, rx=q2 + 20, ry=s2,
        stereo="component")
mg = K_(p, "MgClient", ["+ MG = '/mg'"], ["+ mgGet(path): T", "+ mgChat(message, lang, sessionId)"], col=C_FE, pkg=FE, rx=q4, ry=s2, stereo="module mg.ts")
room = K_(p, "RoomView", ["- hall: TopicsHall", "- intro: bool"], ["+ onTopic(id)", "+ onIntro(open)"], col=C_FE, pkg=FE, rx=q1 + 20, ry=s3, stereo="component")
tv = K_(p, "TopicView", ["- topic: ExhibitTopic", "- itemId: string"], ["+ onItem(id)", "+ step(d)"], col=C_FE, pkg=FE, rx=q2 + 60, ry=s3, stereo="component")
audio = K_(p, "AudioController", ["- status: idle | loading | playing", "- engine: eleven | browser | file", "- muted: bool"],
           ["+ speak(key, text, lang, voiceId)", "+ toggle(key, text, lang)", "+ stopAll()"], col=C_FE, pkg=FE, rx=q4 - 20, ry=s4, stereo="module audio.ts")

BE = (package(p, "Backend – FastAPI museum-guide (museum-guide/backend/app)", 960, 76, 730, 960, C_BE), 960, 76)
b1, b2, b3 = 20, 250, 500
zr = K_(p, "ZoneRouter", ["GET /api/zones/{id}", "GET /api/images/{id}/file"], ["+ zone(id)", "+ image_file(id, size)"], col=C_BE, pkg=BE, rx=b1, ry=s1, stereo="API")
repo = K_(p, "Repository", [], ["+ recent_messages(db, session, n)", "+ save_message(db, …)", "+ load_chunks(db)"], col=C_BE, pkg=BE, rx=b2 + 10, ry=s1, stereo="module")
chr_ = K_(p, "ChatRouter", ["POST /api/chat", "GET /api/search"], ["+ chat(req): ChatResponse", "+ search(q, k)"], col=C_BE, pkg=BE, rx=b1, ry=s2, stereo="API")
rag = K_(p, "RagService", ["- index: RetrievalIndex", "- image_index: ImageIndex", "- llm: LLMService", "- min_cov, min_cos: float"],
         ["+ answer(message, lang, history): RagResult", "- _pick_images(chunks, query)", "- _sources(ctx, cited)"], col=C_BE, pkg=BE, rx=b2 - 20, ry=s2, stereo="service")
llm = K_(p, "LLMService", ["- settings: Settings"], ["+ chat(messages): LLMResult"], col=C_BE, pkg=BE, rx=b3 + 20, ry=s2, stereo="service")
ii = K_(p, "ImageIndex", ["- images: list"], ["+ search(query, k)"], col=C_BE, pkg=BE, rx=b3 + 40, ry=s2 + 118, stereo="service")
ri = K_(p, "RetrievalIndex", ["- chunks: list", "- bm25: BM25", "- dense: Embedder | None"], ["+ search(query, k): Hit[]", "+ expand_with_neighbors(chunks)",
                                                                                         "+ unknown_entities(query)"], col=C_BE, pkg=BE, rx=b2 - 20, ry=s3, stereo="service")
bm = K_(p, "BM25", ["- k1, b: float"], ["+ scores(tokens)"], col=C_BE, pkg=BE, rx=b3 + 60, ry=s3 + 30)
nr = K_(p, "NarrationRouter", ["POST /api/narration/generate", "GET /api/narration/{audio_id}"], ["+ generate(req)", "+ get_audio(audio_id)"], col=C_BE, pkg=BE, rx=b1,
        ry=s4, stereo="API")
ns = K_(p, "NarrationService", ["- settings: Settings", "- tts: TTSService", "- cache: bảng Narration + file mp3"], ["+ generate(db, text, lang, voice)",
                                                                                                              "+ file_path(db, audio_id)"], col=C_BE, pkg=BE, rx=b2 - 20,
        ry=s4, stereo="service")
tts = K_(p, "TTSService", ["- settings: Settings"], ["+ available(): bool", "+ synthesize(text, lang, voice): bytes"], col=C_BE, pkg=BE, rx=b3 - 10, ry=s4 + 160,
         stereo="service")

EXS = f"rounded=1;whiteSpace=wrap;html=1;fillColor={C_EXT[0]};strokeColor={C_EXT[1]};fontSize=12;"
XC = 1720
zj = p.v("<b>zones.json</b><br>knowledge_base/", "shape=note;size=14;whiteSpace=wrap;html=1;fillColor=#ECFDF5;strokeColor=#0F766E;", XC, 84, 170, 60)
db = p.v("<b>museum.db</b><br>(SQLite)", "shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;size=10;fillColor=#EEF2FF;strokeColor=#4F46E5;", XC + 10, cy(repo) - 40, 150, 80)
oll = p.v("«external»<br><b>Ollama Cloud</b> (LLM)", EXS, XC, cy(llm) - 30, 170, 60)
el = p.v("«external»<br><b>ElevenLabs API</b><br>(giọng đọc)", EXS, XC, cy(tts) - 35, 170, 70)
br = p.v("«external»<br><b>Web Speech API</b><br>(giọng trình duyệt)", EXS, left(audio) + 10, 960, 200, 60)
POS[br] = (left(audio) + 10, 960, 200, 60)

p.e(app, nav, NAV, value="dùng")
p.e(app, mt, COMPO)
p.e(app, chat, COMPO)
p.e(chat, lb, COMPO)
p.e(mt, room, COMPO + O + EX(0.25, 1, 0.5, 0))
p.e(mt, tv, COMPO + O + EX(0.75, 1, 0.5, 0))
p.e(mt, mg, DEP, value="mgGet()")
p.e(chat, mg, DEP + O + EX(0.5, 1, 0.3, 0), value="mgChat()")
p.e(tv, audio, DEP + O + EX(1, 0.5, 0.5, 0), value="speak() / stopAll()", pts=[(cx(audio), cy(tv))])
p.e(audio, br, DEP, value="dự phòng")
HTTP = "endArrow=open;endSize=10;dashed=1;html=1;strokeColor=#1D4ED8;strokeWidth=1.6;fontSize=11;fontColor=#1D4ED8;labelBackgroundColor=#FFFFFF;" + O
p.e(mg, zr, HTTP + EX(1, 0.25, 0, 0.5), value="HTTP /mg/api/zones", pts=[(940, top(mg) + 0.25 * POS[mg][3]), (940, cy(zr))])
p.e(mg, chr_, HTTP + EX(1, 0.75, 0, 0.5), value="HTTP /mg/api/chat", pts=[(950, top(mg) + 0.75 * POS[mg][3]), (950, cy(chr_))])
p.e(audio, nr, HTTP + EX(1, 0.5, 0, 0.5), value="HTTP /mg/api/narration")
p.e(chr_, repo, NAV + O + EX(1, 0.2, 0, 0.5), value="lịch sử phiên", pts=[(right(chr_) + 22, top(chr_) + 0.2 * POS[chr_][3]), (right(chr_) + 22, cy(repo))])
p.e(chr_, rag, NAV + EX(1, 0.6, 0, 0.3), value="answer()")
p.e(rag, llm, AGGR + EX(1, 0.2, 0, 0.5))
p.e(rag, ii, AGGR + O + EX(1, 0.7, 0, 0.5))
p.e(rag, ri, AGGR)
p.e(ri, bm, COMPO + EX(1, 0.4, 0, 0.5))
p.e(nr, ns, NAV + EX(1, 0.5, 0, 0.3), value="generate()")
p.e(ns, tts, AGGR + O + EX(1, 0.6, 0.5, 0))
p.e(zr, zj, DEP + O + EX(0.5, 0, 0, 0.5), value="đọc (lru_cache)", pts=[(cx(zr), 100), (XC - 30, 100), (XC - 30, 114)])
p.e(repo, db, DEP + EX(1, 0.5, 0, 0.5), value="SQLAlchemy")
p.e(llm, oll, DEP + EX(1, 0.5, 0, 0.5), value="HTTPS")
p.e(tts, el, DEP + EX(1, 0.5, 0, 0.5), value="HTTPS")
pages.append(p)
