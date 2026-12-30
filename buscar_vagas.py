"""
Robô de vagas de estágio de TI.

Pensa num carteiro:
  1. BUSCAR   -> passa nas "caixas de correio" das empresas (Greenhouse e Lever)
  2. FILTRAR  -> fica só com as cartas que dizem "estágio" e "TI", no Brasil
  3. MONTAR   -> cola tudo num mural (o arquivo site/index.html)

Como rodar:
  python buscar_vagas.py                      (busca de verdade na internet)
  python buscar_vagas.py --offline exemplos   (usa arquivos de exemplo, sem internet)

Só usa a biblioteca padrão do Python: não precisa instalar nada.
"""

import argparse
import html
import json
import re
import sys
import unicodedata
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

PASTA = Path(__file__).parent
FUSO_BAHIA = timezone(timedelta(hours=-3))

URL_GREENHOUSE = "https://boards-api.greenhouse.io/v1/boards/{apelido}/jobs"
URL_LEVER = "https://api.lever.co/v0/postings/{apelido}?mode=json"


# ---------------------------------------------------------------------------
# Ferramentinhas de texto
# ---------------------------------------------------------------------------

def sem_acento(texto):
    """'Estágio São Paulo' -> 'estagio sao paulo'. Assim a busca não erra por causa de acento."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(letra for letra in texto if not unicodedata.combining(letra))
    return texto.lower()


# \b = "borda da palavra". Assim 'intern' casa com 'Intern', mas NÃO com 'Intermediate' ou 'International'.
PADRAO_ESTAGIO = re.compile(r"\b(estagio|estagiari[oa]s?|estagiari[oa]\(a\)|intern|interns|internship|trainee de verao)\b")

ESTADOS_BR = [
    "ac", "al", "ap", "am", "ba", "ce", "df", "es", "go", "ma", "mt", "ms", "mg", "pa",
    "pb", "pr", "pe", "pi", "rj", "rn", "rs", "ro", "rr", "sc", "sp", "se", "to",
]
NOMES_BR = [
    "brasil", "brazil", "sao paulo", "rio de janeiro", "belo horizonte", "curitiba",
    "porto alegre", "recife", "fortaleza", "florianopolis", "campinas", "osasco",
    "brasilia", "goiania", "manaus", "belem", "vitoria",
]


def e_estagio(titulo, tipo_contrato=""):
    """Responde True se o título (ou o tipo de contrato) diz que é estágio."""
    if PADRAO_ESTAGIO.search(sem_acento(titulo)):
        return True
    return sem_acento(tipo_contrato) in ("internship", "intern", "estagio")


def e_de_ti(titulo, palavras_de_ti):
    """Responde True se alguma palavra de TI aparece no título, como palavra inteira ou começo de palavra."""
    t = sem_acento(titulo)
    for palavra in palavras_de_ti:
        if re.search(r"\b" + re.escape(sem_acento(palavra)), t):
            return True
    return False


def onde_fica(local, pais="", modelo=""):
    """
    Coloca a vaga numa de 4 caixinhas:
      'bahia'  -> Salvador ou Bahia (nosso foco)
      'remoto' -> trabalho remoto no Brasil
      'brasil' -> outra cidade do Brasil
      None     -> fora do Brasil (a vaga é jogada fora)
    """
    l = sem_acento(local)
    # Sigla de estado só vale depois de vírgula ou traço: 'Osasco, SP', 'Salvador - BA'.
    sigla = re.search(r"[,-]\s*(" + "|".join(ESTADOS_BR) + r")\b", l)

    eh_brasil = (
        sem_acento(pais) in ("br", "brasil", "brazil")
        or any(nome in l for nome in NOMES_BR)
        or sigla is not None
        or "remoto" in l          # 'Remoto' escrito em português: vaga daqui
    )
    if not eh_brasil:
        return None

    if "salvador" in l or "bahia" in l or (sigla and sigla.group(1) == "ba"):
        return "bahia"
    if "remot" in l or "home office" in l or sem_acento(modelo) == "remote":
        return "remoto"
    return "brasil"


# ---------------------------------------------------------------------------
# 1. BUSCAR
# ---------------------------------------------------------------------------

def baixar_json(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "site-vagas-estagio/1.0"})
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return json.load(resposta)


def ler_greenhouse(dados, nome_empresa):
    """Transforma a resposta do Greenhouse no nosso formato simples."""
    vagas = []
    for job in dados.get("jobs", []):
        vagas.append({
            "empresa": nome_empresa,
            "titulo": job.get("title", ""),
            "local": (job.get("location") or {}).get("name", ""),
            "pais": "",
            "modelo": "",
            "tipo": "",
            "link": job.get("absolute_url", ""),
            "data": (job.get("first_published") or job.get("updated_at") or "")[:10],
            "fonte": "Greenhouse",
        })
    return vagas


def ler_lever(dados, nome_empresa):
    """Transforma a resposta do Lever no nosso formato simples."""
    vagas = []
    for post in dados if isinstance(dados, list) else []:
        cat = post.get("categories") or {}
        criado = post.get("createdAt")
        data = datetime.fromtimestamp(criado / 1000, timezone.utc).strftime("%Y-%m-%d") if criado else ""
        vagas.append({
            "empresa": nome_empresa,
            "titulo": post.get("text", ""),
            "local": cat.get("location", ""),
            "pais": post.get("country", ""),
            "modelo": post.get("workplaceType", ""),
            "tipo": cat.get("commitment", ""),
            "link": post.get("hostedUrl", ""),
            "data": data,
            "fonte": "Lever",
        })
    return vagas


def buscar_tudo(config, pasta_offline=None):
    """Visita cada empresa. Se uma der erro, anota e segue para a próxima."""
    leitores = {"greenhouse": ler_greenhouse, "lever": ler_lever}
    urls = {"greenhouse": URL_GREENHOUSE, "lever": URL_LEVER}

    if pasta_offline:
        # Modo teste: cada arquivo 'greenhouse_xxx.json' ou 'lever_xxx.json' faz papel de uma empresa.
        tarefas = []
        for arquivo in sorted(Path(pasta_offline).glob("*.json")):
            fonte, _, apelido = arquivo.stem.partition("_")
            if fonte in leitores:
                tarefas.append((fonte, {"nome": f"Exemplo {apelido.title()}", "apelido": apelido}))
    else:
        tarefas = [(f, e) for f in ("greenhouse", "lever") for e in config.get(f, [])]

    todas, erros = [], []
    for fonte, empresa in tarefas:
        try:
            if pasta_offline:
                arquivo = Path(pasta_offline) / f"{fonte}_{empresa['apelido']}.json"
                dados = json.loads(arquivo.read_text(encoding="utf-8"))
            else:
                dados = baixar_json(urls[fonte].format(apelido=empresa["apelido"]))
            vagas = leitores[fonte](dados, empresa["nome"])
            if empresa.get("so_brasil"):
                # Empresa que só contrata no Brasil: 'Remote' sozinho já quer dizer remoto aqui.
                for v in vagas:
                    v["pais"] = v["pais"] or "BR"
            no_brasil = sum(1 for v in vagas if onde_fica(v["local"], v["pais"], v["modelo"]))
            print(f"  {empresa['nome']:<20} {len(vagas):>4} vagas no total, {no_brasil:>3} no Brasil")
            todas.extend(vagas)
        except Exception as erro:  # internet caiu, empresa mudou de apelido, etc.
            print(f"  {empresa['nome']:<20} ERRO: {erro}")
            erros.append(empresa["nome"])
    return todas, erros


# ---------------------------------------------------------------------------
# 2. FILTRAR
# ---------------------------------------------------------------------------

ORDEM = {"bahia": 0, "remoto": 1, "brasil": 2}


def filtrar(vagas, config):
    escolhidas = []
    for v in vagas:
        if not e_estagio(v["titulo"], v["tipo"]):
            continue
        if not e_de_ti(v["titulo"], config["palavras_de_ti"]):
            continue
        lugar = onde_fica(v["local"], v["pais"], v["modelo"])
        if lugar is None:
            continue
        if lugar == "brasil" and not config.get("mostrar_resto_do_brasil", True):
            continue
        v["lugar"] = lugar
        escolhidas.append(v)
    # Bahia primeiro, depois remoto, depois o resto. Dentro de cada grupo, a mais nova primeiro.
    escolhidas.sort(key=lambda v: v["data"], reverse=True)
    escolhidas.sort(key=lambda v: ORDEM[v["lugar"]])
    return escolhidas


# ---------------------------------------------------------------------------
# 3. MONTAR A PÁGINA
# ---------------------------------------------------------------------------

ETIQUETA_LUGAR = {"bahia": "Salvador / BA", "remoto": "Remoto", "brasil": "Brasil"}


def data_br(iso):
    """'2026-12-18' -> '18/12/2026'."""
    if len(iso or "") == 10:
        return f"{iso[8:10]}/{iso[5:7]}/{iso[0:4]}"
    return "data não informada"


def cartao(v):
    e = html.escape
    inicial = e((v["empresa"] or "?")[0].upper())
    return f"""
        <li class="vaga" data-lugar="{v['lugar']}">
          <div class="logo" aria-hidden="true">{inicial}</div>
          <div class="corpo">
            <div class="etiquetas">
              <span class="selo">Vaga direto da empresa</span>
              <span class="tag tag-{v['lugar']}">{ETIQUETA_LUGAR[v['lugar']]}</span>
            </div>
            <h3><a href="{e(v['link'])}" target="_blank" rel="noopener">{e(v['titulo'])}</a></h3>
            <p class="info">{e(v['empresa'])} · {e(v['local'] or ETIQUETA_LUGAR[v['lugar']])}</p>
          </div>
          <div class="lado">
            <span class="data">{e(data_br(v['data']))}</span>
            <a class="botao" href="{e(v['link'])}" target="_blank" rel="noopener">Ver vaga</a>
          </div>
        </li>"""


def montar_pagina(vagas, config, erros, historico=None):
    agora = datetime.now(FUSO_BAHIA).strftime("%d/%m/%Y às %H:%M")
    if vagas:
        lista = "\n".join(cartao(v) for v in vagas)
    else:
        lista = '<li class="vazio">Nenhuma vaga de estágio de TI aberta hoje nas empresas da lista. Amanhã o robô olha de novo.</li>'

    outros = "\n".join(
        f'<li class="outro"><a href="{html.escape(o["link"])}" target="_blank" rel="noopener">{html.escape(o["nome"])} <span aria-hidden="true">↗</span></a>'
        f'<p>{html.escape(o.get("aviso", ""))}</p></li>'
        for o in config.get("outros_lugares", [])
    )
    aviso_erros = (
        f'<p class="erros">Hoje não deu para ler: {html.escape(", ".join(erros))}.</p>' if erros else ""
    )
    conta = {lugar: sum(1 for v in vagas if v["lugar"] == lugar) for lugar in ORDEM}
    empresas = len(config.get("greenhouse", [])) + len(config.get("lever", []))

    modelo = (PASTA / "modelo.html").read_text(encoding="utf-8")
    return (
        modelo.replace("{{ATUALIZADO}}", agora)
        .replace("{{TOTAL}}", str(len(vagas)))
        .replace("{{BAHIA}}", str(conta["bahia"]))
        .replace("{{REMOTO}}", str(conta["remoto"]))
        .replace("{{BRASIL}}", str(conta["brasil"]))
        .replace("{{EMPRESAS}}", str(empresas))
        .replace("{{VAGAS}}", lista)
        .replace("{{OUTROS}}", outros)
        .replace("{{ERROS}}", aviso_erros)
        .replace("{{GRAFICO}}", grafico_svg(historico or []))
        .replace("{{DIAS}}", str(len((historico or [])[-30:])))
    )


# ---------------------------------------------------------------------------
# 4. HISTÓRICO E GRÁFICO
# ---------------------------------------------------------------------------
# Pensa num caderninho: todo dia o robô anota "hoje achei X vagas".
# O caderno fica guardado no próprio site (historico.json). Amanhã o robô
# lê o caderno de ontem, escreve uma linha nova e publica de novo.

def ler_historico_do_site(url_site):
    """Baixa o caderninho que está no site. Se ainda não existe, começa vazio."""
    if not url_site:
        return []
    try:
        dados = baixar_json(url_site.rstrip("/") + "/historico.json")
        return dados if isinstance(dados, list) else []
    except Exception as erro:
        print(f"   Sem histórico anterior ({erro}). Começando um novo.")
        return []


def anotar_dia(historico, dia, vagas, dias_guardados=90):
    """Escreve (ou corrige) a linha de hoje e guarda só os últimos dias."""
    linha = {
        "dia": dia,
        "total": len(vagas),
        "bahia": sum(1 for v in vagas if v["lugar"] == "bahia"),
        "remoto": sum(1 for v in vagas if v["lugar"] == "remoto"),
        "brasil": sum(1 for v in vagas if v["lugar"] == "brasil"),
    }
    sem_hoje = [h for h in historico if h.get("dia") != dia]
    novo = sorted(sem_hoje + [linha], key=lambda h: h["dia"])
    return novo[-dias_guardados:]


def grafico_svg(historico, dias=30):
    """Desenha um gráfico de barras em SVG, sem nenhuma biblioteca."""
    pontos = historico[-dias:]
    if not pontos:
        return ""
    largura, altura, margem = 640, 160, 24
    maior = max(1, max(h["total"] for h in pontos))
    passo = (largura - 2 * margem) / len(pontos)
    barra = min(36, max(4, passo * 0.6))  # barra fina, mesmo com poucos dias
    partes = []
    for i, h in enumerate(pontos):
        alto = (altura - 2 * margem) * h["total"] / maior
        x = margem + i * passo + (passo - barra) / 2
        y = altura - margem - alto
        dia = f"{h['dia'][8:10]}/{h['dia'][5:7]}"
        partes.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{barra:.1f}" height="{max(alto, 2):.1f}" rx="3" class="barra-g">'
            f"<title>{dia}: {h['total']} vagas</title></rect>"
        )
        if len(pontos) <= 10 or i in (0, len(pontos) - 1):
            partes.append(f'<text x="{x + barra / 2:.1f}" y="{altura - 6}" text-anchor="middle" class="rotulo-g">{dia}</text>')
            partes.append(f'<text x="{x + barra / 2:.1f}" y="{y - 6:.1f}" text-anchor="middle" class="valor-g">{h["total"]}</text>')
    linha_base = f'<line x1="{margem}" x2="{largura - margem}" y1="{altura - margem}" y2="{altura - margem}" class="base-g"/>'
    return (
        f'<svg viewBox="0 0 {largura} {altura}" role="img" aria-label="Vagas encontradas por dia nos últimos {len(pontos)} dias">'
        + linha_base + "".join(partes) + "</svg>"
    )


# ---------------------------------------------------------------------------
# O PROGRAMA PRINCIPAL
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Junta vagas de estágio de TI num site.")
    parser.add_argument("--offline", help="pasta com arquivos de exemplo, para testar sem internet")
    args = parser.parse_args()

    config = json.loads((PASTA / "empresas.json").read_text(encoding="utf-8"))

    print("1. Buscando vagas...")
    todas, erros = buscar_tudo(config, args.offline)

    print("2. Filtrando estágio de TI no Brasil...")
    vagas = filtrar(todas, config)
    print(f"   {len(vagas)} vagas passaram no filtro")

    print("3. Montando a página...")
    saida = PASTA / "site"
    saida.mkdir(exist_ok=True)
    hoje = datetime.now(FUSO_BAHIA).strftime("%Y-%m-%d")
    anterior = [] if args.offline else ler_historico_do_site(config.get("url_do_site"))
    historico = anotar_dia(anterior, hoje, vagas)

    (saida / "index.html").write_text(montar_pagina(vagas, config, erros, historico), encoding="utf-8")
    (saida / "vagas.json").write_text(json.dumps(vagas, ensure_ascii=False, indent=2), encoding="utf-8")
    (saida / "historico.json").write_text(json.dumps(historico, ensure_ascii=False, indent=2), encoding="utf-8")
    # Arquivo pequeno que os selos do README leem.
    situacao = {"atualizado": datetime.now(FUSO_BAHIA).strftime("%d/%m/%Y"), "vagas": len(vagas)}
    (saida / "situacao.json").write_text(json.dumps(situacao, ensure_ascii=False), encoding="utf-8")
    print(f"   Pronto: {saida / 'index.html'}")

    # Se TODAS as empresas falharam, avisa o GitHub Actions com erro (aparece um X vermelho).
    total_empresas = len(config.get("greenhouse", [])) + len(config.get("lever", []))
    if not args.offline and total_empresas and len(erros) == total_empresas:
        sys.exit(1)


if __name__ == "__main__":
    main()
