import atualizar as a
for u in ["https://netlab.eco.ufrj.br/post/clique-para-comprar-a-cura-coordenador-de-projetos-do-netlab-abre-simp%C3%B3sio-de-oncobiologia-da-ufr"]:
    doc,final=a.baixa(u); t=a.normal(a.texto(doc))
    print("final:",final,"| html:",len(doc),"| texto:",len(t))
    for n in ["carlos eduardo barros","kadu","barros","carlos eduardo"]:
        i=t.find(n); print(n, i, t[max(0,i-80):i+80] if i>=0 else "")
    print("og:title:",a.meta(doc,"og:title")); print("og:image:",a.meta(doc,"og:image")[:120]); print("pub:",a.meta(doc,"article:published_time"))
    print("ld:", doc.count("application/ld+json"), "articleBody:", doc.count('"articleBody"'))
    print("EN:", a.titulo_en(u))
