import re, atualizar as a
for u in ["https://netlab.eco.ufrj.br/post/clique-para-comprar-a-cura-coordenador-de-projetos-do-netlab-abre-simp%C3%B3sio-de-oncobiologia-da-ufr",
          "https://netlab.eco.ufrj.br/post/illegal-betting-ads-on-meta-platforms-irregularities-and-failures-in-advertising-regulation"]:
    try: doc,final=a.baixa(u)
    except Exception as e: print("ERR",u,e); continue
    print("URL", u[-50:]); print(" lang:", re.findall(r'<html[^>]*\blang="([^"]+)"',doc)[:1], "og:locale:", a.meta(doc,"og:locale"))
    for m in re.findall(r'<link[^>]+hreflang[^>]*>',doc)[:6]: print(" alt:", m[:220])
    print(" canonical:", re.findall(r'<link[^>]+rel="canonical"[^>]*>',doc)[:1])
