#!/usr/bin/env python3
"""Synchro entre le tableau de bord (navigateur) et les fichiers du dossier de travail.

Le tableau de bord écrit _retroplanning/etat.json : cases cochées, reports
d'échéance, réponses aux tâches, archivages, documents modifiés, notes,
cases des .md. Ce script compare cet état aux fichiers et :

  python3 _retroplanning/sync_etat.py            liste ce qui reste à intégrer
  python3 _retroplanning/sync_etat.py --hook     idem, silencieux s'il n'y a rien (hook à chaque prompt)
  python3 _retroplanning/sync_etat.py --valider  intègre : cases -> fait, reports -> due,
                                                 réponses -> historique de la tâche, archives -> _archives/,
                                                 cases des .md -> fichiers ; marque le tout comme intégré
  ... --auto                                     tout intègre seul + build.py, et liste les réponses à traiter (hook)
  ... --valider --docs                           écrit aussi les documents en conflit (fichier changé des deux côtés)

Documents modifiés dans la page : écrits seuls (--auto ou --valider) quand le fichier n'a pas bougé
depuis l'ouverture de l'édition (etat.ob) ; sinon signalés comme conflit, à fusionner à la main.
Notes « insta:<code> » : piste Instagram écartée depuis la home (tri: ecarte dans insta.json) ;
une piste ajoutée arrive en « new:opp:ig-<code> » avec data.insta (tri: ajoute, source instagram).
Notes « new:opp:… » et « new:contact:… » : démarches et contacts créés dans la page, ajoutés à crm.json.

Les réponses demandent du jugement : Claude les traite (libellé, .md, CLAUDE.md)
AVANT --valider, qui les range ensuite dans l'historique de la tâche.
Après --valider : python3 _retroplanning/build.py
"""
import json, os, re, sys, shutil, hashlib, datetime, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))

def config():
    """Réglages de l'installation (prénom, objectif de concerts, compte Instagram) : _retroplanning/config.json."""
    try:
        return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8"))
    except Exception:
        return {}


QUI = config().get("prenom") or "l'utilisateur"
ROOT = os.path.dirname(HERE)
F_ETAT = os.path.join(HERE, "etat.json")
F_TACHES = os.path.join(HERE, "taches.json")
F_INT = os.path.join(HERE, "etat_integre.json")
TASK = re.compile(r"^(\s*)[-*]\s+\[( |x|X)\]\s+(.*)$")


def load(p, dflt):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return dflt


def h(txt):
    return hashlib.sha1(txt.encode("utf-8")).hexdigest()[:12]


def court(s, n=90):
    s = re.sub(r"<[^>]+>", "", str(s)).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def jour(ts):
    return datetime.datetime.fromtimestamp(ts / 1000).strftime("%d.%m %H:%M") if ts else "?"


def md_cases(path):
    """Liste (index_ligne, coché) des cases d'un .md, hors citations (comme le rendu de la page)."""
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return None, []
    lines = open(full, encoding="utf-8").read().split("\n")
    res, fence = [], False
    for i, l in enumerate(lines):
        if l.strip().startswith("```"):
            fence = not fence
            continue
        if fence or l.lstrip().startswith(">"):
            continue
        m = TASK.match(l)
        if m:
            res.append((i, m.group(2).lower() == "x"))
    return lines, res


def analyse():
    etat = load(F_ETAT, None)
    if not etat:
        return None, None, None, None
    taches = load(F_TACHES, {"chantiers": []})
    integ = load(F_INT, {"ts": 0, "notes_vues": [], "docs_vus": {}})
    I = integ.get("ts", 0)
    T = {t["id"]: (t, c) for c in taches["chantiers"] for t in c["taches"]}
    out = {"cases": [], "reports": [], "reponses": [], "archives": [], "docs": [], "notes": [], "mdcases": []}

    for tid, o in (etat.get("t") or {}).items():
        if tid in T and bool(o.get("v")) != bool(T[tid][0].get("fait")):
            out["cases"].append((tid, bool(o.get("v"))))
    for tid, o in (etat.get("d") or {}).items():
        if tid in T and o and o.get("ts", 0) > I and (o.get("due") or None) != (T[tid][0].get("due") or None):
            out["reports"].append((tid, T[tid][0].get("due"), o.get("due")))
    for tid, lst in (etat.get("r") or {}).items():
        if tid not in T:
            continue
        connues = {x.get("id") for x in T[tid][0].get("reponses", [])}
        for r in lst or []:
            if r.get("id") not in connues and r.get("ts", 0) > I:
                out["reponses"].append((tid, r))
    for k, o in (etat.get("arch") or {}).items():
        if not o or o.get("ts", 0) <= I:
            continue
        if k.startswith("task:"):
            tid = k[5:]
            if tid in T and not T[tid][0].get("archive"):
                out["archives"].append(("task", tid))
        elif os.path.exists(os.path.join(ROOT, k)):
            out["archives"].append(("doc", k))
    vus = integ.get("docs_vus", {})
    base = etat.get("ob") or {}
    for path, txt in (etat.get("o") or {}).items():
        full = os.path.join(ROOT, path)
        actuel = open(full, encoding="utf-8").read() if os.path.exists(full) else None
        if actuel != txt and vus.get(path) != h(txt):
            out["docs"].append((path, txt, actuel, actuel is not None and base.get(path) == actuel))
    nv = set(integ.get("notes_vues", []))
    for path, lst in (etat.get("a") or {}).items():
        for n in lst or []:
            if n.get("id") not in nv:
                out["notes"].append((path, n))
    for key, v in (etat.get("m") or {}).items():
        if ">" in key or "#" not in key:
            continue
        path, idx = key.rsplit("#", 1)
        _, cases = md_cases(path)
        idx = int(idx)
        if idx < len(cases) and cases[idx][1] != bool(v):
            out["mdcases"].append((path, idx, bool(v)))
    return etat, taches, integ, out


def libelle(taches, tid):
    for c in taches["chantiers"]:
        for t in c["taches"]:
            if t["id"] == tid:
                return court(t["label"])
    return tid


def resume(etat, taches, out, hook):
    n = sum(len(v) for v in out.values())
    if not n:
        if not hook:
            print("Rien à intégrer : le tableau de bord et les fichiers sont d'accord.")
        return
    L = [f"[Tableau de bord] {n} changement(s) faits par {QUI} dans la page, pas encore intégrés (etat.json du {jour(etat.get('maj', 0))}) :"]
    for tid, v in out["cases"]:
        L.append(f"- {'Cochée faite' if v else 'Décochée'} : « {libelle(taches, tid)} » ({tid})")
    for tid, a, b in out["reports"]:
        L.append(f"- Échéance reportée : « {libelle(taches, tid)} » ({tid}) : {a or 'sans date'} -> {b or 'sans date'}")
    for tid, r in out["reponses"]:
        L.append(f"- RÉPONSE sur « {libelle(taches, tid)} » ({tid}) : « {r.get('texte','').strip()} »")
    for kind, k in out["archives"]:
        if kind == "task":
            L.append(f"- Archiver la tâche « {libelle(taches, k)} » ({k})")
        else:
            lies = [t["id"] for c in taches["chantiers"] for t in c["taches"] if t.get("doc") == k or c.get("dossier") == k]
            L.append(f"- Archiver le dossier {k} ({len(lies)} tâche(s) liée(s))")
    for path, txt, actuel, sur in out["docs"]:
        if sur:
            L.append(f"- Document modifié par {QUI} dans la page : {path} (écrit dans le fichier ; relire si une tâche ou un autre doc en dépend)")
        else:
            L.append(f"- Document modifié dans la page, CONFLIT : {path} a aussi changé sur le disque ({len(txt)} caractères contre {len(actuel or '')}). Comparer et fusionner à la main.")
    for path, n_ in out["notes"]:
        if path.startswith("insta:"):
            L.append(f"- Piste Instagram écartée par {QUI} : {n_.get('text','').replace('Piste Instagram écartée : ', '')} (notée dans insta.json)")
            continue
        if path.startswith("new:"):
            d = n_.get("data") or {}
            if n_.get("kind") == "opp" and d.get("insta"):
                L.append(f"- Nouvelle démarche depuis une piste Instagram : « {d.get('titre','')} » ({d.get('angle','')}, repérée). Ajoutée à crm.json : vérifier la piste, compléter (structure, contact, prochaine action).")
            elif n_.get("kind") == "opp":
                L.append(f"- Nouvelle démarche créée par {QUI} : « {d.get('titre','')} » ({d.get('angle','')}, {d.get('etape','reperee')})"
                         + (f", note : « {d['note']} »" if d.get("note") else "") + ". Ajoutée à crm.json : compléter (tâches, doc, contacts).")
            else:
                L.append(f"- Nouveau contact créé par {QUI} : {d.get('nom','')}" + (f", note : « {d['note']} »" if d.get("note") else "") + ". Ajouté à crm.json.")
            continue
        q = f" sur « {court(n_.get('quote',''), 60)} »" if n_.get("quote") else ""
        L.append(f"- {'Commentaire sur le document' if path.endswith('.md') else 'Note ajoutée dans'} {path}{q} : « {n_.get('text','').strip()} »")
    for path, idx, v in out["mdcases"]:
        L.append(f"- Case n°{idx + 1} de {path} {'cochée' if v else 'décochée'} dans la page")
    L.append(f"À faire avant de répondre : traiter les RÉPONSES et les notes (mettre à jour libellés, échéances, .md concernés, CLAUDE.md si c'est une info durable), "
             "puis lancer `python3 _retroplanning/sync_etat.py --valider` (ajouter `--docs` pour écrire les documents modifiés tels quels), "
             "puis `python3 _retroplanning/build.py`. Dire à {QUI} en une ligne ce qui a été intégré.")
    print("\n".join(L))


def slug(t):
    t = unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:32] or "x"


def nouvel_id(prefix, nom, crm):
    pris = {x["id"] for col in ("personnes", "structures", "opportunites", "projets") for x in crm.get(col, [])}
    base = f"{prefix}-{slug(nom)}"
    i, cid = 2, base
    while cid in pris:
        cid, i = f"{base}-{i}", i + 1
    return cid


def trouver(crm, col, nom):
    n = slug(nom)
    return next((x for x in crm.get(col, []) if slug(x.get("nom", "")) == n), None)


def creer(crm, n_, le):
    """Démarche ou contact ajouté dans la page (notes new:opp:… / new:contact:…)."""
    d = n_.get("data") or {}
    def structure(nom, extra=None):
        if not nom:
            return None
        x = trouver(crm, "structures", nom)
        if x is None:
            x = {"id": nouvel_id("s", nom, crm), "nom": nom, "type": "lieu"}
            x.update(extra or {})
            crm["structures"].append(x)
        return x["id"]
    def personne(nom, sid=None):
        if not nom:
            return None
        x = trouver(crm, "personnes", nom)
        if x is None:
            x = {"id": nouvel_id("p", nom, crm), "nom": nom, "relation": "froide"}
            if sid:
                x["structure"] = sid
            crm["personnes"].append(x)
        return x["id"]
    if n_.get("kind") == "opp":
        sid = structure(d.get("structure"))
        pid = personne(d.get("personne"), sid)
        o = {"id": nouvel_id("o", d.get("titre", ""), crm), "titre": d.get("titre", ""), "angle": d.get("angle", "tournee"),
             "etape": d.get("etape", "reperee"), "taches": [], "cree_le": le}
        if sid:
            o["structure"] = sid
        if pid:
            o["personnes"] = [pid]
        if d.get("echeance"):
            o["echeance"] = d["echeance"]
        if o["etape"] in ("envoyee", "relancee", "en_discussion"):
            o["depuis"] = le
        if d.get("note"):
            o["notes"] = d["note"]
        if d.get("insta"):
            o["source"] = "instagram"
            if d.get("lien"):
                o["lien"] = d["lien"]
            marquer_insta(d["insta"], "ajoute", o["id"])
        crm["opportunites"].append(o)
        return
    if d.get("type") == "s":
        x = trouver(crm, "structures", d.get("nom"))
        if x is None:
            x = {"id": nouvel_id("s", d.get("nom", ""), crm), "nom": d.get("nom", "")}
            crm["structures"].append(x)
        x["type"] = d.get("type_structure") or x.get("type") or "lieu"
        for k in ("ville", "site"):
            if d.get(k):
                x[k] = d[k]
    else:
        x = trouver(crm, "personnes", d.get("nom"))
        if x is None:
            x = {"id": nouvel_id("p", d.get("nom", ""), crm), "nom": d.get("nom", "")}
            crm["personnes"].append(x)
        x["relation"] = d.get("relation") or x.get("relation") or "froide"
        if d.get("role"):
            x["role"] = d["role"]
        sid = structure(d.get("structure"))
        if sid:
            x["structure"] = sid
    for k, champ in (("mail", "email"), ("tel", "tel"), ("insta", "insta")):
        if d.get(k):
            x[champ] = d[k]
    if d.get("note"):
        x["notes"] = (x.get("notes", "") + " " + d["note"]).strip()


def marquer_insta(code, tri, opp=None):
    """Range une piste Instagram triée dans la page (ajoutée aux démarches ou écartée)."""
    f = os.path.join(HERE, "insta.json")
    if not os.path.exists(f):
        return
    data = json.load(open(f, encoding="utf-8"))
    for p in data.get("posts", []):
        if p.get("code") == code:
            p["tri"] = tri
            p["trie_le"] = datetime.date.today().isoformat()
            if opp:
                p["opp"] = opp
    with open(f, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def ranger_notes_crm(notes):
    """Garde dans crm.json les réponses aux recos (reco:<date>) et les notes de fiche (crm:<id>) :
    la page les efface une fois intégrées, l'agent du matin en a besoin."""
    for p, n in notes:
        if p.startswith("insta:"):
            marquer_insta(p[6:], "ecarte")
    utiles = [(p, n) for p, n in notes if p.startswith(("reco:", "crm:", "contact:", "new:"))]
    if not utiles:
        return
    f = os.path.join(HERE, "crm.json")
    crm = json.load(open(f, encoding="utf-8"))
    for path, n in utiles:
        texte = (n.get("text") or "").strip()
        le = datetime.datetime.fromtimestamp((n.get("ts") or 0) / 1000).date().isoformat()
        if path.startswith("new:"):
            creer(crm, n, le)
            continue
        if path.startswith("contact:"):
            cid = path[8:]
            x = next((x for col in ("personnes", "structures") for x in crm.get(col, []) if x["id"] == cid), None)
            champ = {"mail": "email", "tel": "tel", "insta": "insta", "site": "site"}.get(n.get("champ"))
            val = (n.get("val") or texte).strip()
            if x is None:
                continue
            if champ:
                x[champ] = val
            else:
                x["notes"] = (x.get("notes", "") + " " + val).strip()
            continue
        if path.startswith("reco:"):
            r = next((r for r in crm.get("recos", []) if r["date"] == path[5:]), None)
            if r is not None:
                r.setdefault("reponses", []).append({"texte": texte, "date": le})
        else:
            crm.setdefault("interactions", []).append({"date": le, "opportunite": path[4:], "canal": "note", "sens": "leo", "resume": texte})
    with open(f, "w", encoding="utf-8") as fh:
        json.dump(crm, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def valider(etat, taches, integ, out, docs):
    T = {t["id"]: (t, c) for c in taches["chantiers"] for t in c["taches"]}
    today = datetime.date.today().isoformat()
    for tid, v in out["cases"]:
        T[tid][0]["fait"] = v
        if v:
            T[tid][0]["fait_le"] = today
        else:
            T[tid][0].pop("fait_le", None)
    for tid, a, b in out["reports"]:
        t = T[tid][0]
        if b:
            t["due"] = b
        else:
            t.pop("due", None)
    for tid, r in out["reponses"]:
        T[tid][0].setdefault("reponses", []).append({"id": r.get("id"), "texte": r.get("texte", ""), "ts": r.get("ts"),
                                                     "date": datetime.datetime.fromtimestamp(r.get("ts", 0) / 1000).date().isoformat()})
    vus = integ.setdefault("docs_vus", {})
    for path, txt, actuel, sur in out["docs"]:
        if docs or sur:
            with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
                f.write(txt)
        vus[path] = h(txt)
    nv = integ.setdefault("notes_vues", [])
    for path, n_ in out["notes"]:
        nv.append(n_.get("id"))
    ranger_notes_crm(out["notes"])
    for path, idx, v in out["mdcases"]:
        lines, cases = md_cases(path)
        li = cases[idx][0]
        lines[li] = re.sub(r"\[( |x|X)\]", "[x]" if v else "[ ]", lines[li], count=1)
        with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    deplaces = []
    for kind, k in out["archives"]:
        if kind == "task":
            T[k][0]["archive"] = True
            T[k][0]["archive_le"] = today
            continue
        src = os.path.join(ROOT, k)
        dst = os.path.join(ROOT, "_archives", k)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        deplaces.append(k)
        for c in taches["chantiers"]:
            if c.get("dossier") == k:
                c["archive"] = True
                c["archive_le"] = today
            for t in c["taches"]:
                if t.get("doc") == k:
                    t["archive"] = True
                    t["archive_le"] = today
    with open(F_TACHES, "w", encoding="utf-8") as f:
        json.dump(taches, f, ensure_ascii=False, indent=2)
    integ["ts"] = etat.get("maj", 0)
    integ["le"] = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    with open(F_INT, "w", encoding="utf-8") as f:
        json.dump(integ, f, ensure_ascii=False, indent=2)
    n = sum(len(v) for v in out.values())
    print(f"Intégré : {n} changement(s)." + (f" Déplacés dans _archives/ : {', '.join(deplaces)}." if deplaces else "")
          + " Lancer maintenant : python3 _retroplanning/build.py")


def main():
    hook = "--hook" in sys.argv
    etat, taches, integ, out = analyse()
    if etat is None:
        if not hook:
            print("Pas encore de _retroplanning/etat.json : le tableau de bord n'a rien écrit (dossier pas connecté ?).")
        return
    if "--auto" in sys.argv:
        if not sum(len(v) for v in out.values()):
            return
        import io, contextlib, subprocess
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            resume(etat, taches, out, True)
        detail = [l for l in buf.getvalue().splitlines()[1:-1]]
        with contextlib.redirect_stdout(io.StringIO()):
            valider(etat, taches, integ, out, False)
        subprocess.run([sys.executable, os.path.join(HERE, "build.py")], cwd=ROOT, capture_output=True)
        a_traiter = [l for l in detail if l.startswith(("- RÉPONSE", "- Note", "- Commentaire", "- Document", "- Nouve"))]
        print("[Tableau de bord] Synchro automatique faite (taches.json, _archives, tableau régénéré) :")
        print("\n".join(detail))
        if a_traiter:
            print("À TRAITER par Claude avant de répondre : appliquer ces réponses / notes (libellés, échéances, .md concernés, CLAUDE.md si durable), "
                  "puis python3 _retroplanning/build.py. Commentaire sur un document : modifier le doc et/ou ajouter ou changer une tâche en conséquence. Nouvelle démarche : la compléter. CONFLIT de document : fusionner à la main.")
        print(f"Le dire à {QUI} en une ligne.")
        return
    if "--valider" in sys.argv:
        valider(etat, taches, integ, out, "--docs" in sys.argv)
    else:
        resume(etat, taches, out, hook)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # un hook ne doit jamais bloquer la conversation
        if "--hook" in sys.argv:
            print(f"[Tableau de bord] synchro illisible : {e}")
        else:
            raise
