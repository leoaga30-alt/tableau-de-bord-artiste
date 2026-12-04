#!/usr/bin/env python3
"""CRM du tableau de bord V2 : contrôle et lecture.

    python3 _retroplanning/crm.py check     # cohérence crm.json <-> taches.json
    python3 _retroplanning/crm.py resume    # vue d'ensemble (pipeline, concerts, attentes, prochaines actions)

crm.json porte personnes, structures, opportunités, projets, événements, interactions.
Les tâches restent dans taches.json (mêmes id) : crm.json ne fait que les rattacher.
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))

def config():
    """Réglages de l'installation (prénom, objectif de concerts, compte Instagram) : _retroplanning/config.json."""
    try:
        return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8"))
    except Exception:
        return {}


QUI = config().get("prenom") or "l'utilisateur"


def charger():
    crm = json.load(open(os.path.join(HERE, "crm.json"), encoding="utf-8"))
    tj = json.load(open(os.path.join(HERE, "taches.json"), encoding="utf-8"))
    taches = {}
    for c in tj["chantiers"]:
        for t in c["taches"]:
            t = dict(t, chantier=c["id"], archive=t.get("archive") or c.get("archive"))
            taches[t["id"]] = t
    return crm, taches


def ouverte(t):
    return t and not t.get("fait") and not t.get("archive")


def prochaine_action(o, taches):
    """La tâche ouverte la plus proche parmi celles de l'opportunité (ou du projet)."""
    if o.get("prochaine_action"):
        return taches.get(o["prochaine_action"])
    ts = [taches[i] for i in o.get("taches", []) if ouverte(taches.get(i))]
    ts.sort(key=lambda t: t.get("due") or "9999")
    return ts[0] if ts else None


def check():
    crm, taches = charger()
    err, warn = [], []
    ids = {}
    for col in ["personnes", "structures", "opportunites", "projets", "evenements"]:
        for x in crm[col]:
            if x["id"] in ids:
                err.append(f"id en double : {x['id']} ({col} et {ids[x['id']]})")
            ids[x["id"]] = col
    P = {x["id"] for x in crm["personnes"]}
    S = {x["id"] for x in crm["structures"]}
    O = {x["id"] for x in crm["opportunites"]}
    etapes = {x["id"]: x for x in crm["etapes"]}
    vu = {}
    for x in crm["personnes"]:
        if x.get("structure") and x["structure"] not in S:
            err.append(f"{x['id']} : structure inconnue {x['structure']}")
    for col in ["opportunites", "projets"]:
        for o in crm[col]:
            if col == "opportunites":
                if o["etape"] not in etapes:
                    err.append(f"{o['id']} : étape inconnue {o['etape']}")
                if o.get("structure") and o["structure"] not in S:
                    err.append(f"{o['id']} : structure inconnue {o['structure']}")
                for p in o.get("personnes", []):
                    if p not in P:
                        err.append(f"{o['id']} : personne inconnue {p}")
            for t in o.get("taches", []):
                if t not in taches:
                    err.append(f"{o['id']} : tâche inconnue {t}")
                elif t in vu:
                    err.append(f"tâche {t} rattachée deux fois ({vu[t]} et {o['id']})")
                else:
                    vu[t] = o["id"]
            if col == "opportunites" and etapes.get(o["etape"], {}).get("ouverte") and not prochaine_action(o, taches) and o["etape"] not in ("envoyee", "relancee", "confirmee"):
                warn.append(f"{o['id']} ({o['etape']}) : aucune prochaine action")
    for e in crm["evenements"]:
        if e.get("opportunite") and e["opportunite"] not in O:
            err.append(f"{e['id']} : opportunité inconnue {e['opportunite']}")
        if e.get("lieu") and e["lieu"] not in S:
            err.append(f"{e['id']} : lieu inconnu {e['lieu']}")
    for x in crm["interactions"]:
        if x.get("personne") and x["personne"] not in P:
            err.append(f"interaction {x['date']} : personne inconnue {x['personne']}")
        if x.get("opportunite") and x["opportunite"] not in O | {p["id"] for p in crm["projets"]}:
            err.append(f"interaction {x['date']} : opportunité inconnue {x['opportunite']}")
    for r in crm.get("recos", []):
        for o in r.get("opportunites", []):
            if o not in O and o not in {p["id"] for p in crm["projets"]}:
                err.append(f"reco {r['date']} : opportunité inconnue {o}")
        if any(c in r.get("titre", "") + r.get("texte", "") for c in "—–"):
            err.append(f"reco {r['date']} : tiret long")
    libres = [t for i, t in taches.items() if i not in vu and ouverte(t)]
    for t in libres:
        warn.append(f"tâche ouverte sans opportunité ni projet : {t['id']} ({t['chantier']})")
    for m in err:
        print("ERREUR ", m)
    for m in warn:
        print("ATTENTION ", m)
    print(f"{len(err)} erreur(s), {len(warn)} avertissement(s). "
          f"{len(taches)} tâches, {len(vu)} rattachées.")
    return 1 if err else 0


def resume(auj=None):
    crm, taches = charger()
    auj = auj or datetime.date.today().isoformat()
    etapes = {x["id"]: x for x in crm["etapes"]}
    S = {x["id"]: x for x in crm["structures"]}
    ouv = [o for o in crm["opportunites"] if etapes[o["etape"]]["ouverte"]]
    print(f"== Pipeline au {auj} : {len(ouv)} opportunités ouvertes")
    for et in crm["etapes"]:
        n = [o for o in crm["opportunites"] if o["etape"] == et["id"]]
        if n and et["ouverte"]:
            print(f"  {et['titre']:<14} {len(n)}")
    an = auj[:4]
    obj = int(config().get("objectif_concerts") or 10)
    joues = [e for e in crm["evenements"] if e.get("type") == "concert" and e["statut"] == "joue" and e["date"][:4] == an]
    a_venir = [e for e in crm["evenements"] if e.get("type") == "concert" and e["statut"] in ("prevu", "confirme", "a_confirmer") and e["date"] >= auj and e["date"][:4] == an]
    print(f"\n== Concerts {an} : {len(joues)}/{obj} joués, {len(a_venir)} à venir")
    print("\n== En attente de réponse")
    for o in ouv:
        if o["etape"] in ("envoyee", "relancee") and o.get("depuis"):
            j = (datetime.date.fromisoformat(auj) - datetime.date.fromisoformat(o["depuis"])).days
            seuil = etapes[o["etape"]].get("relance_jours", 14)
            ra = o.get("reponse_attendue")
            rep = [x for x in crm["interactions"] if x.get("opportunite") == o["id"] and x.get("sens") == "entrant" and x.get("date", "") >= o["depuis"]]
            if rep:
                etat = f"A RÉPONDU le {rep[-1]['date']}"
            elif ra:
                etat = f"attend ({ra})"
            else:
                etat = "RELANCE" if j >= seuil else ""
            print(f"  J+{j:<3} {etat:<22} {o['titre']}")
    print("\n== Prochaines actions (30 jours)")
    lim = (datetime.date.fromisoformat(auj) + datetime.timedelta(days=30)).isoformat()
    lst = []
    for o in ouv + crm["projets"]:
        t = prochaine_action(o, taches)
        if t and (t.get("due") or "9999") <= lim:
            lst.append((t.get("due"), o["titre"], t["label"]))
    for d, ot, l in sorted(lst):
        flag = "RETARD " if d < auj else "       "
        print(f"  {d} {flag}{ot[:38]:<38} {l[:70]}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    sys.exit(check() if cmd == "check" else resume(sys.argv[2] if len(sys.argv) > 2 else None) or 0)
