#!/usr/bin/env python3
"""
Radar das Gêmeas do Iguaçu — coleta diária.

Roda os robôs das duas Câmaras, confere se o resultado é plausível e só então grava
data.json e atualiza a cópia embutida no index.html. Se uma cidade vier incompleta,
mantém os dados anteriores dela (o site nunca publica uma coleta quebrada).

Uso:
    pip install requests pypdf
    python coletor/coletar.py               # coleta as duas cidades
    python coletor/coletar.py --so pu       # só Porto União (pu) ou União da Vitória (uva)
    python coletor/coletar.py --embutir     # só copia data.json para dentro do index.html
"""
import argparse, json, re, sys
from datetime import datetime
from pathlib import Path
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import porto_uniao, uniao_vitoria

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "data.json"
ROBOS = {"pu": porto_uniao, "uva": uniao_vitoria}


def plausivel(nova, antiga):
    """Recusa uma coleta com muito menos pedidos que a anterior (sinal de que o site da Câmara mudou)."""
    if not nova["pedidos"]:
        return False
    if antiga and len(nova["pedidos"]) < 0.8 * len(antiga.get("pedidos", [])):
        return False
    return True


def embutir():
    pag = RAIZ / "index.html"
    dados = SAIDA.read_text(encoding="utf-8").replace("</", "<\\/")
    html = re.sub(r'(<script id="dados-embutidos" type="application/json">).*?(</script>)',
                  lambda m: m.group(1) + dados + m.group(2), pag.read_text(encoding="utf-8"), flags=re.S)
    pag.write_text(html, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--so", choices=list(ROBOS))
    ap.add_argument("--embutir", action="store_true")
    a = ap.parse_args()
    if a.embutir:
        return embutir()
    atual = json.loads(SAIDA.read_text(encoding="utf-8")) if SAIDA.exists() else {"cidades": []}
    antigas = {c["id"]: c for c in atual.get("cidades", [])}
    s = requests.Session()
    s.headers["User-Agent"] = "RadarGemeasIguacu/1.0 (projeto cidadao independente; coleta lenta)"
    novas, mudou = dict(antigas), False
    for cid, robo in ROBOS.items():
        if a.so and a.so != cid:
            continue
        print(f"Coletando {cid}…", file=sys.stderr)
        try:
            c = robo.cidade(s)
        except Exception as e:
            print(f"  {cid}: falhou ({e}); mantendo dados anteriores", file=sys.stderr); continue
        if plausivel(c, antigas.get(cid)):
            c["atualizado_em"] = datetime.now().isoformat(timespec="minutes")
            novas[cid] = c; mudou = True
            print(f"  {cid}: {len(c['pedidos'])} pedidos, {len(c['projetos'])} projetos/moções", file=sys.stderr)
        else:
            print(f"  {cid}: coleta incompleta ({len(c['pedidos'])} pedidos); mantendo dados anteriores", file=sys.stderr)
    if not mudou:
        sys.exit("Nenhuma cidade foi atualizada — o site continua com a última versão boa.")
    saida = {"titulo": "Radar das Gêmeas do Iguaçu", "atualizado_em": datetime.now().isoformat(timespec="minutes"),
             "amostra": False, "cidades": [novas[k] for k in ROBOS if k in novas]}
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # o site lê data.json direto; a cópia embutida no index.html só é atualizada com --embutir,
    # assim o robô nunca disputa o index.html com quem está editando a página


if __name__ == "__main__":
    main()
