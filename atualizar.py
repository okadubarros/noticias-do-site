"""Atualiza noticias.json com os posts do blog do NetLab UFRJ que citam o nome no texto.

Só usa a biblioteca padrão do Python. Para cada post ainda não visto:
lê a página, procura os nomes de config.json no texto, e guarda título PT, título EN
(do post em inglês com a mesma capa, quando existe), data, imagem e link.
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


def midia(url):
    m = re.search(r"/media/([^/]+?)(?:/|$)", url or "")
    return m.group(1) if m else ""


def imagem_deitada(url):
    # a capa do blog vem em pé (960x1280); o site usa 16:9, cortando só embaixo.
    # Se o servidor de imagens não aceitar o corte, fica a capa original.
    nova = re.sub(r"/v1/fill/w_\d+,h_\d+,al_\w+", "/v1/fill/w_672,h_378,al_t", url or "")
    if nova == url:
        return url
    try:
        req = urllib.request.Request(nova, headers=UA)
        with urllib.request.urlopen(req, timeout=20) as r:
            if r.status == 200 and r.headers.get("Content-Type", "").startswith("image/"):
                return nova
    except Exception as e:
        print("corte da imagem recusado:", e)
    return url


def main():
    atual = json.load(open("noticias.json", encoding="utf-8"))
    vistos = {n["url"] for n in atual} | {n.get("url_en", "") for n in atual} | set(CFG.get("ignorar", []))
    sem_en = {n.get("midia"): n for n in atual if n.get("midia") and not n.get("en")}
    nomes = [normal(n) for n in CFG["nomes"]]
    cands, ja = [], set()
    extras = [(u, "") for u in CFG.get("extras", [])]  # posts para conferir à mão
    for link, data in links_do_feed() + links_das_paginas() + extras:
        link = link.split("?")[0].rstrip("/")
        if link in ja or link in vistos:
            continue
        ja.add(link)
        cands.append((link, data))
    print("para conferir:", len(cands))
    # o blog publica a versão em inglês como outro post, com a mesma capa: as duas versões se juntam pela imagem
    grupos = {}
    for link, data in cands:
        try:
            doc, _ = baixa(link)
        except Exception as e:
            print("não abriu:", link, e)
            continue
        corpo = normal(texto(doc))
        if not any(n in corpo for n in nomes):
            print("sem o nome:", link.rsplit("/", 1)[-1][:60])
            continue
        lang = (re.findall(r'<html[^>]*\blang="([a-zA-Z-]+)"', doc) or ["pt"])[0][:2].lower()
        img = meta(doc, "og:image")
        g = grupos.setdefault(midia(img) or link, {})
        g[lang] = {"url": link, "titulo": meta(doc, "og:title"), "imagem": img,
                   "data": data_iso(meta(doc, "article:published_time"), data)}
        print("com o nome (%s):" % lang, meta(doc, "og:title"))
    novos, mudou = [], False
    for chave, g in grupos.items():
        pt, en = g.get("pt"), g.get("en")
        if not pt and en and chave in sem_en:      # chegou a versão em inglês de uma notícia já guardada
            sem_en[chave]["en"], sem_en[chave]["url_en"] = en["titulo"], en["url"]
            mudou = True
            continue
        base = pt or en
        novos.append({"url": base["url"], "url_en": en["url"] if en and pt else "",
                      "data": base["data"], "pt": base["titulo"], "en": en["titulo"] if en else "",
                      "imagem": imagem_deitada(base["imagem"]), "midia": chave if chave != base["url"] else ""})
    if not novos and not mudou:
        print("nada novo")
        return
    lista = sorted(novos + atual, key=lambda n: n.get("data", ""), reverse=True)
    with open("noticias.json", "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("guardadas:", len(novos), "novas")


if __name__ == "__main__":
    sys.exit(main())
