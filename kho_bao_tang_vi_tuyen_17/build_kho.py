"""Biên dịch TSV, hồ sơ ảnh và tọa độ giao diện thành kho chạy được bằng museum-guide."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTENT = HERE / "content"
DATASET = HERE / "kho-moi"
LANGS = ("vi", "en", "zh")
ACCESSED = "2026-12-16"


def l3(vi, en, zh):
    return dict(zip(LANGS, (vi, en, zh)))


ZONE_TITLES = {
    "bridge": l3("Cầu Hiền Lương", "Hien Luong Bridge", "贤良桥"),
    "flag": l3("Kỳ đài Hiền Lương", "Hien Luong Flag Tower", "贤良旗台"),
    "museum": l3("Nhà trưng bày Vĩ tuyến 17", "17th Parallel Exhibition", "十七度线展馆"),
    "monument": l3("Tượng đài Khát vọng thống nhất", "Aspiration for Reunification Monument", "渴望统一纪念碑"),
    "union": l3("Nhà Liên hợp", "Joint Commission House", "联合委员会会所"),
}
THEME_TITLES = {
    "topic-1": l3("Genève và giới tuyến quân sự tạm thời", "Geneva and the temporary demarcation line", "日内瓦与临时军事分界线"),
    "topic-2": l3("Đời sống và sức bền của Vĩnh Linh", "Life and resilience in Vinh Linh", "永灵的生活与坚韧"),
    "topic-3": l3("Ký ức của cư dân bờ Nam", "Memories from south of the river", "南岸居民的记忆"),
    "topic-4": l3("Quảng Trị sau mốc 1972", "Quang Tri after 1972", "1972年后的广治"),
}
OVERVIEWS = {
    "bridge": ["cau-hai-mau", "cau-sat-1952", "phuc-hoi-mau"],
    "flag": ["ky-dai", "tru-co-1962", "me-va-co"],
    "museum": ["khanh-tiet", "doc-ho-so"],
    "monument": ["khat-vong", "vat-lieu", "phu-dieu", "bo-nam", "truc-canh-quan"],
    "union": ["nha-lien-hop", "hai-co-che", "ba-nuoc", "to-quoc-te-76", "bao-quan-nha"],
}
HOME = l3(
    "Mời quý khách đến với đôi bờ Hiền Lương – Bến Hải. Hành trình số đi qua năm điểm: cầu Hiền Lương, kỳ đài, nhà trưng bày, tượng đài và Nhà Liên hợp. Hãy bắt đầu ở nhà trưng bày để đọc bản đồ cùng các văn kiện Genève, hoặc chọn một địa điểm để nghe câu chuyện tại đó.",
    "Welcome to Hien Luong–Ben Hai. The digital route follows five sites: the bridge, flag tower, exhibition, monument and Joint Commission House. Start at the exhibition for maps and the Geneva documents, or open any location to hear its story.",
    "欢迎参观贤良—边海两岸。线上路线包含桥梁、旗台、展馆、纪念碑和联合委员会会所。您可以先看展馆的地图和日内瓦文件，也可进入任一地点收听讲解。",
)
LOCATORS = {
    "gioi-tuyen": "Điều 1", "qua-gioi-tuyen": "Điều 6", "tap-ket": "Điều 2",
    "tuyen-bo": "Đoạn 6", "tong-tuyen-cu": "Đoạn 7", "hai-co-che": "Điều 30–34",
    "ba-nuoc": "Điều 34", "nguoi-va-thuyen": "Điều 3 và 6",
}
TIMELINE = {
    "cau-dau-tien", "cau-sat-1952", "hiep-dinh", "tuyen-bo", "tong-tuyen-cu",
    "doi-son-cau", "tru-co-1962", "vinh-moc", "quang-tri-1972", "nhieu-the-he-cau", "thong-nhat",
    "cau-phuc-dung", "xep-hang", "phuc-hoi-mau", "le-thuong-co", "bao-quan-nha",
    "tuan-tu-bo", "cong-trinh-2026", "bao-tang-moi", "nho-dong-song",
}
# Các deep link cho hiện vật đã có nội dung tương đương trong kho mới.
QR_COMPAT = {
    "topic-1": {"ban-do": "gioi-tuyen", "thong-hanh": "tap-ket", "luc-luong": "tuyen-bo"},
    "topic-2": {"dia-dao": "vinh-moc", "choi-loa": "loa-tu-lieu"},
    "topic-3": {"nam-bac": "ky-uc-hai-bo"},
    "topic-4": {"sum-hop": "thong-nhat", "tai-thiet": "bao-tang-moi"},
}
STORY_COMPAT = {
    "so-van-mat-cau": "450-tam-van",
    "tru-co-1962": "choi-co",
    "me-va-co": "me-diem",
}
IMAGE_OVERRIDES = {
    "cau-hai-mau": ["WM-140574796", "WM-87652854", "WM-11127474"],
    "cau-phuc-dung": ["WM-87652854", "WM-11127474"],
    "doi-bo": ["WM-93875918"],
    "mat-song": ["WM-2178065", "WM-6975999"],
    "hiep-dinh": ["WM-54726227", "WM-15864087"],
    "gioi-tuyen": ["WM-75649057", "WM-24711687"],
    "tuyen-bo": ["WM-7523599", "WM-60721739"],
    "vinh-moc": ["WM-85668333", "WM-85668336", "WM-85668335"],
    "tu-lieu-la-co": ["WM-11089332"],
    "ky-uc-hai-bo": ["WM-175539559"],
    "khanh-tiet": ["WM-11054433", "WM-53297815"],
    "ky-dai": ["WM-93539147", "WM-95043864"],
    "me-va-co": ["WM-11089332"],
    "khat-vong": ["WM-11127487", "WM-93539379"],
    "nha-lien-hop": ["DIAG-UNION-A"], "hai-co-che": ["DIAG-UNION-A"],
    "ba-nuoc": ["DIAG-UNION-A"], "nguoi-va-thuyen": ["DIAG-UNION-B"],
}


def read_rows(name, count):
    with (CONTENT / name).open(encoding="utf-8", newline="") as file:
        for at, row in enumerate(csv.reader(file, delimiter="|", quoting=csv.QUOTE_NONE), 1):
            if len(row) != count:
                raise ValueError(f"{name}:{at}: cần đúng {count} trường, có {len(row)}.")
            yield row


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def file_hash(data):
    return hashlib.sha256(data).hexdigest()


def make():
    from app.database import models as M
    from app.database.database import get_engine, init_db, session_scope
    from app.database.repository import load_chunks
    from app.services.text_utils import fold, tokenize

    sources = {}
    for key, title, publisher, kind, lang, published, url in read_rows("sources.tsv", 7):
        assert key not in sources and url.startswith("https://"), key
        sources[key] = dict(source_id=f"V17-{key}", title=title, publisher=publisher,
                            source_type=kind, classification="primary" if kind == "HISTORICAL_DOCUMENT" else "reference",
                            url=url, language=lang, document_date=published or None, accessed_date=ACCESSED,
                            verification_status="reviewed_verified", notes="Ghi chú biên soạn mới dựa trên nguồn liên kết.")
    cards = {}
    for zone, topic, key, period, source, vi, en, zh, pvi, pen, pzh in read_rows("cards.tsv", 11):
        assert key not in cards and source in sources and zone in ZONE_TITLES and (not topic or topic in THEME_TITLES), key
        cards[key] = dict(zone=zone, topic=topic or None, key=key, period=period, source=source,
                          title=l3(vi,en,zh), text=l3(pvi,pen,pzh))

    media = json.loads((CONTENT / "images.json").read_text(encoding="utf-8"))
    gallery = {}
    for im in media:
        path = DATASET / "data/images" / im["file"]
        assert path.is_file() and file_hash(path.read_bytes()) == im["sha256"] and im["id"] not in gallery
        gallery[im["id"]] = im
    by_zone = defaultdict(list)
    for im in media:
        by_zone[im["zone"]].append(im["id"])
    layout = json.loads((CONTENT / "layout.json").read_text(encoding="utf-8"))
    kb = DATASET / "knowledge_base"
    kb.mkdir(parents=True, exist_ok=True)

    def cite(card):
        source = sources[card["source"]]
        return dict(source_id=source["source_id"], source_title=source["title"], source_type=source["source_type"],
                    printed_page=None, provision=LOCATORS.get(card["key"]), url=source["url"], verified_anchor=True)

    def citations(card_list):
        unique = {}
        for card in card_list:
            c = cite(card)
            unique[(c["source_id"], c["provision"])] = c
        return list(unique.values())

    def image_kind(im):
        if im["id"].startswith("DIAG"):
            return "diagram"
        if im["id"] in {"WM-75649057", "WM-24711687"}:
            return "historical_map"
        if im["id"] == "WM-175539559":
            return "historical_illustration"
        if im["date"].startswith(("1954", "1968")):
            return "archive_photo"
        return "contemporary_photo"

    def image_caption(im):
        note = im["description"] or im["title"]
        return f'{note} · {im["author"]} · {im["license"]}'

    def image_api(id_):
        im = gallery[id_]
        url = f"/api/images/{id_}/file"
        return dict(image_id=id_, title=im["title"], kind=image_kind(im), time_period=im["date"][:64],
                    caption=image_caption(im), image_url=url, thumb_url=url + "?size=thumb", medium_url=url + "?size=medium")

    def card_images(card):
        return [i for i in IMAGE_OVERRIDES.get(card["key"], []) if i in gallery]

    def paragraphs(card_list):
        return {lang:[c["text"][lang] for c in card_list] for lang in LANGS}

    def story(card):
        return dict(id=STORY_COMPAT.get(card["key"],card["key"]), period=card["period"],
                    title=card["title"], teaser=card["title"], body=paragraphs([card]), citations=[cite(card)],
                    image_ids=card_images(card), notes=[], topic_id=card["topic"] or card["zone"])

    def year_period(year):
        if year < 1954: return "pre-1954"
        if year <= 1956: return "1954-1956"
        if year <= 1967: return "1956-1967"
        if year <= 1975: return "1968-1975"
        return "post-1975"

    by_topic = defaultdict(list)
    for card in cards.values():
        by_topic[card["topic"] or card["zone"]].append(card)
    timeline = []
    for card in cards.values():
        if card["key"] not in TIMELINE:
            continue
        reference = cite(card)
        timeline.append(dict(event_id="E-" + card["key"], date_iso=card["period"], date_label=card["period"],
                             title=card["title"]["vi"], title_i18n=card["title"], summary=card["text"]["vi"],
                             summary_i18n=card["text"], source_id=reference["source_id"], source_title=reference["source_title"],
                             period=year_period(int(card["period"][:4])), printed_page=None, card_id=card["key"]))
    timeline.sort(key=lambda e:e["date_iso"])

    zones = {}
    for zone in ("bridge", "flag"):
        these = [c for c in cards.values() if c["zone"] == zone]
        zone_imgs = list(dict.fromkeys([i for k in OVERVIEWS[zone] for i in card_images(cards[k])] + by_zone[zone]))
        overview = [cards[k] for k in OVERVIEWS[zone]]
        keys = [c["key"] for c in overview]
        order = overview + [c for c in these if c["key"] not in keys]
        zones[zone] = dict(kind="story", title=ZONE_TITLES[zone]["vi"], images=[image_api(i) for i in zone_imgs],
                           events=[e for e in timeline if cards[e["card_id"]]["zone"] == zone], stories=[story(c) for c in order])
    for zone in ("monument", "union"):
        these = [c for c in cards.values() if c["zone"] == zone]
        ps = paragraphs(these)
        photos = [{"url": f"/mg/api/images/{i}/file?size=medium", "title": gallery[i]["title"],
                   "credit": f'{gallery[i]["author"]} · {gallery[i]["license"]}',
                   "source_url": gallery[i]["page"]} for i in by_zone[zone]]
        zones[zone] = dict(kind="place", title=ZONE_TITLES[zone]["vi"], subtitle=these[0]["title"]["vi"],
                           title_i18n=ZONE_TITLES[zone], subtitle_i18n=these[0]["title"], paragraphs=ps["vi"],
                           paragraphs_i18n=ps, citations=citations(these), local_images=photos)

    topics = []
    main_cards = []
    routes = []
    # Nội dung mới, giữ tọa độ hiển thị của các điểm cũ tương ứng.
    for n, coord in enumerate(layout["topics"]["topics"], 1):
        topic = coord["id"]
        these = by_topic[topic]
        slots = {x["id"]: x for x in coord["items"]}
        old_for = {new: old for old, new in QR_COMPAT[topic].items()}
        items = []
        for card in these:
            key = old_for.get(card["key"],card["key"])
            card["item"] = key
            slot = slots.get(key,{})
            items.append(dict(id=key,label=card["title"],paragraphs=paragraphs([card]),citations=[cite(card)],
                              images=[image_api(i) for i in card_images(card)],room=slot.get("room"),scene=slot.get("scene"),
                              needs_source=False,needs_note=None,links=[],documented=True))
            routes.append(f"#museum/{topic}/{key}")
        first = these[0]
        media_ids = list(dict.fromkeys(i for card in these for i in card_images(card)))[:6]
        if topic == "topic-4":
            media_ids = ["WM-11127487", "WM-11054433"]
        cards_summary = {lang:" ".join(c["text"][lang] for c in these[:2]) for lang in LANGS}
        topics.append(dict(id=topic,no=n,short=THEME_TITLES[topic],title=THEME_TITLES[topic],subtitle=first["title"],
                           room=coord["room"],focus=coord["focus"],scene=coord.get("scene"),
                           items=items,cover=image_api(media_ids[0]) if media_ids else None,
                           overview=dict(intro=first["text"],story_title=THEME_TITLES[topic],story=cards_summary,
                                         narration=cards_summary,item_ids=[i["id"] for i in items],citations=citations(these[:2]),
                                         images=[image_api(i) for i in media_ids])))
        main_cards.extend(items)
    intro_card = cards["khanh-tiet"]
    intro_card["item"] = layout["topics"]["intro"]["id"]
    intro = dict(**layout["topics"]["intro"], label=intro_card["title"], paragraphs=paragraphs([intro_card]),
                 citations=[cite(intro_card)], images=[image_api(i) for i in card_images(intro_card)])
    hall_cards = {
        "cau": "cau-hai-mau", "ngoi-sao": "ngoi-sao", "loa": "gian-loa", "sum-hop": "khat-vong", "ban-do": "gioi-tuyen",
        "thu-tay": "thu-tu", "may-phat-thanh": "truyen-thanh", "me-va-co": "me-va-co",
        "cong-an": "don-cua-tung", "khanh-tiet": "khanh-tiet",
    }
    hall_items = []
    for slot in layout["hall"]["items"]:
        if slot["id"] not in hall_cards:
            continue
        card = cards[hall_cards[slot["id"]]]
        hall_items.append(dict(**slot,label=card["title"],paragraphs=paragraphs([card]),citations=[cite(card)],
                               images=[image_api(i) for i in card_images(card)],documented=True))
    zones["museum"] = dict(kind="exhibition",title=ZONE_TITLES["museum"]["vi"],n_exhibits=len(main_cards),
                           groups={t["id"]:t["title"]["vi"] for t in topics},
                           hall={**layout["hall"],"items":hall_items,"greeting":HOME,"note":l3("Tư liệu đã biên soạn.", "Editorial archive.", "整理资料。")},
                           topics={**layout["topics"],"intro":intro,"topics":topics,"note":"Bốn chủ đề trưng bày.",
                                   "needs_label":l3("Đang chờ tư liệu", "Documentation pending", "资料待补"),
                                   "artifacts":[dict(id=i["id"],topic=t["id"],room=i["room"],label=i["label"])
                                                for t in topics for i in t["items"] if i["room"]]})
    narrative = [
        ("hiep-dinh", "WM-15864087"), ("cau-hai-mau", "WM-140574796"),
        ("me-va-co", "WM-11089332"), ("khat-vong","WM-11127487"),
    ]
    write_json(kb / "zones.json", zones)
    write_json(kb / "anecdotes.json", [story(cards[k]) for k in ("doi-son-cau","buu-thiep","me-va-co","vinh-moc","phu-dieu","to-quoc-te-76")])
    write_json(kb / "story.json", [dict(**story(cards[k]),image_id=i) for k,i in narrative if i in gallery])
    write_json(kb / "exhibits.json", [{**i,"group":t["id"]} for t in topics for i in t["items"]])
    write_json(kb / "sources.json", list(sources.values()))
    write_json(kb / "events.json", timeline)
    write_json(kb / "visit_evidence.json", {z:citations([cards[k] for k in OVERVIEWS[z]]) for z in ZONE_TITLES})
    write_json(kb / "prewarm_questions.json", [])

    # RAG SQLite mới. Chỉ công bố tệp đã tạo xong và có thể đọc qua repository hiện hành.
    db_dir = DATASET / "data/published"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = db_dir / "museum-guide.db"
    working = db_dir / f".building-{os.getpid()}.db"
    url = f"sqlite:///{working}"
    try:
        init_db(url)
        with session_scope() as db:
            for source in sources.values():
                db.add(M.Source(**source))
            db.flush()
            for order, key in enumerate([*ZONE_TITLES,*THEME_TITLES],1):
                name = (ZONE_TITLES | THEME_TITLES)[key]
                db.add(M.Chapter(chapter_id=key,order=order,title_vi=name["vi"],title_en=name["en"],title_zh=name["zh"],
                                 printed_start=0,printed_end=0,topic_id=key))
                db.add(M.Topic(topic_id=key,order=order,title_vi=name["vi"],title_en=name["en"],title_zh=name["zh"],
                               description_vi=" ".join(c["text"]["vi"] for c in by_topic[key][:2]),chapter_ids=[key]))
            db.flush()
            scopes = defaultdict(dict)
            for card in cards.values():
                key = card["topic"] or card["zone"]
                src = sources[card["source"]]
                image_ids = card_images(card)
                item = card.get("item") or STORY_COMPAT.get(card["key"],card["key"])
                for lang in LANGS:
                    cid = f"V17-{card['key']}-{lang}"
                    title = card["title"][lang]
                    body = card["text"][lang]
                    db.add(M.Chunk(chunk_id=cid,source_id=src["source_id"],source_title=src["title"],source_type=src["source_type"],
                                   language=lang,title=title,category=key,chapter_id=key,chapter=title,section=title,
                                   provision=LOCATORS.get(card["key"]),content=body,folded=fold(title+" "+body),
                                   image_ids=image_ids,keywords=list(dict.fromkeys(tokenize(fold(title))))[:14],
                                   verification_status="reviewed_verified",confidence="medium",config_id="v17-editorial-2026"))
                    scopes[card["source"]][cid] = {k:v for k,v in dict(zone_id=card["zone"], area_id=card["zone"],
                                                                     topic_id=card["topic"],item_id=item).items() if v}
                    for image_id in image_ids:
                        db.add(M.Relation(from_type="image",from_id=image_id,to_type="chunk",to_id=cid,
                                          relation="related",basis="topic_corroborated",confidence="medium"))
            for key, values in scopes.items():
                digest = file_hash(json.dumps(values,sort_keys=True).encode())
                db.add(M.ImportedDocument(source_id=sources[key]["source_id"],identity=digest,file_hash=digest,
                                          content_hash=digest,revision=digest,chunk_ids=list(values),
                                          details=dict(chunk_scopes=values,filename="cards.tsv",origin="Nội dung biên soạn",
                                                       zone_id=None,topic_id=None,item_id=None,review="Đối chiếu liên kết",pages=[])))
            image_topics = defaultdict(set)
            for card in cards.values():
                for i in card_images(card):
                    image_topics[i].add(card["topic"] or card["zone"])
            for im in media:
                image_id = im["id"]
                image_topics[image_id].add(im["zone"])
                src_id = f"IMG-{image_id}"
                license_url = im["license_url"] or ("https://creativecommons.org/publicdomain/mark/1.0/"
                                                     if im["license"]=="Public domain" else im["page"])
                db.add(M.Source(source_id=src_id,title=im["title"],author=im["author"],
                                 publisher="Wikimedia Commons" if im["page"] else "Biên soạn cho dự án",
                                 source_type="ARCHIVAL_PHOTO",classification="primary",url=im["page"] or None,
                                 language="vi",accessed_date=ACCESSED,verification_status="reviewed_verified",
                                 notes=f"{im['license']} {license_url} · Ảnh chuyển WebP, thu nhỏ nếu cần."))
                db.add(M.Image(image_id=image_id,kind=image_kind(im),source_id=src_id,filename=im["file"],
                               image_path=f"data/images/{im['file']}",title=im["title"],visual_description=im["description"] or im["title"],
                               historical_context="Ảnh/đồ họa được phân theo chủ đề; xem hồ sơ gốc khi cần xác minh ngày chụp và hiện vật.",
                               location=ZONE_TITLES[im["zone"]]["vi"],location_confidence="medium",
                               time_period=(im["date"] or "Theo hồ sơ ảnh")[:64],estimated_date=(im["date"] or "Chưa xác định")[:64],
                               caption=image_caption(im),caption_status="document_caption:metadata",
                               metadata_basis={"title":"document_caption","credit":im["author"],"license_url":license_url},
                               rights_status=im["license"],source=im["page"] or "Sơ đồ biên soạn",
                               related_book_topics=sorted(image_topics[image_id]),width=im["width"],height=im["height"],
                               file_format="webp",sha256=im["sha256"],in_gallery=True,confidence_level="medium",
                               search_text=fold(f"{im['title']} {im['description']} {ZONE_TITLES[im['zone']]['vi']}")))
            for event in timeline:
                card=cards[event["card_id"]]
                key=card["topic"] or card["zone"]
                db.add(M.Event(event_id=event["event_id"],date_iso=event["date_iso"],date_label=event["date_label"],
                               title_vi=card["title"]["vi"],title_en=card["title"]["en"],title_zh=card["title"]["zh"],
                               summary_vi=card["text"]["vi"],summary_en=card["text"]["en"],period=event["period"],
                               source_id=event["source_id"],provision=LOCATORS.get(card["key"]),topic_ids=[key],
                               verification_status="reviewed_verified"))
                db.add(M.Relation(from_type="event",from_id=event["event_id"],to_type="chunk",to_id=f"V17-{card['key']}-vi",
                                  relation="evidenced_by",basis="editorial_source",confidence="medium"))
            db.flush()
            assert len(load_chunks(db)) == len(cards) * len(LANGS)
        get_engine().dispose()
        working.replace(db_path)
    finally:
        working.unlink(missing_ok=True)

    # Các bài tổng quan vốn hardcode ở frontend được thay bằng chính kho biên soạn.
    titles = {}
    for zone, keys in OVERVIEWS.items():
        choose = [cards[key] for key in keys]
        titles[zone] = dict(title=ZONE_TITLES[zone],short=choose[0]["title"],
                            description={lang:" ".join(c["text"][lang] for c in choose[:3]) for lang in LANGS},
                            highlights={lang:[c["title"][lang] for c in choose] for lang in LANGS})
    write_json(CONTENT / "ui-content.json", {"home":HOME,"zones":titles})
    counts = dict(cards=len(cards), passages=len(cards)*3,text_sources=len(sources), photos=sum(not i["id"].startswith("DIAG") for i in media),
                  diagrams=sum(i["id"].startswith("DIAG") for i in media), timeline=len(timeline), exhibit_cards=len(main_cards),
                  zones={zone:sum(c["zone"]==zone for c in cards.values()) for zone in ZONE_TITLES}, compatible_routes=routes)
    write_json(CONTENT / "build-report.json", counts)
    print(json.dumps(counts,ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path, help="Đường dẫn repo Thuyetminhbaotang")
    path = parser.parse_args().repo.resolve() / "museum-guide/backend"
    if not (path / "app/database/models.py").is_file():
        parser.error("Không tìm thấy backend museum-guide.")
    sys.path.insert(0,str(path))
    make()
