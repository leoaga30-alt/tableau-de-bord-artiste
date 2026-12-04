#!/usr/bin/env python3
"""Reco du jour : outil de l'agent du matin (tâche planifiée « reco-du-matin », 10h30).

    python3 _retroplanning/reco.py contexte [AAAA-MM-JJ]
        Tout ce qu'il faut pour choisir la reco, en compact : pipeline, attentes, retards,
        échéances proches, recos récentes et réponses de l'utilisateur, notes et réponses pas encore
        intégrées (lues dans etat.json sans rien valider), tâches sans libellé court.

    python3 _retroplanning/reco.py ajouter --type relance --titre "…" --texte "…" [--opp o-x o-y] [--date AAAA-MM-JJ]
        Écrit (ou remplace) la reco du jour dans crm.json. Types : relance, mail, idee, piste, reflexion, bilan.

    python3 _retroplanning/reco.py court <id_tache> "libellé court"
        Écrit le libellé court d'une tâche dans taches.json (sans toucher à l'id ni au reste).

    python3 _retroplanning/reco.py adresses
        Adresses mail connues (personnes, structures) et leur démarche : pour trier le courrier.

    python3 _retroplanning/reco.py echange --opp o-x [--personne p-x] --sens entrant|sortant --resume "…" --date AAAA-MM-JJ --ref <internet_message_id> [--canal mail]
        Enregistre un échange dans crm.json (ignoré si la même --ref existe déjà).

    echo '[{"date":"2027-01-28","titre":"Concert au Café X","type":"music"}]' | python3 _retroplanning/reco.py agenda
        Remplace _retroplanning/agenda.json (90 jours). type : music (agenda MUSIC) ou dispo (occupé ailleurs).
        Champs : date, fin (option), heure (option), titre (60 car.), type, lieu (option).

Règles vérifiées : titre ≤ 60 caractères, texte ≤ 360, aucun tiret long, opportunités existantes.
Après ajouter / court : python3 _retroplanning/build.py
"""
import argparse, datetime, io, json, os, sys, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))

def config():
    """Réglages de l'installation (prénom, objectif de concerts, compte Instagram) : _retroplanning/config.json."""
    try:
        return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8"))
    except Exception:
        return {}


QUI = config().get("prenom") or "l'utilisateur"
sys.path.insert(0, HERE)
import crm as crmmod  # noqa: E402

F_CRM = os.path.join(HERE, "crm.json")
F_TACHES = os.path.join(HERE, "taches.json")
F_ETAT = os.path.join(HERE, "etat.json")
F_INT = os.path.join(HERE, "etat_integre.json")
F_AGENDA = os.path.join(HERE, "agenda.json")
TYPES = ["relance", "mail", "idee", "piste", "reflexion", "bilan"]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def lire(p, dflt=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return dflt


def ecrire(p, data):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def d(s):
    return datetime.date.fromisoformat(s)


def contexte(auj):
    crm, taches = crmmod.charger()
    j = d(auj)
    print(f"# Contexte reco du {JOURS[j.weekday()]} {j.strftime('%d.%m.%Y')}")
    if j.weekday() == 0:
        print("LUNDI : la reco est un BILAN de la semaine (type bilan).")
    print()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        crmmod.resume(auj)
    print(buf.getvalue().strip())

    ouv = {i: t for i, t in taches.items() if crmmod.ouverte(t)}
    retard = sorted([t for t in ouv.values() if t.get("due") and t["due"] < auj], key=lambda t: t["due"])
    proche = sorted([t for t in ouv.values() if t.get("due") and auj <= t["due"] <= (j + datetime.timedelta(days=10)).isoformat()], key=lambda t: t["due"])
    print("\n## En retard (" + str(len(retard)) + ")")
    for t in retard[:12]:
        print(f"- {t['due']} {t['id']} : {t['label'][:110]}")
    print("\n## Échéances des 10 prochains jours")
    for t in proche:
        print(f"- {t['due']} {t['id']} : {t['label'][:110]}")

    ag = lire(F_AGENDA, {}) or {}
    evs = [e for e in ag.get("evenements", []) if e["date"] >= auj]
    print(f"\n## Agenda (relevé le {ag.get('maj', 'jamais')})")
    for e in evs[:20]:
        print(f"- {e['date']}{(' ' + e['heure']) if e.get('heure') else ''} [{e['type']}] {e['titre']}{(' · ' + e['lieu']) if e.get('lieu') else ''}")
    if not evs:
        print("- rien")
    entrants = [x for x in crm.get("interactions", []) if x.get("sens") == "entrant" and x.get("date", "") >= (j - datetime.timedelta(days=7)).isoformat()]
    if entrants:
        print(f"\n## Réponses reçues ces 7 jours (à mettre en avant si {QUI} n'a pas encore réagi)")
        for x in entrants:
            print(f"- {x['date']} {x.get('opportunite')} ({x.get('canal')}) : {x.get('resume', '')[:200]}")

    ins = lire(os.path.join(HERE, "insta.json"), {}) or {}
    ips = [p for p in ins.get("posts", []) if p.get("vu_le", "") >= (j - datetime.timedelta(days=3)).isoformat()]
    if ips:
        ig = config().get("instagram") or {}
        print(f"\n## Instagram, collection {ig.get('collection', '?')} de @{ig.get('compte', '?')} (3 jours ; rapport VEILLE/instagram.md)")
        for p in ips:
            print(f"- {p['vu_le']} [{p['categorie']}] {p['titre']}{(' · clôture ' + p['echeance']) if p.get('echeance') else ''} : {p.get('resume', '')[:160]}")

    sem = (j - datetime.timedelta(days=7)).isoformat()
    faites = [t for t in taches.values() if t.get("fait") and (t.get("fait_le") or "") >= sem]
    print(f"\n## Cochées ces 7 derniers jours ({len(faites)})")
    for t in faites:
        print(f"- {t.get('fait_le')} {t['id']} : {t['label'][:90]}")
    reps = [(r.get("date", ""), t["id"], r.get("texte", "")) for t in taches.values() for r in t.get("reponses", []) if (r.get("date") or "") >= sem]
    print(f"\n## Réponses de {QUI} aux tâches (7 jours)")
    for dt, tid, tx in sorted(reps):
        print(f"- {dt} {tid} : {tx[:160]}")

    recos = sorted(crm.get("recos", []), key=lambda r: r["date"], reverse=True)
    print("\n## Recos récentes (ne pas se répéter)")
    for r in recos[:14]:
        rep = f" | {QUI} : " + " / ".join(x["texte"] for x in r.get("reponses", [])) if r.get("reponses") else ""
        print(f"- {r['date']} [{r['type']}] {r['titre']} ({', '.join(r.get('opportunites', []))}){rep}")
    notes = [x for x in crm.get("interactions", []) if x.get("canal") == "note" and x.get("date", "") >= (j - datetime.timedelta(days=21)).isoformat()]
    if notes:
        print(f"\n## Notes de {QUI} sur les fiches (21 jours)")
        for x in notes:
            print(f"- {x['date']} {x.get('opportunite')} : {x.get('resume', '')[:200]}")
    inter = sorted([x for x in crm.get("interactions", []) if x.get("canal") != "note"], key=lambda x: x.get("date", ""))[-8:]
    print("\n## Derniers échanges")
    for x in inter:
        print(f"- {x.get('date')} {x.get('opportunite')} ({x.get('sens')}, {x.get('canal')}) : {x.get('resume', '')[:140]}")

    etat, integ = lire(F_ETAT, {}), lire(F_INT, {})
    if etat:
        vus = set(integ.get("notes_vues", []))
        attente = []
        for k, lst in (etat.get("a") or {}).items():
            for n in lst or []:
                if n.get("id") not in vus:
                    attente.append(f"- note {k} : {n.get('text', '').strip()[:200]}")
        for tid, lst in (etat.get("r") or {}).items():
            for r in lst or []:
                if (r.get("ts") or 0) > (etat.get("integre") or 0):
                    attente.append(f"- réponse {tid} : {r.get('texte', '').strip()[:200]}")
        if attente:
            print("\n## Pas encore intégré (écrit dans la page, sera traité à la prochaine session ; à lire seulement)")
            print("\n".join(attente))

    sans = sorted([t for t in ouv.values() if not t.get("court") and t.get("due") and t["due"] <= (j + datetime.timedelta(days=30)).isoformat()], key=lambda t: t["due"])
    print(f"\n## Tâches ouvertes à 30 jours sans libellé court ({len(sans)}) : en écrire au plus 8 par matin")
    for t in sans[:8]:
        print(f"- {t['id']} : {t['label']}")


def verifier_texte(nom, s, n):
    if any(c in s for c in "—–"):
        sys.exit(f"{nom} : tiret long interdit, reformuler.")
    if len(s) > n:
        sys.exit(f"{nom} : {len(s)} caractères, maximum {n}.")


def ajouter(a):
    if a.type not in TYPES:
        sys.exit(f"type inconnu : {a.type} ({', '.join(TYPES)})")
    verifier_texte("titre", a.titre.strip(), 60)
    verifier_texte("texte", a.texte.strip(), 360)
    crm = lire(F_CRM)
    ids = {o["id"] for o in crm["opportunites"]} | {p["id"] for p in crm["projets"]}
    inconnues = [o for o in a.opp if o not in ids]
    if inconnues:
        sys.exit("opportunités inconnues : " + ", ".join(inconnues))
    date = a.date or datetime.date.today().isoformat()
    recos = [r for r in crm.get("recos", []) if r["date"] != date]
    ancienne = next((r for r in crm.get("recos", []) if r["date"] == date), None)
    r = {"date": date, "type": a.type, "titre": a.titre.strip(), "texte": a.texte.strip(), "opportunites": a.opp}
    if ancienne and ancienne.get("reponses"):
        r["reponses"] = ancienne["reponses"]
    recos.append(r)
    crm["recos"] = sorted(recos, key=lambda x: x["date"])
    ecrire(F_CRM, crm)
    print(("Remplacée" if ancienne else "Ajoutée") + f" : reco du {date} [{a.type}] {r['titre']}")


def court(tid, txt):
    txt = txt.strip()
    verifier_texte("libellé court", txt, 48)
    tj = lire(F_TACHES)
    for c in tj["chantiers"]:
        for t in c["taches"]:
            if t["id"] == tid:
                t["court"] = txt
                ecrire(F_TACHES, tj)
                print(f"{tid} : {txt}")
                return
    sys.exit(f"tâche inconnue : {tid}")


def adresses():
    crm = lire(F_CRM)
    opp_de = {}
    for o in crm["opportunites"]:
        if o.get("etape") in ("terminee", "refusee", "abandonnee"):
            continue
        opp_de.setdefault(o.get("structure"), []).append(o["id"])
    for x in crm["personnes"] + crm["structures"]:
        if x.get("email"):
            st = x.get("structure") or x["id"]
            print(f"{x['email']}  ->  {x['id']} ({x['nom']})  démarches : {', '.join(opp_de.get(st, [])) or 'aucune ouverte'}")


def echange(a):
    verifier_texte("resume", a.resume.strip(), 240)
    crm = lire(F_CRM)
    ids = {o["id"] for o in crm["opportunites"]} | {p["id"] for p in crm["projets"]}
    if a.opp not in ids:
        sys.exit(f"opportunité inconnue : {a.opp}")
    if a.personne and a.personne not in {p["id"] for p in crm["personnes"]}:
        sys.exit(f"personne inconnue : {a.personne}")
    if a.sens not in ("entrant", "sortant"):
        sys.exit("--sens : entrant ou sortant")
    if a.ref and any(x.get("ref") == a.ref for x in crm["interactions"]):
        print("Déjà enregistré : " + a.ref)
        return
    x = {"date": a.date, "opportunite": a.opp, "canal": a.canal, "sens": a.sens, "resume": a.resume.strip()}
    if a.personne:
        x["personne"] = a.personne
    if a.ref:
        x["ref"] = a.ref
    crm["interactions"].append(x)
    ecrire(F_CRM, crm)
    print(f"Échange ajouté : {a.date} {a.opp} ({a.sens})")


def agenda():
    try:
        evs = json.load(sys.stdin)
    except Exception as e:
        sys.exit(f"JSON illisible sur l'entrée : {e}")
    out = []
    for e in evs:
        if not isinstance(e, dict) or not e.get("date") or not e.get("titre") or e.get("type") not in ("music", "dispo"):
            sys.exit(f"événement invalide (date, titre, type music|dispo) : {e}")
        d(e["date"][:10])
        verifier_texte("titre", e["titre"].strip(), 60)
        x = {k: e[k] for k in ("date", "fin", "heure", "titre", "type", "lieu") if e.get(k)}
        x["date"] = x["date"][:10]
        if x.get("fin"):
            x["fin"] = x["fin"][:10]
        out.append(x)
    out.sort(key=lambda e: (e["date"], e.get("heure", "")))
    ecrire(F_AGENDA, {"maj": datetime.date.today().isoformat(), "evenements": out})
    print(f"Agenda : {len(out)} événement(s) ({sum(e['type'] == 'music' for e in out)} MUSIC)")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("contexte", "ajouter", "court", "adresses", "echange", "agenda"):
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "contexte":
        contexte(sys.argv[2] if len(sys.argv) > 2 else datetime.date.today().isoformat())
    elif cmd == "adresses":
        adresses()
    elif cmd == "agenda":
        agenda()
    elif cmd == "echange":
        p = argparse.ArgumentParser(prog="reco.py echange")
        p.add_argument("--opp", required=True)
        p.add_argument("--personne")
        p.add_argument("--sens", required=True)
        p.add_argument("--resume", required=True)
        p.add_argument("--date", required=True)
        p.add_argument("--ref")
        p.add_argument("--canal", default="mail")
        echange(p.parse_args(sys.argv[2:]))
    elif cmd == "court":
        if len(sys.argv) != 4:
            sys.exit('usage : reco.py court <id_tache> "libellé court"')
        court(sys.argv[2], sys.argv[3])
    else:
        p = argparse.ArgumentParser(prog="reco.py ajouter")
        p.add_argument("--type", required=True)
        p.add_argument("--titre", required=True)
        p.add_argument("--texte", required=True)
        p.add_argument("--opp", nargs="*", default=[])
        p.add_argument("--date")
        ajouter(p.parse_args(sys.argv[2:]))


if __name__ == "__main__":
    main()
