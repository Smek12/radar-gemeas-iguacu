"""
Porto União (SC) — lê as pautas (Ordem do Dia) em PDF do site oficial da Câmara.

Os PDFs são listados pela API pública do WordPress do site (cmpu.sc.gov.br/wp-json/wp/v2/media).
"""
import io, re, time
from pathlib import Path
from pypdf import PdfReader
from comum import extrair_locais, tipo_projeto, tipo_requerimento, montar_cidade, resumir, sem_acento

SITE = "https://cmpu.sc.gov.br"
CACHE = Path(__file__).resolve().parent / "cache"
INICIO = "2025-01-01"

VEREADORES = [  # nome, apelido, página oficial, chaves que aparecem nas pautas
    ("Alceu Jung", "", "4799", ["alceu"]),
    ("Almir Olimpio Borini", "Almir Borini", "4811", ["almir", "borini"]),
    ("Ana Cristina Alves de Paula", "", "7424", ["ana cristina"]),
    ("Fernando Batista Alves", "Fernando Barulho", "4809", ["fernando"]),
    ("Gildo Luiz Masselai", "Gildo Masselai", "4807", ["gildo", "masselai"]),
    ("Luiz Alberto Pasqualin", "Pasqualin", "4806", ["pasqualin", "pascoalim", "luiz alberto"]),
    ("Miguel Von Guilsa", "Miguel Von", "4805", ["miguel", "guilsa"]),
    ("Sandro Luciano Calicoski", "Sandro Batata", "10120", ["sandro", "calikoski", "calicoski"]),
    ("Vanderlei Werle", "", "7226", ["vanderlei", "werle"]),
    ("Vanessa Witiuk Ferreira", "", "4801", ["vanessa", "witiuk"]),
    ("Walbert de Paula e Souza", "Dr. Walbert", "4800", ["walbert"]),
]
MESA = {  # Mesa Diretora 2026, conforme o site da Câmara
    "Sandro Luciano Calicoski": "Presidente da Câmara", "Miguel Von Guilsa": "Vice-Presidente",
    "Luiz Alberto Pasqualin": "1º Secretário", "Fernando Batista Alves": "2º Secretário"}

ITEM = re.compile(
    r"^(Indica[çc][ãa]o|Requerimento|Projeto de (?:Lei|Resolu[çc][ãa]o|Decreto)(?:\s+[^\sn]\S*){0,2}|Mo[çc][ãa]o(?:\s+de\s+\S+)?)\s*"
    r"n[º°o.]*\s*0*(\d+)\s*/\s*(\d{4}),?\s*(?:de autoria|apresentad[ao]|oriund[ao])?\s*(.*?)"
    r"(?::|,?\s*com a (?:seguinte )?(?:ementa|s[úu]mula)\s*:?|,\s*(?=(?:para|ao|à)\s))\s*(.*)$", re.I | re.S)
CABECALHO = re.compile(r"\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][A-ZÁÉÍÓÚÂÊÔÃÕÇ ,]{6,}:.*$", re.S)


def autores(trecho):
    t = sem_acento(trecho)
    return [n for n, _, _, ch in VEREADORES if any(c in t for c in ch)]


def listar_pautas(s):
    urls, pagina = [], 1
    while True:
        r = s.get(f"{SITE}/wp-json/wp/v2/media", timeout=60, params={
            "search": "ordem do dia", "mime_type": "application/pdf", "per_page": 100, "page": pagina,
            "after": f"{INICIO}T00:00:00", "_fields": "source_url,date"})
        if r.status_code == 400:
            break
        r.raise_for_status()
        lote = r.json()
        urls += [(x["source_url"], x["date"][:10]) for x in lote]
        if not lote or pagina >= int(r.headers.get("X-WP-TotalPages", 1)):
            break
        pagina += 1
    return urls


def texto_pdf(s, url):
    CACHE.mkdir(exist_ok=True)
    arq = CACHE / re.sub(r"[^\w.-]", "_", url.split("/files/")[-1])
    if not arq.exists():
        r = s.get(url, timeout=90); r.raise_for_status(); arq.write_bytes(r.content); time.sleep(1)
    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(arq.read_bytes())).pages)


TIMBRE = re.compile(  # cabeçalho/rodapé impresso em toda página do PDF (endereço da Câmara etc.)
    r"^.*(?:ESTADO DE SANTA\s+CATARINA|C[ÂA]MARA MUNICIPAL DE PORTO UNI|Pra[çc]a\s+Herc\s*[íi]lio\s+Luz,?\s*s/n|"
    r"www\.cmpu|secretariacmpu|Fone/Fax).*$", re.I | re.M)


def ler_pauta(t, url, data_pub):
    t = TIMBRE.sub("", t)
    d = re.search(r"Data:\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})", t)
    data = f"{d.group(3)}-{int(d.group(2)):02d}-{int(d.group(1)):02d}" if d else data_pub
    ses = re.search(r"(\d+)\s*[ªa]\s*Sess[ãa]o\s+(Ordin[áa]ria|Extraordin[áa]ria)", t, re.I)
    sessao = f"{ses.group(1)}ª Sessão {'Extraordinária' if 'xtra' in ses.group(2) else 'Ordinária'}" if ses else ""
    for bloco in re.split(r"\n\s*[-–•]\s+", t)[1:]:
        bloco = re.sub(r"\s+", " ", CABECALHO.sub("", bloco)).strip()
        bloco = re.sub(r"\s*Encaminhar para.*$", "", bloco)
        m = ITEM.match(bloco)
        if not m or re.search(r"Executivo", m.group(4), re.I):
            continue
        ini = sem_acento(m.group(1))
        tipo = "I" if ini.startswith("indic") else "R" if ini.startswith("requer") else "M" if ini.startswith("mo") else "P"
        a = autores(m.group(4)) or autores(m.group(5)[:200])
        yield tipo, int(m.group(2)), int(m.group(3)), a, data, sessao, m.group(5).strip("\"“” ")


def cidade(s):
    vistos, pedidos, projetos, reqs = set(), [], [], []
    for url, pub in listar_pautas(s):
        fonte = url.replace(f"{SITE}/files/", "https://static5.cmpu.sc.gov.br/files/")
        try:
            t = texto_pdf(s, fonte)
        except Exception as e:
            print("  falhou", url, e); continue
        for tipo, num, ano, aut, data, sessao, txt in ler_pauta(t, url, pub):
            chave = (tipo, num, ano)
            if chave in vistos:
                continue
            vistos.add(chave)
            if tipo == "R":
                reqs.append({"id": f"Requerimento {num}/{ano}", "numero": num, "autores": aut or ["Mesa Diretora ou comissão"],
                             "texto": resumir(txt, 260), "tipo": tipo_requerimento(txt), "data": data, "fonte": fonte})
            elif tipo == "I":
                ruas, bairros = extrair_locais(txt)
                pedidos.append({"id": f"Indicação {num}/{ano}", "numero": num, "autores": aut, "texto": resumir(txt),
                                "ruas": ruas, "bairros": bairros, "data": data, "sessao": sessao, "fonte": fonte})
            else:
                projetos.append({"id": f"{'Moção' if tipo == 'M' else 'Projeto'} {num}/{ano}", "numero": num,
                                 "autores": aut or ["Mesa Diretora ou comissão"], "sumula": resumir(txt, 260),
                                 "tipo": "homenagem" if tipo == "M" else tipo_projeto(txt),
                                 "especie": "Moção" if tipo == "M" else "Projeto de lei", "data": data, "fonte": fonte})
    vers = [{"nome": n, "apelido": a, "partido": "", "cargo": MESA.get(n, ""), "ficha": f"{SITE}/vereadores/{i}/"}
            for n, a, i, _ in VEREADORES]
    meta = {"id": "pu", "nome": "Porto União", "uf": "SC", "camara": "Câmara Municipal de Porto União",
            "camara_url": SITE, "cadeiras": 11,
            "fonte": "Pautas das sessões (Ordem do Dia) publicadas em PDF no site oficial da Câmara. As indicações e projetos aparecem nas pautas quando são lidos em plenário.",
            "aviso_texto": "Texto resumido a partir da pauta; o documento oficial traz a redação completa."}
    return montar_cidade(meta, vers, pedidos, projetos, reqs)
