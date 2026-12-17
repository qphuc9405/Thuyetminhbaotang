"""UML phong cách 'nghiệp vụ' (giống báo cáo mẫu): lớp miền tô màu theo nhóm, hoạt động dạng lưu đồ, tuần tự đánh số bằng chấm tròn, lời văn tiếng Việt tự nhiên."""
from html import escape
from PIL import ImageFont

F = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 12)
FB = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 13)
NAVY = "#1F3A5F"


class Page:
    def __init__(self, name, w, h):
        self.name, self.w, self.h, self.cells, self.n, self.pos = name, w, h, [], 0, {}

    def nid(self, p="c"):
        self.n += 1
        return f"{p}{self.n}"

    def v(self, value, style, x, y, w, h):
        cid = self.nid()
        self.cells.append(f'<mxCell id="{cid}" value="{escape(value, quote=True)}" style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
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
            self.cells.append(f'<mxCell id="{self.nid("l")}" value="{escape(text)}" style="edgeLabel;html=1;resizable=0;fontSize=11;labelBackgroundColor=none;" '
                              f'vertex="1" connectable="0" parent="{cid}"><mxGeometry x="{pos}" relative="1" as="geometry">'
                              f'<mxPoint x="{dx}" y="{dy}" as="offset"/></mxGeometry></mxCell>')
        return cid

    def cx(self, c): x, y, w, h = self.pos[c]; return x + w / 2
    def cy(self, c): x, y, w, h = self.pos[c]; return y + h / 2
    def top(self, c): return self.pos[c][1]
    def bot(self, c): x, y, w, h = self.pos[c]; return y + h
    def left(self, c): return self.pos[c][0]
    def right(self, c): x, y, w, h = self.pos[c]; return x + w

    def xml(self, i):
        return (f'<diagram name="{escape(self.name)}" id="v{i}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" guides="1" tooltips="1" '
                f'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0">'
                '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells) + "</root></mxGraphModel></diagram>")


def EX(ex, ey, nx, ny):
    return f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;entryX={nx};entryY={ny};entryDx=0;entryDy=0;"


def title(pg, text, sub=""):
    pg.v(f'<b style="font-size:20px;color:{NAVY}">{escape(text)}</b>' + (f'<br><span style="font-size:12px;color:#555">{escape(sub)}</span>' if sub else ""),
         "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;", 20, 10, pg.w - 40, 50)


pages = []

# ================================================================== BIỂU ĐỒ LỚP
G_USER, G_CONT, G_SRC, G_AI, G_TIX = "#90CAF9", "#A5D6A7", "#FFCC80", "#F48FB1", "#B39DDB"


def klass(pg, name, attrs, methods, x, y, col, abstract=False):
    head = (f'<div style="background:{col};border-bottom:1px solid #333;padding:3px 0;text-align:center;">'
            + ('<span style="font-size:10px">«abstract»</span><br><i><b>' + escape(name) + '</b></i>' if abstract else '<b>' + escape(name) + '</b>') + '</div>')
    body = '<p style="margin:4px 6px;">' + "<br/>".join(escape(a) for a in attrs) + "</p>"
    body += '<hr size="1" style="border-style:solid;margin:0;"/><p style="margin:4px 6px;">' + "<br/>".join(escape(m) for m in methods) + "</p>"
    w = max([F.getlength(l) for l in attrs + methods] + [FB.getlength(name) + 20]) + 20
    h = (36 if abstract else 22) + 15 * len(attrs) + 10 + 15 * len(methods) + 12
    return pg.v(head + body, "verticalAlign=top;align=left;overflow=fill;html=1;whiteSpace=wrap;fontSize=11;fillColor=#FFFFFF;strokeColor=#333333;",
                x, y, max(w, 150), max(h, 60))


L = "html=1;rounded=0;strokeColor=#555555;fontSize=11;fontStyle=2;labelBackgroundColor=#FFFFFF;edgeStyle=orthogonalEdgeStyle;"
ASSOC = "endArrow=open;endSize=8;" + L
INH = "endArrow=block;endFill=0;endSize=12;" + L
COMP = "endArrow=none;startArrow=diamond;startFill=1;startSize=12;" + L
AGG = "endArrow=none;startArrow=diamond;startFill=0;startSize=12;" + L
DEP = "endArrow=open;endSize=8;dashed=1;" + L


def M(a, b):
    return [(-1, a, 10, -8), (1, b, 10, -8)]


p = Page("Biểu đồ lớp", 1760, 1000)
title(p, "Biểu đồ lớp", "Hệ thống thuyết minh bảo tàng Vĩ tuyến 17 – Hiền Lương")
acc = klass(p, "Account", ["- accountId: long", "- email: String", "- passwordHash: String", "- fullName: String", "- status: AccountStatus"],
            ["+ login(email, password): bool", "+ logout(): void"], 230, 70, G_USER, True)
# Chỉ hai loại người dùng (quyết định 06/12/2026): Visitor (mặc định khi đăng ký) và Admin (tối đa 2 tài khoản).
vis = klass(p, "Visitor", ["- preferredLanguage: Language"], ["+ chooseLanguage(lang): void", "+ bookTicket(type, qty): TicketOrder"], 20, 300, G_USER)
adm = klass(p, "Admin", ["- role: admin {tối đa 2 tài khoản}"], ["+ manageContent(): void", "+ manageTickets(): void",
            "+ reviewSource(sourceId): void", "+ scanTicket(code: String): bool"], 260, 300, G_USER)

ci = klass(p, "ContentItem", ["- itemId: String", "- title: Map<Language, String>", "- description: Map<Language, String>"],
           ["+ getText(lang: Language): String"], 900, 70, G_CONT, True)
zone = klass(p, "Zone", ["- mapPosition: Point", "- heroImage: String"], ["+ getTopics(): List<Topic>"], 720, 300, G_CONT)
top = klass(p, "Topic", ["- order: int", "- subtitle: String"], ["+ getExhibits(): List<Exhibit>"], 930, 300, G_CONT)
exh = klass(p, "Exhibit", ["- roomPosition: Point", "- needsSource: bool"], ["+ getImages(): List<ArchiveImage>"], 1140, 300, G_CONT)
evt = klass(p, "HistoricalEvent", ["- date: Date", "- place: String"], ["+ getSources(): List<Source>"], 1370, 300, G_CONT)

nar = klass(p, "Narration", ["- audioId: String", "- language: Language", "- voiceId: String", "- filePath: String", "- createdAt: DateTime"],
            ["+ play(): void", "+ stop(): void"], 1260, 70, G_AI)
gd = klass(p, "VirtualGuide", ["- name: String", "- voiceId: String", "- avatar: String"], ["+ greet(lang: Language): void", "+ narrate(item): Narration"],
           1520, 70, G_AI)
ses = klass(p, "ChatSession", ["- sessionId: String", "- language: Language", "- startedAt: DateTime"], ["+ ask(question: String): ChatMessage"], 470, 540, G_AI)
msg = klass(p, "ChatMessage", ["- messageId: long", "- sender: Sender", "- content: String", "- createdAt: DateTime"], ["+ getSources(): List<Source>"], 720, 540, G_AI)
ai = klass(p, "AIAssistant", ["- model: String", "- minEvidence: float"], ["+ answer(question, history): ChatMessage", "+ findEvidence(q): List<KnowledgeChunk>"],
           960, 540, G_AI)

img = klass(p, "ArchiveImage", ["- imageId: String", "- title: String", "- filePath: String", "- rightsStatus: String"], ["+ getThumbnail(): String"], 730, 790, G_SRC)
cit = klass(p, "Citation", ["- page: int", "- quote: String", "- verified: bool"], ["+ verify(): bool"], 1110, 790, G_SRC)
src = klass(p, "Source", ["- sourceId: String", "- title: String", "- author: String", "- type: SourceType", "- url: String"], ["+ getPages(): List<int>"], 1330, 790, G_SRC)
chu = klass(p, "KnowledgeChunk", ["- chunkId: String", "- content: String", "- page: int", "- keywords: List<String>"], ["+ score(query): float"], 1560, 790, G_SRC)

tor = klass(p, "TicketOrder", ["- orderId: long", "- createdAt: DateTime", "- totalAmount: int", "- status: OrderStatus"], ["+ pay(method: String): bool", "+ cancel(): void"],
            230, 540, G_TIX)
etk = klass(p, "ETicket", ["- ticketCode: String", "- qrCode: String", "- status: TicketStatus", "- checkedAt: DateTime"], ["+ checkIn(): bool"], 230, 790, G_TIX)
tty = klass(p, "TicketType", ["- typeId: int", "- name: String", "- price: int", "- validDays: int"], ["+ getPrice(): int"], 470, 790, G_TIX)

# kế thừa
yj = 250
for c in (vis, adm):
    p.e(c, acc, INH + EX(0.5, 0, 0.5, 1), pts=[(p.cx(c), yj), (p.cx(acc), yj)])
yj2 = 250
for c in (zone, top, exh, evt):
    p.e(c, ci, INH + EX(0.5, 0, 0.5, 1), pts=[(p.cx(c), yj2), (p.cx(ci), yj2)])
# liên kết
p.e(adm, ci, ASSOC + EX(1, 0.3, 0, 0.5), "quản lý", pts=[(680, p.top(adm) + 0.3 * p.pos[adm][3]), (680, p.cy(ci))], labels=M("1", "*"))
p.e(zone, top, ASSOC + EX(1, 0.6, 0, 0.6), "trưng bày", labels=M("1", "0..4"))
p.e(top, exh, COMP + EX(1, 0.6, 0, 0.6), "gồm", labels=M("1", "1..*"))
p.e(ci, nar, ASSOC + EX(1, 0.5, 0, 0.5), "có thuyết minh", labels=M("1", "*"))
p.e(gd, nar, ASSOC + EX(0, 0.5, 1, 0.5), "đọc", labels=M("1", "*"))
p.e(vis, ses, ASSOC + EX(0.85, 1, 0.5, 0), "trò chuyện", pts=[(p.left(vis) + 0.85 * p.pos[vis][2], 500), (p.cx(ses), 500)], labels=M("1", "*"))
p.e(ses, msg, COMP + EX(1, 0.5, 0, 0.5), "chứa", labels=M("1", "*"))
p.e(ai, msg, DEP + EX(0, 0.5, 1, 0.5), "tạo câu trả lời")
p.e(ai, chu, DEP + EX(0.5, 1, 0.5, 1), "tra cứu", pts=[(p.cx(ai), 970), (p.cx(chu), 970)])
p.e(msg, img, ASSOC + EX(0.5, 1, 0.5, 0), "kèm ảnh", labels=M("*", "*"))
xe = p.left(exh) + 0.75 * p.pos[exh][2]
p.e(exh, cit, ASSOC + EX(0.75, 1, 0.5, 0), "dẫn nguồn", pts=[(xe, 760), (p.cx(cit), 760)], labels=M("1", "*"))
xi = p.left(exh) + 0.2 * p.pos[exh][2]
p.e(exh, img, ASSOC + EX(0.2, 1, 0.8, 0), "minh hoạ bằng", pts=[(xi, 740), (p.left(img) + 0.8 * p.pos[img][2], 740)], labels=M("*", "*"))
p.e(cit, src, ASSOC + EX(1, 0.5, 0, 0.5), "trích từ", labels=M("*", "1"))
p.e(chu, src, ASSOC + EX(0, 0.5, 1, 0.5), "cắt từ", labels=M("*", "1"))
p.e(evt, src, ASSOC + EX(0.5, 1, 0.5, 0), "căn cứ", labels=M("*", "1..*"))
p.e(vis, tor, ASSOC + EX(0.4, 1, 0.5, 0), "đặt", pts=[(p.left(vis) + 0.4 * p.pos[vis][2], 470), (p.cx(tor), 470)], labels=M("1", "*"))
p.e(tor, etk, COMP + EX(0.5, 1, 0.5, 0), "phát hành", labels=M("1", "1..*"))
p.e(etk, tty, ASSOC + EX(1, 0.5, 0, 0.5), "thuộc loại", labels=M("*", "1"))
xa = p.left(adm) + 0.85 * p.pos[adm][2]
p.e(adm, etk, ASSOC + EX(0.85, 1, 0.8, 0), "soát", pts=[(xa, 760), (p.left(etk) + 0.8 * p.pos[etk][2], 760)], labels=M("1", "*"))
leg = ("<b>Nhóm lớp</b><br>"
       f'<span style="background:{G_USER}">&nbsp;&nbsp;&nbsp;&nbsp;</span> Người dùng: Account (trừu tượng), Visitor, Admin (tối đa 2)<br>'
       f'<span style="background:{G_CONT}">&nbsp;&nbsp;&nbsp;&nbsp;</span> Nội dung bảo tàng: Zone, Topic, Exhibit, HistoricalEvent<br>'
       f'<span style="background:{G_AI}">&nbsp;&nbsp;&nbsp;&nbsp;</span> Thuyết minh & trợ lý ảo: Narration, VirtualGuide, ChatSession, ChatMessage, AIAssistant<br>'
       f'<span style="background:{G_SRC}">&nbsp;&nbsp;&nbsp;&nbsp;</span> Tư liệu & nguồn: Source, Citation, ArchiveImage, KnowledgeChunk<br>'
       f'<span style="background:{G_TIX}">&nbsp;&nbsp;&nbsp;&nbsp;</span> Vé tham quan: TicketType, TicketOrder, ETicket')
p.v(leg, "text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=11;strokeColor=#999999;fillColor=#FFFFFF;spacing=8;", 20, 790, 190, 190)
pages.append(p)

# ================================================================== BIỂU ĐỒ HOẠT ĐỘNG (lưu đồ)
BOX = "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#333333;fontSize=11;"
TERM = "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#333333;fontSize=11;"
DIA = "rhombus;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#333333;fontSize=11;"
AR = "endArrow=block;endFill=1;endSize=7;html=1;rounded=1;strokeColor=#222222;fontSize=10;labelBackgroundColor=#D9D9D9;edgeStyle=orthogonalEdgeStyle;"


class Flow:
    def __init__(self, pg):
        self.pg = pg

    def box(self, t, x, y, w=150, h=46):
        return self.pg.v(t, BOX, x - w / 2, y - h / 2, w, h)

    def term(self, t, x, y):
        return self.pg.v(t, TERM, x - 60, y - 16, 120, 32)

    def dia(self, t, x, y, w=120, h=84):
        return self.pg.v(t, DIA, x - w / 2, y - h / 2, w, h)

    def f(self, a, b, t="", ex="", pts=()):
        return self.pg.e(a, b, AR + ex, value=t, pts=pts)


# ---- Hoạt động 1: tham quan & nghe thuyết minh
p = Page("Hoạt động 1 – Tham quan", 900, 1500)
title(p, "Biểu đồ hoạt động (1) – Tham quan và nghe thuyết minh")
A = Flow(p)
X, XL, XR = 420, 180, 660
n0 = A.term("Bắt đầu", X, 90)
n1 = A.box("Khách mở trang web", X, 150)
n2 = A.box("Hiển thị bản đồ khu di tích, người hướng dẫn chào", X, 220, 170)
n3 = A.box("Khách chọn ngôn ngữ (Việt, Anh, Trung)", X, 290, 170)
n4 = A.box("Khách chọn khu vực trên bản đồ", X, 360)
d1 = A.dia("Là nhà trưng bày?", X, 450)
n5 = A.box("Hiển thị câu chuyện, hình ảnh của khu vực", XR, 450, 170)
n6 = A.box("Hiển thị phòng trưng bày 4 chủ đề", X, 545)
n7 = A.box("Khách chọn chủ đề, hiện vật", X, 615)
n8 = A.box("Hiển thị lời kể, ảnh tư liệu và nguồn", X, 685)
d2 = A.dia("Hiện vật đủ nguồn?", X, 775)
n9 = A.box("Gắn nhãn “Cần bổ sung nguồn”", XL, 775)
d3 = A.dia("Nghe thuyết minh?", X, 880)
d4 = A.dia("Đã có bản ghi âm?", X, 985)
n10 = A.box("Phát bản ghi âm có sẵn", XL, 985)
n11 = A.box("Tạo giọng đọc AI và lưu lại", X, 1080)
d5 = A.dia("Tạo thành công?", X, 1170)
n12 = A.box("Phát giọng đọc, người hướng dẫn nhép miệng", XL, 1170, 170)
n13 = A.box("Đọc bằng giọng của trình duyệt", XR, 1170)
d6 = A.dia("Xem hiện vật khác?", X, 1290)
n14 = A.box("Dừng âm thanh, quay về bản đồ", X, 1380)
d7 = A.dia("Tham quan khu khác?", X, 1460, 130, 70)
n15 = A.term("Kết thúc", XR, 1460)
for a, b in ((n0, n1), (n1, n2), (n2, n3), (n3, n4), (n4, d1), (n6, n7), (n7, n8), (n8, d2), (n11, d5), (n14, d7)):
    A.f(a, b)
A.f(d1, n6, "Có")
A.f(d1, n5, "Không", EX(1, 0.5, 0, 0.5))
A.f(n5, d3, "", EX(0.5, 1, 1, 0.5), pts=[(XR, 880)])
A.f(d2, n9, "Không", EX(0, 0.5, 1, 0.5))
A.f(d2, d3, "Có")
A.f(n9, d3, "", EX(0.5, 1, 0, 0.5), pts=[(XL, 880)])
A.f(d3, d4, "Có")
A.f(d3, d6, "Không", EX(1, 0.5, 1, 0.5), pts=[(790, 880), (790, 1290)])
A.f(d4, n10, "Có", EX(0, 0.5, 1, 0.5))
A.f(d4, n11, "Không")
A.f(d5, n12, "Có", EX(0, 0.5, 1, 0.5))
A.f(d5, n13, "Không", EX(1, 0.5, 0, 0.5))
A.f(n10, d6, "", EX(0, 0.5, 0, 0.5), pts=[(60, 985), (60, 1290)])
A.f(n12, d6, "", EX(0.5, 1, 0, 0.5), pts=[(XL, 1290)])
A.f(n13, d6, "", EX(0.5, 1, 1, 0.5), pts=[(XR, 1290)])
A.f(d6, n7, "Có", EX(0, 0.5, 0, 0.5), pts=[(30, 1290), (30, 615)])
A.f(d6, n14, "Không")
A.f(d7, n15, "Không")
A.f(d7, n4, "Có", EX(1, 0.5, 1, 0.5), pts=[(840, 1460), (840, 360)])
pages.append(p)

# ---- Hoạt động 2: hỏi đáp
p = Page("Hoạt động 2 – Hỏi đáp", 900, 1180)
title(p, "Biểu đồ hoạt động (2) – Hỏi đáp với trợ lý ảo")
A = Flow(p)
X, XL, XR = 420, 190, 650
n0 = A.term("Bắt đầu", X, 90)
n1 = A.box("Khách nhập câu hỏi", X, 150)
n2 = A.box("Hiển thị câu hỏi, chờ trả lời", X, 215)
n3 = A.box("Lấy lịch sử trò chuyện gần nhất", X, 280)
n4 = A.box("Tìm đoạn tư liệu liên quan trong kho", X, 345, 170)
d1 = A.dia("Đủ tư liệu để trả lời?", X, 435, 130, 90)
n5 = A.box("Soạn câu “chưa đủ tư liệu để trả lời”", XR, 435, 170)
n6 = A.box("Chọn ảnh minh hoạ, ghép ngữ cảnh có đánh số nguồn", X, 535, 180)
n7 = A.box("AI soạn câu trả lời", X, 605)
d2 = A.dia("AI phản hồi được?", X, 695)
n8 = A.box("Trả lời bằng đoạn trích từ tư liệu", XL, 695, 160)
n9 = A.box("Kiểm tra trích dẫn, bỏ nguồn không hợp lệ", X, 790, 170)
n10 = A.box("Lưu câu hỏi và câu trả lời", X, 870)
n11 = A.box("Hiển thị câu trả lời, nguồn và ảnh", X, 935)
d3 = A.dia("Bấm xem ảnh?", X, 1020, 110, 76)
n12 = A.box("Phóng to ảnh để xem chi tiết", XR, 1020)
d4 = A.dia("Hỏi tiếp?", X, 1115, 100, 64)
n13 = A.term("Kết thúc", XL, 1115)
for a, b in ((n0, n1), (n1, n2), (n2, n3), (n3, n4), (n4, d1), (n6, n7), (n7, d2), (n9, n10), (n10, n11), (n11, d3)):
    A.f(a, b)
A.f(d1, n6, "Có")
A.f(d1, n5, "Không", EX(1, 0.5, 0, 0.5))
A.f(n5, n10, "", EX(0.5, 1, 1, 0.5), pts=[(XR, 870)])
A.f(d2, n9, "Có")
A.f(d2, n8, "Không", EX(0, 0.5, 1, 0.5))
A.f(n8, n10, "", EX(0.5, 1, 0, 0.5), pts=[(XL, 870)])
A.f(d3, n12, "Có", EX(1, 0.5, 0, 0.5))
A.f(d3, d4, "Không")
A.f(n12, d4, "", EX(0.5, 1, 1, 0.5), pts=[(XR, 1115)])
A.f(d4, n13, "Không", EX(0, 0.5, 1, 0.5))
A.f(d4, n1, "Có", EX(0.5, 1, 0, 0.5), pts=[(X, 1160), (60, 1160), (60, 150)])
pages.append(p)

# ---- Hoạt động 3: mua vé & soát vé
p = Page("Hoạt động 3 – Mua vé, soát vé", 900, 1080)
title(p, "Biểu đồ hoạt động (3) – Mua vé điện tử và soát vé")
A = Flow(p)
X, XL, XR = 420, 180, 660
n0 = A.term("Bắt đầu", X, 90)
n1 = A.box("Khách chọn loại vé và số lượng", X, 150)
n2 = A.box("Kiểm tra giá, tạo đơn đặt vé", X, 215)
n3 = A.box("Khách thanh toán", X, 280)
d1 = A.dia("Thanh toán thành công?", X, 370, 130, 90)
n4 = A.box("Thông báo thanh toán thất bại", XR, 370)
d2 = A.dia("Thử lại?", XR, 470, 100, 64)
n5 = A.box("Tạo vé điện tử có mã QR", X, 470)
n6 = A.box("Gửi vé cho khách", X, 535)
n7 = A.box("Quản trị viên quét mã QR tại cổng", X, 610, 170)
n8 = A.box("Tra cứu trạng thái vé", X, 675)
d3 = A.dia("Vé hợp lệ và chưa dùng?", X, 770, 140, 96)
n9 = A.box("Đánh dấu đã soát, cho khách vào", XL, 880)
n10 = A.box("Từ chối, hiển thị lý do (sai mã, đã dùng, hết hạn)", XR, 880, 180)
n11 = A.box("Lưu nhật ký soát vé", X, 970)
n12 = A.term("Kết thúc", X, 1040)
for a, b in ((n0, n1), (n1, n2), (n2, n3), (n3, d1), (n5, n6), (n6, n7), (n7, n8), (n8, d3), (n11, n12)):
    A.f(a, b)
A.f(d1, n5, "Có")
A.f(d1, n4, "Không", EX(1, 0.5, 0, 0.5))
A.f(n4, d2)
A.f(d2, n3, "Có", EX(1, 0.5, 1, 0.5), pts=[(780, 470), (780, 280)])
A.f(d2, n12, "Không", EX(0.5, 1, 1, 0.5), pts=[(XR, 520), (820, 520), (820, 1040)])
A.f(d3, n9, "Có", EX(0, 0.5, 0.5, 0), pts=[(XL, 770)])
A.f(d3, n10, "Không", EX(1, 0.5, 0.5, 0), pts=[(XR, 770)])
A.f(n9, n11, "", EX(0.5, 1, 0, 0.5), pts=[(XL, 970)])
A.f(n10, n11, "", EX(0.5, 1, 1, 0.5), pts=[(XR, 970)])
pages.append(p)

# ================================================================== BIỂU ĐỒ TUẦN TỰ (đánh số chấm tròn)
PAL = [("#E0F7F4", "#26A69A"), ("#FFF3E0", "#FB8C00"), ("#E0F7FA", "#00ACC1"), ("#E8F5E9", "#43A047"), ("#EDE7F6", "#7E57C2"), ("#FFEBEE", "#E53935"),
       ("#FFFDE7", "#FBC02D"), ("#E3F2FD", "#1E88E5")]


class Seq:
    def __init__(self, pg, parts, x0=40, gap=150, top=70, h=900):
        self.pg, self.x, self.k = pg, {}, 0
        ci = 0
        for i, (key, label, kind) in enumerate(parts):
            cx = x0 + i * gap + gap / 2
            self.x[key] = cx
            if kind == "actor":
                st = ("shape=umlLifeline;participant=umlActor;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;recursiveResize=0;"
                      "verticalAlign=top;spacingTop=30;outlineConnect=0;fontSize=11;size=46;fillColor=#FCE4EC;strokeColor=#C2185B;")
                pg.v(label, st, cx - 18, top, 36, h)
            else:
                fc, sc = PAL[ci % len(PAL)]
                ci += 1
                st = (f"shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;recursiveResize=0;outlineConnect=0;"
                      f"fontSize=11;size=44;fillColor={fc};strokeColor={sc};rounded=1;arcSize=10;")
                pg.v(label, st, cx - gap / 2 + 18, top, gap - 36, h)

    def dot(self, x, y):
        self.k += 1
        self.pg.v(str(self.k), "ellipse;html=1;fillColor=#1A1A2E;strokeColor=none;fontColor=#FFFFFF;fontSize=9;fontStyle=1;", x - 8, y - 8, 16, 16)

    def msg(self, a, b, y, text, ret=False):
        xa, xb = self.x[a], self.x[b]
        st = ("html=1;verticalAlign=bottom;fontSize=11;labelBackgroundColor=none;strokeWidth=1;" +
              ("dashed=1;endArrow=open;endSize=8;strokeColor=#333333;" if ret else "endArrow=block;endFill=1;endSize=8;strokeColor=#222222;"))
        self.pg.e(None, None, st, value=text, sp=(xa, y), tp=(xb, y))
        self.dot(xa, y)

    def self_msg(self, a, y, text, h=22):
        x = self.x[a]
        st = "html=1;align=center;verticalAlign=bottom;fontSize=11;endArrow=block;endFill=1;endSize=8;strokeColor=#222222;labelBackgroundColor=none;"
        self.pg.e(None, None, st, value="", sp=(x, y), tp=(x + 2, y + h), pts=[(x + 28, y), (x + 28, y + h)])
        self.pg.v(text, "text;html=1;fontSize=11;align=center;", x - 90, y - 22, 180, 18)
        self.dot(x, y)

    def frame(self, kind, x1, y1, x2, y2, guard="", seps=()):
        self.pg.v(kind, "shape=umlFrame;whiteSpace=wrap;html=1;width=44;height=20;fontSize=11;fillColor=none;strokeColor=#555555;dashed=1;dashPattern=1 2;",
                  x1, y1, x2 - x1, y2 - y1)
        G = "text;html=1;fontSize=11;align=center;"
        if guard:
            self.pg.v(guard, G, (x1 + x2) / 2 - 150, y1 + 2, 300, 18)
        for y, g in seps:
            self.pg.e(None, None, "endArrow=none;dashed=1;dashPattern=1 2;html=1;strokeColor=#555555;", sp=(x1, y), tp=(x2, y))
            self.pg.v(g, G, (x1 + x2) / 2 - 150, y + 2, 300, 18)


# ---- Tuần tự 1: tham quan & thuyết minh
p = Page("Tuần tự 1 – Tham quan, thuyết minh", 1220, 1020)
title(p, "Biểu đồ tuần tự (1) – Tham quan nhà trưng bày và nghe thuyết minh")
S = Seq(p, [("u", "Khách tham quan", "actor"), ("gd", "Giao diện web", "o"), ("nd", "Máy chủ nội dung", "o"), ("tm", "Dịch vụ thuyết minh", "o"),
            ("ai", "Dịch vụ giọng đọc AI", "o"), ("db", "Cơ sở dữ liệu", "o"), ("br", "Giọng đọc trình duyệt", "o")], gap=165, h=930)
y = 150
S.msg("u", "gd", y, "Chọn Nhà trưng bày trên bản đồ"); y += 44
S.self_msg("gd", y, "Dừng âm thanh, phóng vào khu vực"); y += 50
S.msg("gd", "nd", y, "Lấy nội dung 4 chủ đề"); y += 34
S.msg("nd", "db", y, "Đọc nội dung trưng bày"); y += 34
S.msg("db", "nd", y, "Nội dung 3 ngôn ngữ, ảnh, nguồn", ret=True); y += 34
S.msg("nd", "gd", y, "Chủ đề và hiện vật", ret=True); y += 34
S.msg("gd", "u", y, "Hiển thị phòng trưng bày", ret=True); y += 40
S.msg("u", "gd", y, "Chọn chủ đề, hiện vật"); y += 34
S.msg("gd", "u", y, "Hiển thị lời kể, ảnh tư liệu, nguồn", ret=True); y += 40
S.msg("u", "gd", y, "Bấm “Nghe thuyết minh”"); y += 34
S.msg("gd", "tm", y, "Yêu cầu giọng đọc cho lời kể"); y += 34
S.msg("tm", "db", y, "Tìm bản ghi âm đã lưu"); y += 22
f1 = y; y += 40
S.msg("db", "tm", y, "Trả bản ghi âm", ret=True); y += 22
s1 = y; y += 40
S.msg("tm", "ai", y, "Chuyển văn bản thành giọng nói"); y += 34
S.msg("ai", "tm", y, "Tệp âm thanh", ret=True); y += 34
S.msg("tm", "db", y, "Lưu bản ghi âm"); y += 20
S.frame("alt", S.x["gd"] + 40, f1, S.x["db"] + 70, y, "[Đã có bản ghi âm]", [(s1, "[Chưa có bản ghi âm]")])
y += 34
S.msg("tm", "gd", y, "Đường dẫn bản ghi âm", ret=True); y += 22
f2 = y; y += 40
S.msg("gd", "u", y, "Phát thuyết minh, người hướng dẫn nhép miệng", ret=True); y += 22
s2 = y; y += 40
S.msg("gd", "br", y, "Đọc lời kể bằng giọng trình duyệt"); y += 34
S.msg("gd", "u", y, "Phát giọng đọc dự phòng", ret=True); y += 20
S.frame("alt", S.x["u"] - 30, f2, S.x["br"] + 70, y, "[Có bản ghi âm]", [(s2, "[Dịch vụ giọng đọc lỗi]")])
y += 36
S.msg("u", "gd", y, "Rời khu vực"); y += 30
S.self_msg("gd", y, "Dừng âm thanh, quay về bản đồ")
pages.append(p)

# ---- Tuần tự 2: hỏi đáp
p = Page("Tuần tự 2 – Hỏi đáp", 1100, 1020)
title(p, "Biểu đồ tuần tự (2) – Hỏi đáp với trợ lý ảo")
S = Seq(p, [("u", "Khách tham quan", "actor"), ("gd", "Giao diện web", "o"), ("tl", "Trợ lý ảo", "o"), ("kho", "Kho tư liệu", "o"),
            ("llm", "Mô hình ngôn ngữ AI", "o"), ("db", "Cơ sở dữ liệu", "o")], gap=170, h=930)
y = 150
S.msg("u", "gd", y, "Nhập câu hỏi"); y += 34
S.msg("gd", "tl", y, "Gửi câu hỏi kèm ngôn ngữ, mã phiên"); y += 34
S.msg("tl", "db", y, "Lấy lịch sử trò chuyện"); y += 34
S.msg("db", "tl", y, "Các câu hỏi gần nhất", ret=True); y += 40
S.self_msg("tl", y, "Phân loại câu hỏi, ghép với câu trước"); y += 50
S.msg("tl", "kho", y, "Tìm đoạn tư liệu liên quan"); y += 34
S.msg("kho", "tl", y, "Đoạn tư liệu và mức độ phù hợp", ret=True); y += 22
f1 = y; y += 50
S.self_msg("tl", y, "Soạn câu “chưa đủ tư liệu để trả lời”"); y += 34
s1 = y; y += 44
S.msg("tl", "kho", y, "Lấy thêm đoạn liền kề và ảnh minh hoạ"); y += 34
S.msg("kho", "tl", y, "Ngữ cảnh có đánh số nguồn, ảnh", ret=True); y += 34
S.msg("tl", "llm", y, "Soạn câu trả lời từ ngữ cảnh"); y += 22
f2 = y; y += 40
S.msg("llm", "tl", y, "Câu trả lời và các nguồn đã dùng", ret=True); y += 30
S.self_msg("tl", y, "Kiểm tra trích dẫn, bỏ nguồn sai"); y += 34
s2 = y; y += 50
S.self_msg("tl", y, "Trả lời bằng đoạn trích từ tư liệu"); y += 30
S.frame("alt", S.x["gd"] + 50, f2, S.x["db"] + 70, y, "[AI phản hồi được]", [(s2, "[AI không phản hồi]")])
y += 16
S.frame("alt", S.x["gd"] + 30, f1, S.x["db"] + 80, y, "[Không đủ tư liệu]", [(s1, "[Đủ tư liệu]")])
y += 36
S.msg("tl", "db", y, "Lưu câu hỏi và câu trả lời"); y += 34
S.msg("tl", "gd", y, "Câu trả lời, nguồn, ảnh", ret=True); y += 34
S.msg("gd", "u", y, "Hiển thị câu trả lời, nguồn, ảnh thu nhỏ", ret=True); y += 22
o1 = y; y += 40
S.msg("u", "gd", y, "Bấm vào ảnh"); y += 34
S.msg("gd", "u", y, "Phóng to ảnh", ret=True); y += 20
S.frame("opt", S.x["u"] - 30, o1, S.x["tl"] - 20, y, "[Khách muốn xem ảnh]")
pages.append(p)

# ---- Tuần tự 3: mua vé & soát vé
p = Page("Tuần tự 3 – Mua vé, soát vé", 1260, 1000)
title(p, "Biểu đồ tuần tự (3) – Mua vé điện tử và soát vé")
S = Seq(p, [("u", "Khách tham quan", "actor"), ("gd", "Giao diện web", "o"), ("bv", "Hệ thống bán vé", "o"), ("tt", "Cổng thanh toán", "o"),
            ("db", "Cơ sở dữ liệu", "o"), ("app", "Ứng dụng soát vé", "o"), ("nsv", "Quản trị viên", "actor")], gap=165, h=900)
y = 150
S.msg("u", "gd", y, "Chọn loại vé, số lượng"); y += 34
S.msg("gd", "bv", y, "Tạo đơn đặt vé"); y += 34
S.msg("bv", "db", y, "Kiểm tra giá, lưu đơn “chờ thanh toán”"); y += 34
S.msg("bv", "gd", y, "Mã đơn và số tiền", ret=True); y += 34
S.msg("gd", "tt", y, "Chuyển sang thanh toán"); y += 34
S.msg("tt", "bv", y, "Kết quả thanh toán", ret=True); y += 22
f1 = y; y += 40
S.msg("bv", "db", y, "Cập nhật đơn, tạo vé điện tử có mã QR"); y += 34
S.msg("bv", "gd", y, "Vé điện tử", ret=True); y += 34
S.msg("gd", "u", y, "Hiển thị và gửi vé QR", ret=True); y += 22
s1 = y; y += 40
S.msg("bv", "gd", y, "Báo thanh toán thất bại", ret=True); y += 34
S.msg("gd", "u", y, "Thông báo, cho phép thử lại", ret=True); y += 20
S.frame("alt", S.x["u"] - 30, f1, S.x["db"] + 80, y, "[Thanh toán thành công]", [(s1, "[Thanh toán thất bại]")])
y += 44
S.msg("nsv", "app", y, "Quét mã QR của khách"); y += 34
S.msg("app", "bv", y, "Kiểm tra vé"); y += 34
S.msg("bv", "db", y, "Tra cứu trạng thái vé"); y += 22
f2 = y; y += 40
S.msg("bv", "db", y, "Đánh dấu “đã soát”"); y += 34
S.msg("bv", "app", y, "Vé hợp lệ", ret=True); y += 34
S.msg("app", "nsv", y, "Cho khách vào", ret=True); y += 22
s2 = y; y += 40
S.msg("bv", "app", y, "Vé không hợp lệ, kèm lý do", ret=True); y += 34
S.msg("app", "nsv", y, "Từ chối, hiển thị lý do", ret=True); y += 20
S.frame("alt", S.x["gd"] + 40, f2, S.x["nsv"] + 40, y, "[Vé hợp lệ, chưa dùng]", [(s2, "[Vé sai / đã dùng / hết hạn]")])
pages.append(p)

import sys
from pathlib import Path
out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent / "so_do" / "bieu-do-uml-vi-tuyen-17-v3.drawio")
open(out, "w", encoding="utf-8").write('<mxfile host="app.diagrams.net">' + "".join(pg.xml(i) for i, pg in enumerate(pages)) + "</mxfile>")
print("ok", len(pages))
