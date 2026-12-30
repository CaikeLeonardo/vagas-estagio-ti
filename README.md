# Vagas de estágio em TI · Salvador e remoto

[![Testes e atualização](https://github.com/CaikeLeonardo/vagas-estagio-ti/actions/workflows/atualizar-vagas.yml/badge.svg)](https://github.com/CaikeLeonardo/vagas-estagio-ti/actions/workflows/atualizar-vagas.yml)
[![Atualizado em](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fcaikeleonardo.github.io%2Fvagas-estagio-ti%2Fsituacao.json&query=%24.atualizado&label=atualizado%20em&color=ff8a3d)](https://caikeleonardo.github.io/vagas-estagio-ti/)
[![Vagas hoje](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fcaikeleonardo.github.io%2Fvagas-estagio-ti%2Fsituacao.json&query=%24.vagas&label=vagas%20hoje&color=13895f)](https://caikeleonardo.github.io/vagas-estagio-ti/)
![Python](https://img.shields.io/badge/python-3.12-0b1f33)

**Site no ar:** https://caikeleonardo.github.io/vagas-estagio-ti/

Um robô em Python que, todo dia sozinho, junta vagas de estágio de TI direto das páginas de carreira das empresas e monta um site com elas. Custo zero.

## Como funciona

```mermaid
flowchart LR
    A[GitHub Actions<br/>despertador às 6h] --> B[buscar_vagas.py]
    B --> C[Greenhouse<br/>API pública]
    B --> D[Lever<br/>API pública]
    C --> E[Filtro:<br/>estágio + TI + Brasil]
    D --> E
    E --> F[site/index.html]
    F --> G[GitHub Pages<br/>site no ar]
```

1. **Buscar:** o script visita a página de vagas de cada empresa da lista `empresas.json`.
2. **Filtrar:** fica só com vagas de estágio, de TI, em Salvador, na Bahia, remotas ou no resto do Brasil.
3. **Montar:** gera a página com as vagas de Salvador primeiro, depois as remotas, depois o resto.
4. **Anotar:** guarda no `historico.json` quantas vagas achou no dia e desenha um gráfico em SVG, sem biblioteca.
5. **Publicar:** o GitHub Actions roda tudo isso todo dia e coloca o site no GitHub Pages.

Toda vaga do site tem a etiqueta **"Vaga direto da empresa"**, porque vem da página de carreira da própria empresa.

## Rodar no seu computador

Só precisa do Python 3. Não tem nada para instalar.

```bash
python buscar_vagas.py
```

Para testar sem internet, com vagas inventadas:

```bash
python buscar_vagas.py --offline exemplos
```

Rodar os testes:

```bash
python -m unittest discover -s testes -v
```

Depois abra `site/index.html` no navegador.

## Colocar mais uma empresa

1. Abra a página de vagas da empresa. Se o endereço for `job-boards.greenhouse.io/APELIDO` ou `jobs.lever.co/APELIDO`, ela serve.
2. Copie o `APELIDO`.
3. Coloque no `empresas.json`, na lista `greenhouse` ou `lever`:

```json
{"nome": "Nome da Empresa", "apelido": "APELIDO"}
```

Se a empresa só contrata no Brasil, adicione `"so_brasil": true`. Assim uma vaga escrita só "Remote" conta como remota no Brasil.

## Arquivos

| Arquivo | Para que serve |
| --- | --- |
| `buscar_vagas.py` | O robô: busca, filtra e monta a página |
| `empresas.json` | Lista de empresas e palavras de TI |
| `modelo.html` | O "molde" da página |
| `testes/test_filtros.py` | Testes dos filtros |
| `testes/test_historico.py` | Testes do histórico e do gráfico |
| `exemplos/` | Vagas inventadas para testar sem internet |
| `.github/workflows/atualizar-vagas.yml` | O despertador diário |

## Por que não tem Gupy, CIEE nem LinkedIn

- **Gupy:** os termos de uso não permitem juntar as vagas dela em outro site.
- **CIEE:** as vagas só aparecem depois do login.
- **LinkedIn:** as regras dele proíbem robôs coletando dados.

Por isso eles aparecem só como links, na seção "Também vale olhar".

## O que aprendi fazendo

- Consumir APIs públicas (JSON) com `urllib`, sem biblioteca externa
- Guardar histórico em JSON e desenhar gráfico em SVG com Python puro
- Expressões regulares (`re`) para achar palavras como "estágio" e "intern"
- Testes automatizados com `unittest`
- Automação com GitHub Actions (cron)
- Hospedagem grátis com GitHub Pages
