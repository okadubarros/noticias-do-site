"""Atualiza noticias.json com os posts do blog do NetLab UFRJ que citam o nome no texto.

Só usa a biblioteca padrão do Python. Para cada post ainda não visto:
lê a página, procura os nomes de config.json no texto, e guarda título PT, título EN
(da versão /en/ do mesmo post, quando existe), data, imagem e link.
"""
import html, json, re, sys, unicodedata, urllib.request, urllib.error
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

CFG = json.load(open("config.json", encoding="utf-8"))
UA = {"User-Agent": "Mozilla/5.0 (compatible; noticias-site/1.0)"}


def baixa(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace"), r.geturl()


def normal(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)))


def meta(doc, prop):
    for pat in (r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]*content=["\']([^"\']*)["\']',
                r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:property|name)=["\']%s["\']'):
        m = re.search(pat % re.escape(prop), doc, re.I)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def texto(doc):
    # o corpo do post às vezes vem também nos dados estruturados (articleBody)
    extra = " ".join(re.findall(r'"articleBody"\s*:\s*"((?:[^"\\]|\\.)*)"', doc))
    doc = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", doc)
    return html.unescape(re.sub(r"<[^>]+>", " ", doc)) + " " + extra


def links_do_feed():
    try:
        xml, _ = baixa(CFG["feed"])
        raiz = ET.fromstring(xml)
    except Exception as e:  # sem feed: segue pelas páginas do blog
        print("feed indisponível:", e)
        return []
    out = []
    for it in raiz.iter("item"):
        link = (it.findtext("link") or "").strip()
        data = (it.findtext("pubDate") or "").strip()
        if "/post/" in link:
            out.append((link, data))
    print("feed:", len(out), "posts", out[0][0] if out else "")
    return out


def links_das_paginas():
    out = []
    for p in CFG["paginas"]:
        try:
            doc, _ = baixa(p)
        except Exception as e:
            print("página indisponível:", p, e)
            continue
        for href in re.findall(r'href=["\']([^"\']*/post/[^"\'#?]+)', doc):
            if href.startswith("/"):
                href = CFG["base"] + href
            if "/en/post/" in href:
                continue
            out.append((href, ""))
    return out


def data_iso(*cands):
    for c in cands:
        if not c:
            continue
        try:
            d = parsedate_to_datetime(c)
        except Exception:
            try:
                d = datetime.fromisoformat(c.replace("Z", "+00:00"))
            except Exception:
                continue
        return d.astimezone(timezone.utc).date().isoformat()
    return ""


def titulo_en(link_pt):
    m = re.match(r"(https?://[^/]+)/post/(.+)", link_pt)
    if not m:
        return ""
    try:
        doc, final = baixa(m.group(1) + "/en/post/" + m.group(2))
    except Exception:
        return ""
    return meta(doc, "og:title") if "/en/" in final else ""


def main():
    atual = json.load(open("noticias.json", encoding="utf-8"))
    vistos = {n["url"] for n in atual} | set(CFG.get("ignorar", []))
    nomes = [normal(n) for n in CFG["nomes"]]
    cands, ja = [], set()
    for link, data in links_do_feed() + links_das_paginas():
        link = link.split("?")[0].rstrip("/")
        if link in ja or link in vistos:
            continue
        ja.add(link)
        cands.append((link, data))
    print("para conferir:", len(cands))
    novos = []
    for link, data in cands:
        try:
            doc, _ = baixa(link)
        except Exception as e:
            print("não abriu:", link, e)
            continue
        corpo = normal(texto(doc))
        if not any(n in corpo for n in nomes):
            print("sem o nome:", link.rsplit("/", 1)[-1][:60], "| tamanho do texto:", len(corpo))
            continue
        pt = meta(doc, "og:title")
        en = titulo_en(link) or ""
        novos.append({
            "url": link,
            "data": data_iso(meta(doc, "article:published_time"), data),
            "pt": pt,
            "en": en if en and en != pt else "",
            "imagem": meta(doc, "og:image"),
        })
        print("nova:", pt)
    if not novos:
        print("nada novo")
        return
    lista = sorted(novos + atual, key=lambda n: n.get("data", ""), reverse=True)
    with open("noticias.json", "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    sys.exit(main())
