# Notícias do site

Lista de notícias exibida na seção *News* do site [carloseduardobarros.net](https://carloseduardobarros.net).

Uma tarefa automática roda uma vez por dia, lê o blog público do NetLab UFRJ e, quando encontra um post novo que cita o meu nome no texto, acrescenta título (em português e, quando o blog publica a versão em inglês, também em inglês), data, imagem e link ao arquivo `noticias.json`. O site lê esse arquivo ao abrir.

O repositório guarda só informação que já é pública no blog de origem. Não há chaves, senhas nem dados pessoais.

## Arquivos

- `noticias.json`: a lista que o site lê.
- `config.json`: endereço do blog, nomes procurados no texto, posts a ignorar (`ignorar`) e posts para conferir à mão (`extras`).
- `atualizar.py`: o programa que faz a busca (só Python padrão, sem dependências).
- `.github/workflows/noticias.yml`: a programação diária.

Para rodar na hora, abra a aba *Actions*, escolha *Atualizar notícias* e clique em *Run workflow*.
