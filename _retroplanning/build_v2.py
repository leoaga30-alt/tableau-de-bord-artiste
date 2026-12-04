#!/usr/bin/env python3
"""Génère TABLEAU_DE_BORD.html (V2) à partir de crm.json, taches.json et des .md.
Lancé aussi à la fin de build.py. Ne jamais éditer TABLEAU_DE_BORD.html à la main.
    python3 _retroplanning/build_v2.py
"""
import datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "TABLEAU_DE_BORD.html")
sys.path.insert(0, HERE)
from build import collect_docs  # noqa: E402


def court(t, n=48):
    """Libellé court d'une tâche (repli si l'agent n'a pas écrit de champ « court »)."""
    t = re.split(r" \(|, | ; ", t)[0]
    if " : " in t:
        a, b = t.split(" : ", 1)
        t = f"{a} · {b}" if len(a.split()) <= 3 else a
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def main():
    for f in ("crm.json", "taches.json", "config.json"):
        if not os.path.exists(os.path.join(HERE, f)):
            sys.exit(f"{f} manquant : lance d'abord ./install.sh à la racine du dossier.")
    cfg = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
    crm = json.load(open(os.path.join(HERE, "crm.json"), encoding="utf-8"))
    tj = json.load(open(os.path.join(HERE, "taches.json"), encoding="utf-8"))
    taches = []
    for c in tj["chantiers"]:
        for t in c["taches"]:
            x = {k: t[k] for k in ("id", "label", "due", "prio", "fait", "doc", "reponses", "archive", "court") if k in t}
            x["court"] = t.get("court") or court(t["label"])
            x["ch"] = c["id"]
            if c.get("archive"):
                x["archive"] = True
            taches.append(x)
    docs = [{"path": d["path"], "folder": d["folder"], "title": d["title"], "mtime": d["mtime"], "html": d["html"], "raw": d["raw"]} for d in collect_docs()]
    integ = 0
    fi = os.path.join(HERE, "etat_integre.json")
    if os.path.exists(fi):
        try:
            integ = json.load(open(fi, encoding="utf-8")).get("ts", 0)
        except Exception:
            pass
    veille = None
    vf = os.path.join(ROOT, "VEILLE", "_outil", "dernier_rapport.json")
    if os.path.exists(vf):
        try:
            veille = json.load(open(vf, encoding="utf-8"))
        except Exception:
            pass
    # couleur de chaque dossier = angle du chantier qui le porte ; dossiers fermés = abandonnés
    cd, fermes = [], []
    for c in sorted(tj["chantiers"], key=lambda c: bool(c.get("archive"))):
        f = c.get("dossier") or ""
        cd.append([f.split("/")[0] if "/" in f else "Racine", c.get("angle", "aides")])
    for f in sorted({d["folder"] for d in docs}):
        rd = os.path.join(ROOT, f, "00_README.md")
        lignes = [l for l in open(rd, encoding="utf-8").read().splitlines() if l.strip()][:3] if os.path.exists(rd) else []
        if any(re.match(r"^>?\s*\**\s*(abandonn|archiv)", l.lower()) for l in lignes[1:]):
            fermes.append(f)
    agenda = {}
    fa = os.path.join(HERE, "agenda.json")
    if os.path.exists(fa):
        try:
            agenda = json.load(open(fa, encoding="utf-8"))
        except Exception:
            pass
    insta = {}
    fi2 = os.path.join(HERE, "insta.json")
    if os.path.exists(fi2):
        try:
            insta = json.load(open(fi2, encoding="utf-8"))
            insta.pop("vus", None)
        except Exception:
            pass
    data = {"config": cfg, "crm": crm, "agenda": agenda, "insta": insta, "chantiers_dossiers": cd, "dossiers_fermes": fermes, "taches": taches, "docs": docs, "integre": integ, "veille": veille,
            "angles": tj.get("angles", []), "build": datetime.datetime.now().strftime("%d.%m.%Y à %H:%M")}
    tpl = open(os.path.join(HERE, "template_v2.html"), encoding="utf-8").read()
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    ini = cfg.get("initiales") or "".join(w[0] for w in (cfg.get("prenom", "") + " " + cfg.get("nom", "")).split())[:2].upper() or "TB"
    titre = "Tableau de bord" + (f" · {cfg['projet']}" if cfg.get("projet") else "")
    import html as _h
    tpl = tpl.replace("__TITRE__", _h.escape(titre)).replace("__INITIALES__", _h.escape(ini))
    open(OUT, "w", encoding="utf-8").write(tpl.replace("__DATA__", payload))
    print(f"OK  {OUT}\n    V2 : {len(crm['opportunites'])} démarches, {len(crm['personnes'])} contacts, {len(taches)} tâches, {len(docs)} documents")


if __name__ == "__main__":
    main()
