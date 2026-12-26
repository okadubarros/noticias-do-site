import json, atualizar as a
lst=json.load(open('noticias.json'))
for n in lst:
    orig=n['imagem'].replace('/v1/fill/w_672,h_378,al_t','/v1/fill/w_960,h_1280,al_c')
    n['imagem']=a.imagem_deitada(orig); print('imagem:', n['imagem'][:110])
json.dump(lst,open('noticias.json','w'),ensure_ascii=False,indent=1); open('noticias.json','a').write('\n')
