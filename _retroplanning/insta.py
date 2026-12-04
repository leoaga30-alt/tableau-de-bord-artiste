#!/usr/bin/env python3
"""Instagram du matin : posts enregistrés dans une collection Instagram (réglée dans config.json).

La tâche planifiée « insta-du-matin » lit la collection dans le navigateur intégré
de l'app Claude (connecté au compte de config.json), puis écrit ici ce qu'elle a compris.

    python3 _retroplanning/insta.py vus
        Codes des posts déjà traités (un par ligne) : ne traiter que les autres.

    python3 _retroplanning/insta.py ajouter < /tmp/insta.json
        JSON : liste de posts {code, url, auteur, categorie, titre, resume, pour, angle, lien, echeance}
          categorie : piste (appel, résidence, lieu, festival, aide), inspiration (utile à la musique :
                      live, visuels, son, com d'artiste), hors_champ (tout le reste, juste mémorisé)
          titre ≤ 70 caractères, resume ≤ 320, pour : live | creation | ep | com | tournee | aides | residence
          angle (pistes, facultatif) : aides | residence | expo | tournee | podcast, branche où la piste
                      ira si on l'ajoute aux démarches depuis la home (sinon déduite de « pour »)
          lien : lien externe utile (formulaire, site) ; echeance : AAAA-MM-JJ si une clôture est donnée
        Met à jour _retroplanning/insta.json et réécrit VEILLE/instagram.md.

    python3 _retroplanning/insta.py rapport      # réécrit seulement le rapport
"""
import datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def config():
    """Réglages de l'installation (prénom, objectif de concerts, compte Instagram) : _retroplanning/config.json."""
    try:
        return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8"))
    except Exception:
        return {}
F = os.path.join(HERE, "insta.json")
MD = os.path.join(ROOT, "VEILLE", "instagram.md")
CATS = ("piste", "inspiration", "hors_champ")
ANGLES = ("aides", "residence", "expo", "tournee", "podcast")
POUR = ("live", "creation", "ep", "com", "tournee", "aides", "residence")
NOM_POUR = {"live": "le live", "creation": "la création", "ep": "le prochain EP", "com": "la com", "tournee": "la tournée",
            "aides": "les aides", "residence": "les résidences"}


def charger():
    try:
        return json.load(open(F, encoding="utf-8"))
    except Exception:
        return {"vus": [], "posts": []}


def ecrire(data):
    with open(F, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def verif(nom, s, n):
    if any(c in s for c in "—–"):
        sys.exit(f"{nom} : tiret long interdit, reformuler.")
    if len(s) > n:
        sys.exit(f"{nom} : {len(s)} caractères, maximum {n}.")


def ajouter():
    try:
        items = json.load(sys.stdin)
    except Exception as e:
        sys.exit(f"JSON illisible : {e}")
    data = charger()
    vus = set(data["vus"])
    auj = datetime.date.today().isoformat()
    n = {c: 0 for c in CATS}
    for it in items:
        code = str(it.get("code", "")).strip().strip("/")
        if not code:
            sys.exit(f"post sans code : {it}")
        if code in vus:
            continue
        cat = it.get("categorie")
        if cat not in CATS:
            sys.exit(f"{code} : categorie {cat} inconnue ({', '.join(CATS)})")
        vus.add(code)
        data["vus"].append(code)
        n[cat] += 1
        if cat == "hors_champ":
            continue
        p = {"code": code, "vu_le": auj, "categorie": cat,
             "url": it.get("url") or f"https://www.instagram.com/p/{code}/",
             "auteur": (it.get("auteur") or "").lstrip("@"),
             "titre": (it.get("titre") or "").strip(), "resume": (it.get("resume") or "").strip()}
        verif(f"{code} titre", p["titre"], 70)
        verif(f"{code} resume", p["resume"], 320)
        if not p["titre"]:
            sys.exit(f"{code} : titre manquant")
        if it.get("pour"):
            if it["pour"] not in POUR:
                sys.exit(f"{code} : pour {it['pour']} inconnu ({', '.join(POUR)})")
            p["pour"] = it["pour"]
        if it.get("angle"):
            if it["angle"] not in ANGLES:
                sys.exit(f"{code} : angle {it['angle']} inconnu ({', '.join(ANGLES)})")
            p["angle"] = it["angle"]
        for k in ("lien", "echeance"):
            if it.get(k):
                p[k] = it[k]
        if p.get("echeance"):
            datetime.date.fromisoformat(p["echeance"])
        data["posts"].append(p)
    data["maj"] = auj
    ecrire(data)
    rapport(data)
    print(f"Instagram : {n['piste']} piste(s), {n['inspiration']} inspiration(s), {n['hors_champ']} hors champ")


def rapport(data=None):
    data = data or charger()
    posts = sorted(data["posts"], key=lambda p: p["vu_le"], reverse=True)
    ig = config().get("instagram") or {}
    L = [f"# Instagram : collection « {ig.get('collection', '?')} » de @{ig.get('compte', '?')}", "",
         "Relevé chaque matin par l'agent (navigateur intégré de l'app Claude). Les pistes sont à vérifier avant d'agir ; "
         "rien n'est ajouté aux démarches sans passer par une session avec Claude. Les inspirations nourrissent le carnet du tableau de bord.", "",
         f"Dernier passage : {data.get('maj', 'jamais')} · {len(data['vus'])} posts lus au total.", ""]
    jours = sorted({p["vu_le"] for p in posts}, reverse=True)
    if not jours:
        L.append("Rien pour l'instant : enregistre un post dans ta collection Instagram dédiée.")
    for j in jours:
        d = datetime.date.fromisoformat(j)
        L += [f"## {d.strftime('%d.%m.%Y')}", ""]
        for cat, titre in (("piste", "Pistes"), ("inspiration", "Inspirations")):
            ps = [p for p in posts if p["vu_le"] == j and p["categorie"] == cat]
            if not ps:
                continue
            L += [f"### {titre}", ""]
            for p in ps:
                extra = []
                if p.get("echeance"):
                    extra.append(f"clôture {datetime.date.fromisoformat(p['echeance']).strftime('%d.%m.%Y')}")
                if p.get("pour"):
                    extra.append(f"pour {NOM_POUR[p['pour']]}")
                L.append(f"- **{p['titre']}** ({'@' + p['auteur'] if p['auteur'] else 'post'}){' · ' + ', '.join(extra) if extra else ''}")
                if p["resume"]:
                    L.append(f"  {p['resume']}")
                liens = [f"[post]({p['url']})"] + ([f"[lien]({p['lien']})"] if p.get("lien") else [])
                L.append(f"  {' · '.join(liens)}")
            L.append("")
    os.makedirs(os.path.dirname(MD), exist_ok=True)
    with open(MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L).rstrip() + "\n")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "vus":
        print("\n".join(charger()["vus"]))
    elif cmd == "ajouter":
        ajouter()
    elif cmd == "rapport":
        rapport()
        print("Rapport réécrit : VEILLE/instagram.md")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
