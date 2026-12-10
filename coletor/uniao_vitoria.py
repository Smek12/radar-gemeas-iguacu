"""
União da Vitória (PR) — lê o sistema Legislador da Câmara (legislador.com.br, ID=12).

Indicações (tipo 1) e moções (tipo 3) são lidas uma a uma pela página de texto de cada
proposição; projetos de lei dos vereadores, pela consulta de projetos da legislatura.
"""
import html, re, time
import requests
from comum import extrair_locais, tipo_projeto, tipo_requerimento, montar_cidade, resumir, sem_acento

BASE = "https://www.legislador.com.br/LegisladorWEB.ASP"
ID = 12
ANOS = [2025, 2026, 2027, 2028]
PAUSA = 0.5  # segundos entre pedidos: coleta devagar, sem pesar no servidor

VEREADORES = [
    # nome usado no site, chaves que aparecem no campo "Autor" do sistema, partido
    ("Anderson Cardoso", ["anderson"], "REPUBLICANOS"),
    ("Cleonice Martinazzo Moller", ["cleonice"], "PP"),
    ("Professor Cordovan Neto", ["cordovan"], "PSB"),
    ("Protetora Guga", ["guga", "evelin"], "UNIÃO"),
    ("Joarez Tica", ["joarez"], "DC"),
    ("Alemão da Agropecuária", ["alemao"], "PL"),
    ("Pastora Josi", ["josi"], "DC"),
    ("Júlio Adilson Pires Filho", ["julio adilson", "julio pires"], "PP"),
    ("Professor Márcio F. Utzig", ["utzig"], "PSD"),
    ("Marco Borracha Caus", ["borracha", "marco"], "PL"),
    ("Ricardo Adriano Sass", ["ricardo", "sass"], "PL"),
    ("Thays Bieberbach", ["thays", "bieberbach"], "PT"),
    ("Waldir Luiz Cortellini", ["cortellini", "waldir"], "UNIÃO"),
    ("Manoel Messias Pereira dos Santos", ["manoel messias"], "PT"),  # aparece como autor; fora da composição atual
]
FORA_DA_COMPOSICAO = {"Manoel Messias Pereira dos Santos"}
MESA = {  # conforme a página Mesa Diretora do site da Câmara
    "Professor Cordovan Neto": "Presidente da Câmara", "Waldir Luiz Cortellini": "Vice-Presidente",
    "Marco Borracha Caus": "1º Secretário", "Protetora Guga": "2ª Secretária"}
FICHA = "https://www.uniaodavitoria.pr.leg.br/processo-legislativo/vereadores"


def autores(campo):
    t = sem_acento(campo)
    achados = [n for n, chaves, _ in VEREADORES if any(c in t for c in chaves)]
    return achados or ([re.sub(r"\s+", " ", campo).strip(" .")] if campo.strip() else [])


def texto_html(h):
    h = re.sub(r"<(script|style)[\s\S]*?</\1>", "", h, flags=re.I)
    h = re.sub(r"<br\s*/?>|</(p|div|li|h\d|tr|td|th|dt|dd|span|label|a)>", "\n", h, flags=re.I)
    h = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", h))


def baixar(s, params):
    r = s.get(BASE, params={"ID": ID, **params}, timeout=60)
    r.raise_for_status()
    time.sleep(PAUSA)
    try:
        return texto_html(r.content.decode("utf-8"))
    except UnicodeDecodeError:
        return texto_html(r.content.decode("iso-8859-1"))


def ler_proposicao(t):
    if not re.search(r"\n\s*Autor\s*\n", t):
        return None
    data = re.search(r"\bde (\d{2})/(\d{2})/(\d{4})", t)
    autor = re.search(r"\n\s*Autor\s*\n([\s\S]*?)\n\s*(?:Imagem|Documento Oficial|Arquivo Anexo|Texto)\s*\n", t)
    corpo = re.search(r"\n\s*Texto\s*\n([\s\S]*?)(?:Justificativa|Direitos Autorais|$)", t)
    return ("-".join(reversed(data.groups())) if data else None,
            autor.group(1) if autor else "", re.sub(r"\s+", " ", corpo.group(1)).strip() if corpo else "")


def coletar(s):
    pedidos, projetos, reqs = [], [], []
    for tp in (1, 2, 3):  # 1 indicação, 2 requerimento, 3 moção
        for ano in ANOS:
            nr, falhas = 1, 0
            while falhas < 6:
                t = baixar(s, {"WCI": "ProposicaoTexto", "TPProposicao": tp, "nrProposicao": nr, "aaProposicao": ano})
                p = ler_proposicao(t)
                if p:
                    falhas = 0
                    data, autor, corpo = p
                    url = f"{BASE}?WCI=ProposicaoTexto&ID={ID}&TPProposicao={tp}&nrProposicao={nr}&aaProposicao={ano}"
                    if tp == 1:
                        ruas, bairros = extrair_locais(corpo)
                        pedidos.append({"id": f"Indicação {nr}/{ano}", "numero": nr, "autores": autores(autor),
                                        "texto": resumir(corpo), "ruas": ruas, "bairros": bairros, "data": data,
                                        "sessao": "", "fonte": url})
                    elif tp == 2:
                        reqs.append({"id": f"Requerimento {nr}/{ano}", "numero": nr, "autores": autores(autor),
                                     "texto": resumir(corpo, 260), "tipo": tipo_requerimento(corpo), "data": data, "fonte": url})
                    else:
                        projetos.append({"id": f"Moção {nr}/{ano}", "numero": nr, "autores": autores(autor),
                                         "sumula": resumir(corpo, 260), "tipo": "homenagem", "especie": "Moção",
                                         "data": data, "fonte": url})
                else:
                    falhas += 1
                nr += 1
    # projetos de lei, de resolução e de decreto legislativo de autoria de vereadores
    for e in (1, 2, 3, 4):           # 1 lei ordinária, 2 complementar, 3 decreto legislativo, 4 resolução
        for a in ANOS:
            n, falhas = 1, 0
            while falhas < 6:
                d = baixar(s, {"WCI": "ProjetoTexto", "inEspecie": e, "nrProjeto": n, "aaProjeto": a})
                autor = re.search(r"\n\s*Autor(?:ia)?\s*\n([\s\S]*?)\n\s*(?:Imagem|Documento|Arquivo|Parecer|Anexo|Texto|Ementa|Situa)", d)
                if not autor:
                    falhas += 1; n += 1; continue
                falhas = 0
                if "vereador" in sem_acento(autor.group(1)):
                    ementa = re.search(r"\n\s*Ementa\s*\n([^\n]*)", d)
                    data = re.search(r"\bde (\d{2})/(\d{2})/(\d{4})", d)
                    em = (ementa.group(1).strip() if ementa else "").capitalize()
                    projetos.append({"id": f"Projeto {n}/{a}", "numero": n, "autores": autores(autor.group(1)),
                                     "sumula": em, "tipo": tipo_projeto(em), "especie": "Projeto de lei",
                                     "data": "-".join(reversed(data.groups())) if data else None,
                                     "fonte": f"{BASE}?WCI=ProjetoTexto&ID={ID}&inEspecie={e}&nrProjeto={n}&aaProjeto={a}"})
                n += 1
    return pedidos, projetos, reqs


def cidade(s):
    pedidos, projetos, reqs = coletar(s)
    vers = [{"nome": n, "apelido": "não está na composição atual" if n in FORA_DA_COMPOSICAO else "", "partido": p,
             "cargo": MESA.get(n, ""), "ficha": FICHA} for n, _, p in VEREADORES]
    meta = {"id": "uva", "nome": "União da Vitória", "uf": "PR", "camara": "Câmara Municipal de União da Vitória",
            "camara_url": "https://www.uniaodavitoria.pr.leg.br", "cadeiras": 13,
            "fonte": "Sistema Legislador da Câmara (consulta de proposições e projetos), com o texto integral e o autor de cada documento.",
            "aviso_texto": "Texto resumido; o documento oficial traz a justificativa completa."}
    return montar_cidade(meta, vers, pedidos, projetos, reqs)
