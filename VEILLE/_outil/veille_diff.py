#!/usr/bin/env python3
"""Option C, brique 1 : détecte les pages surveillées qui ont changé, sans Claude.

Lit sources.json (pages et agrégateurs avec une url), télécharge chaque page,
en extrait le texte, le compare à la version gardée dans cache/ et écrit
pages_modifiees.json : statut (nouvelle, modifiee, inchangee, erreur) et,
pour les pages modifiées, les lignes ajoutées depuis la dernière fois.

Usage : python3 veille_diff.py   (depuis n'importe où)
"""
import json, os, re, hashlib, difflib, datetime, urllib.request, urllib.error
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
UA = "Mozilla/5.0 (Macintosh) veille-personnelle/1.0"
MAX_AJOUTS = 60  # lignes ajoutées gardées par page


class Texte(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "head"}
    BLOC = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "tr", "br", "section", "article", "td", "dd", "dt"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOC:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag in self.BLOC:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def texte_de(raw, ctype):
    if "pdf" in ctype:
        return None  # pas d'extraction : on compare l'empreinte brute
    html = raw.decode("utf-8", errors="replace")
    p = Texte()
    p.feed(html)
    lignes = [re.sub(r"\s+", " ", l).strip() for l in "".join(p.out).split("\n")]
    return "\n".join(l for l in lignes if len(l) > 2)


def slug(url):
    return hashlib.sha1(url.encode()).hexdigest()[:16]


def main():
    os.makedirs(CACHE, exist_ok=True)
    src = json.load(open(os.path.join(HERE, "sources.json"), encoding="utf-8"))
    cibles = [s for s in src.get("pages", []) + src.get("agregateurs", []) + src.get("a_valider", []) if s.get("url")]
    res = []
    for s in cibles:
        url = s["url"]
        item = {"nom": s["nom"], "url": url, "categorie": s.get("categorie")}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fr,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=25) as r:
                raw, ctype = r.read(), r.headers.get("Content-Type", "")
        except Exception as e:  # réseau, 403, timeout...
            item.update(statut="erreur", detail=str(e)[:200])
            res.append(item)
            continue
        txt = texte_de(raw, ctype)
        corps = txt if txt is not None else ""
        empreinte = hashlib.sha256(txt.encode() if txt is not None else raw).hexdigest()
        f_txt, f_h = os.path.join(CACHE, slug(url) + ".txt"), os.path.join(CACHE, slug(url) + ".sha")
        ancien_h = open(f_h).read().strip() if os.path.exists(f_h) else None
        if ancien_h is None:
            item["statut"] = "nouvelle"
        elif ancien_h == empreinte:
            item["statut"] = "inchangee"
        else:
            item["statut"] = "modifiee"
            ancien = open(f_txt, encoding="utf-8").read().split("\n") if os.path.exists(f_txt) else []
            ajouts = [l[1:] for l in difflib.unified_diff(ancien, corps.split("\n"), lineterm="", n=0)
                      if l.startswith("+") and not l.startswith("+++")]
            item["lignes_ajoutees"] = ajouts[:MAX_AJOUTS]
            item["nb_lignes_ajoutees"] = len(ajouts)
        open(f_h, "w").write(empreinte)
        open(f_txt, "w", encoding="utf-8").write(corps)
        res.append(item)
    out = {"date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "pages": res}
    json.dump(out, open(os.path.join(HERE, "pages_modifiees.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    compte = {}
    for r in res:
        compte[r["statut"]] = compte.get(r["statut"], 0) + 1
    print("OK", ", ".join(f"{k} {v}" for k, v in sorted(compte.items())) or "aucune page avec url")


if __name__ == "__main__":
    main()
