"""Regras comuns às duas cidades: a mesma régua para todos os vereadores."""
import re, unicodedata

HOMENAGEM = re.compile(
    r"denomina|d[áa] (?:o )?nome|anexa ao nome|t[íi]tulo de cidad[ãa]o|cidad[ãa]o honor[áa]rio|"
    r"utilidade p[úu]blica|institui o dia|institui a semana|dia (?:municipal )?d[aoe]|calend[áa]rio oficial|"
    r"patrim[ôo]nio cultural|homenage|comenda|medalha|voto de (?:louvor|pesar|congratula)|aplauso|"
    r"congratula|pesar", re.I)

_P = r"(?:[A-ZÀ-Ü0-9][\wÀ-ü'.\-]*|d[aeo]s?|e|von|van)"
VIA = re.compile(r"\b(Rua|R\.|Avenida|Av\.|Travessa|Estrada|Rodovia|Alameda|Servid[ãa]o|Pra[çc]a|Viela|Largo)\s+(" + _P + r"(?:\s+" + _P + r"){0,6})")
BAIRRO = re.compile(r"\b([Bb]airro|Loteamento|Distrito|Comunidade|[Cc]omunidade d[aoe]|Localidade|Conjunto|Jardim)\s+(" + _P + r"(?:\s+" + _P + r"){0,5})")
CORTE = re.compile(r"\s+(?:n[º°o]\.?|nº|com|e|em|no|na|nas|nos|até|entre|esquina|próxim\w*|localizad\w*|neste|nesta|deste|desta|para|que|do|da)$", re.I)


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def limpa(s):
    s = re.sub(r"\s+", " ", s or "").strip(" -–:;,.\"“”")
    for _ in range(3):
        s = CORTE.sub("", s)
    return s


def extrair_locais(texto):
    vias = set()
    for m in VIA.finditer(texto or ""):
        tipo = {"R.": "Rua", "Av.": "Avenida"}.get(m.group(1), m.group(1))
        nome = limpa(m.group(2))
        if nome and not re.fullmatch(r"\d+", nome):
            vias.add(f"{tipo} {nome}")
    bairros = set()
    for m in BAIRRO.finditer(texto or ""):
        tipo = m.group(1).split()[0].capitalize()
        nome = limpa(m.group(2))
        if nome:
            bairros.add(f"{tipo} {nome}")
    return sorted(vias), sorted(bairros)


def tipo_projeto(texto):
    return "homenagem" if HOMENAGEM.search(texto or "") else "trabalho"


INTERNO = re.compile(
    r"urg[êe]ncia|minuto de sil[êe]ncio|uso da tribuna|tribuna livre|sess[ãa]o solene|sess[ãa]o especial|"
    r"pedido de vistas?|retirada (?:de|da) pauta|retirada do projeto|adiamento d[ae] (?:vota|discuss|aprecia)|"
    r"desarquiv|arquivamento d[oa] (?:projeto|proposi)|licen[çc]a (?:d[oa] vereador|para (?:tratar|o vereador))|"
    r"dispensa d[ae] (?:parecer|interst[íi]cio|elabora[çc][ãa]o)|inclus[ãa]o na ordem do dia|"
    r"prorroga[çc][ãa]o d[ao] (?:sess[ãa]o|prazo)|comiss[ãa]o (?:especial|parlamentar)", re.I)


def tipo_requerimento(texto):
    """Mesma régua nas duas cidades: homenagem, regra interna da Câmara ou pergunta/cobrança ao Executivo."""
    if HOMENAGEM.search(texto or ""):
        return "homenagem"
    if INTERNO.search((texto or "")[:220]):
        return "interno"
    return "cobranca"


def recorrencias(pedidos):
    cont = {}
    for p in pedidos:
        for rua in p["ruas"]:
            item = cont.setdefault(sem_acento(rua), {"rua": rua, "pedidos": [], "datas": []})
            item["pedidos"].append(p["id"]); item["datas"].append(p["data"])
    rec = [v for v in cont.values() if len(v["pedidos"]) >= 2]
    for v in rec:
        v["datas"] = sorted(set(d for d in v["datas"] if d))
    return sorted(rec, key=lambda v: (-len(v["pedidos"]), v["rua"]))


VERBO = r"(?:indic\w*(?:-se)?|solicit\w*(?:-se)?|requer\w*|suger\w*|prop[õo]\w*)"
FORMULAS = [
    r"^(?:Nos termos regimentais|Na forma regimental|Na forma do Regimento Interno)(?:\s+e\s+no\s+exerc[íi]cio\s+da\s+fun[çc][ãa]o\s+legislativa)?,?\s*",
    r"^(?:O|A)\s+Vereador[a]?\s+(?:que\s+(?:esta|este)?\s*(?:abaixo\s+)?(?:subscreve|assina)|[^,]{3,60}?(?=\s+" + VERBO + r"\b))\s*,?\s*"
    r"(?:no uso de suas atribui[çc][õo]es[^,]*(?:,[^,]*Regimento[^,]*)?,\s*)?(?:vem[^,]*,\s*)?",
    r"^(?:Ao|À|A)\s+(?=(?:Excelent|Ilustr|Prefeito|Chefe|Poder|Executivo|Secretaria))",
    r"^(?:Excelent[íi]ssimo|Ilustr[íi]ssimo)\s+Senhor\s+",
    r"^(?:Prefeito\s+Municipal|Chefe\s+do\s+Poder\s+Executivo(?:\s+Municipal)?|Poder\s+Executivo(?:\s+Municipal)?|Executivo\s+Municipal)"
    r"(?:\s+de\s+Uni[ãa]o\s+da\s+Vit[óo]ria)?\s*,?\s*",
    r"^(?:com\s+c[óo]pia|com\s+encaminhamento)[^,]*?(?:,\s*|\s+(?=" + VERBO + r"))",
    r"^(?:(?:por\s+meio|atrav[ée]s|junto|por\s+interm[ée]dio)\s+d[oa]s?\s+(?:setor|[óo]rg[ãa]o|secretaria|departamento)[^,]*,\s*)",
    r"^" + VERBO + r"\s+(?:(?:ao|à|a|o)\s+(?=(?:Excelent|Ilustr|Prefeito|Chefe|Poder|Executivo))|,\s*|na forma regimental,?\s*)?",
    r"^(?:para\s+)?que,?\s+",
]


def resumir(txt, n=320):
    t = re.sub(r"\s+", " ", txt or "").strip()
    t = re.sub(r"^Solicita-se ao Excelent[íi]ssimo Senhor Prefeito Municipal,?\s*(?:que,?\s*)?", "", t, flags=re.I)
    for _ in range(3):
        for f in FORMULAS:
            t = re.sub(f, "", t, flags=re.I).strip(" ,")
    if t:
        t = t[0].upper() + t[1:]
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def montar_cidade(meta, vereadores, pedidos, projetos, requerimentos=None):
    """Calcula os totais de cada vereador com a mesma regra nas duas cidades."""
    requerimentos = requerimentos or []
    for lst in (pedidos, projetos, requerimentos):
        lst.sort(key=lambda p: (p["data"] or "", p["numero"]), reverse=True)
    for v in vereadores:
        meus = [p for p in projetos if v["nome"] in p["autores"]]
        meus_req = [r for r in requerimentos if v["nome"] in r["autores"]]
        v["pedidos"] = sum(v["nome"] in p["autores"] for p in pedidos)
        v["cobrancas"] = sum(r["tipo"] == "cobranca" for r in meus_req)
        v["projetos_trabalho"] = sum(p["tipo"] == "trabalho" for p in meus)
        v["homenagens"] = sum(p["tipo"] == "homenagem" for p in meus) + sum(r["tipo"] == "homenagem" for r in meus_req)
    return {**meta, "vereadores": vereadores, "pedidos": pedidos, "projetos": projetos,
            "requerimentos": requerimentos, "recorrentes": recorrencias(pedidos)}
