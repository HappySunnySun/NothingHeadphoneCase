#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generer_boite.py
================
Génère un modèle 3D imprimable d'une boîte de rangement pour le casque
Nothing Headphone (a), avec CadQuery.

Le casque se glisse À PLAT dans une empreinte en U (2 barres pour les
oreillettes + 1 barre pour l'arceau). Le milieu sous l'arceau reste plein.
Un couvercle séparé (plaque + cerclage) se fabrique à part, imprimé à plat.

Sorties (dossier ./stl/, unités = millimètres) :
    Boite_1a1_avec_pockets_cables.stl
    Boite_1a1_sans_pockets_cables.stl
    Boite_mini_1a2.stl
    Couvercle_1a1.stl
    Couvercle_mini_1a2.stl
    README.md
    aperçus PNG (vue de dessus + vue 3D)

Usage :  python3 generer_boite.py
"""

import os

import cadquery as cq
from cadquery import exporters

# ============================================================
# PARAMÈTRES (toutes les cotes en millimètres)
# ============================================================

# ---- Cotes du casque, issues du dessin technique ----
HAUTEUR_TOTALE = 158.7         # vue de face : hauteur totale = longueur à plat
EPAISSEUR_OREILLETTES = 40.08  # vue de face : épaisseur des oreillettes
OREILLETTE_HAUT = 76.00        # vue de droite : hauteur d'une oreillette
OREILLETTE_LARGE = 55.50       # vue de droite : largeur d'une oreillette
ARCEAU = 79.5                  # vue de droite : largeur de l'arceau
LARGEUR_A_PLAT = 172.0         # largeur à plat : NON cotée sur le dessin -> paramètre

# ---- Jeux ----
JEU = 3.0                      # jeu autour du casque dans l'empreinte
JEU_COUVERCLE = 1.0            # jeu entre le cerclage du couvercle et les parois

# ---- Boîte ----
COTE_INTERIEUR = 190.0         # boîte carrée (vue de dessus), côté intérieur
PAROI = 4.0                    # épaisseur des parois
FOND = 5.0                     # épaisseur du fond (hauteur totale = FOND + profondeur empreinte)
CABLE_POCKETS = True           # True = variante avec poches à câbles, False = sans

# ---- Poches à câbles (haut gauche / haut droite) ----
COTE_POCKET_CABLE = 26.0       # poches carrées d'environ 26 mm
CHANFREIN_CABLE = 4.0          # chanfrein des poches à câbles
PROFONDEUR_POCKET_CABLE = 30.0 # profondeur des poches à câbles

# ---- Décroché pour le doigt (bas de chaque poche d'oreillette) ----
RAYON_DECROCHE = 8.0

# ---- Couvercle ----
EPAISSEUR_PLAQUE = 4.0         # épaisseur de la plaque du couvercle
HAUTEUR_CERCLAGE = 10.0        # hauteur du cerclage qui s'emboîte sur les parois

# ---- Variantes ----
ECHELLE_MINI = 0.5             # échelle 1:2 pour la version miniature de test
DOSSIER_STL = "stl"            # dossier de sortie


# ============================================================
# GÉOMÉTRIE DÉRIVÉE
# ============================================================

def geometrie(e):
    """Renvoie les cotes dérivées mises à l'échelle e (1.0 = 1:1, 0.5 = 1:2)."""
    g = {}
    g["e"] = e
    g["L_int"] = COTE_INTERIEUR * e                     # côté intérieur
    g["paroi"] = PAROI * e
    g["fond"] = FOND * e
    g["cote_ext"] = g["L_int"] + 2 * g["paroi"]          # côté extérieur
    g["prof_poche"] = (EPAISSEUR_OREILLETTES + JEU) * e  # profondeur empreinte casque
    g["h_ext"] = g["fond"] + g["prof_poche"]             # hauteur extérieure
    g["j"] = JEU * e                                    # jeu mis à l'échelle
    return g


def centres_empreinte(e):
    """Centres des 2 poches d'oreillettes et de la barre d'arceau.

    Repère : boîte centrée en (0,0), arceau en haut (+Y), oreillettes en bas (-Y).
    Empreinte à plat : LARGEUR_A_PLAT (X) x HAUTEUR_TOTALE (Y), centrée.
    """
    a = LARGEUR_A_PLAT * e / 2.0     # demi-largeur de l'empreinte (86 mm à l'échelle 1)
    b = HAUTEUR_TOTALE * e / 2.0     # demi-longueur de l'empreinte (79.35 mm à l'échelle 1)
    lar = OREILLETTE_LARGE * e
    haut = OREILLETTE_HAUT * e
    cx_oreillette = a - lar / 2.0    # centre X de chaque poche d'oreillette (+/- 58.25 mm)
    cy_oreillette = -b + haut / 2.0  # centre Y des poches d'oreillettes (-39.35 mm)
    cy_arceau = haut / 2.0           # centre Y de la barre d'arceau (+38 mm)
    return cx_oreillette, cy_oreillette, cy_arceau, a, b


# ============================================================
# CONSTRUCTION DES SOLIDES
# ============================================================

def construire_boite(e, avec_pockets_cables):
    """Boîte carrée avec empreinte en U pour le casque, à l'échelle e."""
    g = geometrie(e)
    j = g["j"]
    prof = g["prof_poche"]
    lar = OREILLETTE_LARGE * e
    haut = OREILLETTE_HAUT * e
    arc = ARCEAU * e
    cx_o, cy_o, cy_a, a, b = centres_empreinte(e)

    # Coque pleine (origine au centre de la face inférieure) : seule l'empreinte
    # en U (et les poches à câbles) est évidée, le milieu sous l'arceau reste plein.
    boite = cq.Workplane("XY").box(
        g["cote_ext"], g["cote_ext"], g["h_ext"], centered=(True, True, False)
    )

    # Les découpes sont faites avec des prismes ancrés sur des plans à origine
    # fixe (0,0) : le plan de l'empreinte démarre au niveau du fond (Z = fond).
    plan_empreinte = cq.Workplane("XY", origin=(0, 0, g["fond"]))

    # Empreinte en U (profondeur = 40.08 + jeu, ouverte sur le dessus)
    # 2 barres pour les oreillettes (55.5 x 76 + jeu)
    for sx in (-1, 1):
        prisme = (
            plan_empreinte.center(sx * cx_o, cy_o)
            .rect(lar + 2 * j, haut + 2 * j)
            .extrude(prof + 1)   # +1 mm au-dessus du couvercle de la boîte
        )
        boite = boite.cut(prisme)
    # Barre pour l'arceau (en haut)
    hauteur_arceau = 2 * b - haut  # HAUTEUR_TOTALE - OREILLETTE_HAUT
    prisme = (
        plan_empreinte.center(0, cy_a)
        .rect(arc + 2 * j, hauteur_arceau + 2 * j)
        .extrude(prof + 1)
    )
    boite = boite.cut(prisme)

    # Poches à câbles carrées et chanfreinées, en haut à gauche / à droite
    if avec_pockets_cables:
        cote = COTE_POCKET_CABLE * e
        ch = min(CHANFREIN_CABLE * e, cote / 2.0)
        h = cote / 2.0
        px = g["L_int"] / 2.0 - j - h   # centre X des poches (+/- 79 mm)
        py = g["L_int"] / 2.0 - j - h   # centre Y des poches (+79 mm)
        prof_cable = PROFONDEUR_POCKET_CABLE * e
        plan_cable = cq.Workplane("XY", origin=(0, 0, g["h_ext"] - prof_cable))
        for sx in (-1, 1):
            cx = sx * px
            pts = [
                (cx - h + ch, py - h), (cx + h - ch, py - h),
                (cx + h, py - h + ch), (cx + h, py + h - ch),
                (cx + h - ch, py + h), (cx - h + ch, py + h),
                (cx - h, py + h - ch), (cx - h, py - h + ch),
            ]
            prisme = plan_cable.polyline(pts).close().extrude(prof_cable + 1)
            boite = boite.cut(prisme)

    # Décroché pour le doigt au bas de chaque poche d'oreillette
    r = RAYON_DECROCHE * e
    for sx in (-1, 1):
        prisme = (
            plan_empreinte.center(sx * cx_o, -b - j)   # bord inférieur de la poche
            .circle(r)
            .extrude(prof + 1)
        )
        boite = boite.cut(prisme)
    return boite


def construire_couvercle(e):
    """Couvercle séparé : plaque carrée + cerclage emboîtant (jeu 1 mm), à l'échelle e."""
    g = geometrie(e)
    jeu = JEU_COUVERCLE * e
    cote_cerclage_int = g["cote_ext"] + 2 * jeu                 # 200 mm à l'échelle 1
    cote_cerclage_ext = cote_cerclage_int + 2 * g["paroi"]      # 208 mm à l'échelle 1
    ep = EPAISSEUR_PLAQUE * e
    hc = HAUTEUR_CERCLAGE * e

    # Plaque pleine (imprimée à plat)
    plaque = cq.Workplane("XY").box(
        cote_cerclage_ext, cote_cerclage_ext, ep, centered=(True, True, False)
    )
    # Cerclage (jupe) sous la plaque, évidé au centre avec le jeu de 1 mm
    jupe = (
        cq.Workplane("XY")
        .box(cote_cerclage_ext, cote_cerclage_ext, hc, centered=(True, True, False))
        .translate((0, 0, -hc))
    )
    jupe = (
        jupe.faces(">Z").workplane()
        .rect(cote_cerclage_int, cote_cerclage_int)
        .cutBlind(-hc)
    )
    return plaque.union(jupe)


# ============================================================
# VÉRIFICATIONS ET EXPORTS
# ============================================================

def verifier(wp, nom):
    """Vérifie qu'un solide est valide, watertight et de volume > 0, puis l'affiche."""
    s = wp.val()
    valide = s.isValid()
    volume = s.Volume()
    bb = s.BoundingBox()
    nb_faces = len(s.Faces())
    print(f"[{nom}]")
    print(f"  valide (isValid) : {valide}")
    print(f"  volume           : {volume:.1f} mm3")
    print(f"  bounding box     : X [{bb.xmin:.2f} ; {bb.xmax:.2f}]  "
          f"Y [{bb.ymin:.2f} ; {bb.ymax:.2f}]  Z [{bb.zmin:.2f} ; {bb.zmax:.2f}]")
    print(f"  dimensions       : {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm")
    print(f"  nombre de faces  : {nb_faces}")
    if not valide:
        raise ValueError(f"Solide invalide : {nom}")
    if volume <= 0:
        raise ValueError(f"Volume non positif : {nom}")
    return {
        "nom": nom, "valide": valide, "volume": volume,
        "dim": (bb.xlen, bb.ylen, bb.zlen), "faces": nb_faces,
    }


def exporter_stl(wp, chemin):
    """Export STL binaire (cadquery exporte du binaire par défaut pour .stl)."""
    exporters.export(wp, chemin)
    print(f"  -> export STL binaire : {chemin} ({os.path.getsize(chemin)} octets)")


def apercu_png(shape, nom_base, dossier):
    """Génère un aperçu PNG : vue de dessus + vue 3D (via matplotlib)."""
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    verts, tris = shape.tessellate(0.2)
    V = np.array([[v.x, v.y, v.z] for v in verts])
    maillage = V[np.asarray(tris)]
    bb = shape.BoundingBox()

    # Vue de dessus
    fig, ax = plt.subplots(figsize=(7, 7))
    for tri in maillage:
        ax.fill(tri[:, 0], tri[:, 1], facecolor="lightblue", edgecolor="steelblue", lw=0.15)
    ax.set_aspect("equal")
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_title(f"{nom_base} - vue de dessus")
    fig.savefig(os.path.join(dossier, f"{nom_base}_dessus.png"), dpi=150)
    plt.close(fig)

    # Vue 3D
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")
    pc = Poly3DCollection(maillage, facecolor="lightblue", edgecolor="k", linewidths=0.05)
    ax.add_collection3d(pc)
    ax.set_xlim(bb.xmin, bb.xmax)
    ax.set_ylim(bb.ymin, bb.ymax)
    ax.set_zlim(bb.zmin, bb.zmax)
    ax.set_box_aspect((bb.xlen, bb.ylen, bb.zlen))
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")
    ax.set_title(f"{nom_base} - vue 3D")
    fig.savefig(os.path.join(dossier, f"{nom_base}_3d.png"), dpi=150)
    plt.close(fig)
    print(f"  -> aperçus PNG : {nom_base}_dessus.png / {nom_base}_3d.png")


def verifier_empreinte(wp):
    """Vérifie par points que l'empreinte en U est bien évidée et le milieu plein."""
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_IN

    s = wp.val()
    clf = BRepClass3d_SolidClassifier(s.wrapped)

    def dedans(x, y, z):
        clf.Perform(gp_Pnt(x, y, z), 1e-6)
        return clf.State() == TopAbs_IN

    z = 24.0  # profondeur intermédiaire (dans l'empreinte et les poches câbles)
    cx_o, cy_o, cy_a, a, b = centres_empreinte(1.0)
    px = COTE_INTERIEUR / 2.0 - JEU - COTE_POCKET_CABLE / 2.0
    tests = [
        ("poche oreillette gauche", -cx_o, cy_o, z, False),
        ("poche oreillette droite", cx_o, cy_o, z, False),
        ("barre arceau", 0.0, cy_a, z, False),
        ("milieu sous l'arceau (plein)", 0.0, cy_o, z, True),
        ("poche câble haut gauche", -px, px, z, False),
        ("poche câble haut droite", px, px, z, False),
        ("paroi (pleine)", 0.0, -COTE_INTERIEUR / 2.0 - PAROI / 2.0, z, True),
        ("fond sous empreinte (plein)", -cx_o, cy_o, 2.0, True),
    ]
    ok = True
    for nom, x, y, zz, attendu in tests:
        obtenu = dedans(x, y, zz)
        statut = "OK" if obtenu == attendu else "ÉCHEC"
        if obtenu != attendu:
            ok = False
        print(f"  point [{nom}] ({x}, {y}, {zz}) : plein={obtenu} attendu={attendu} -> {statut}")
    if not ok:
        raise ValueError("Vérification de l'empreinte échouée")
    print("  empreinte en U conforme (milieu sous l'arceau plein, pas de trou traversant)")


def ecrire_readme(dossier, resultats):
    """Écrit le README.md avec les cotes finales, volumes et conseils d'impression."""
    b = resultats["Boite_1a1_avec_pockets_cables"]
    bm = resultats["Boite_mini_1a2"]
    c = resultats["Couvercle_1a1"]
    lignes = f"""# Boîte de rangement - Nothing Headphone (a)

Fichiers générés par `generer_boite.py` (CadQuery), unités en millimètres.

## Fichiers STL

| Fichier | Description |
|---|---|
| `Boite_1a1_avec_pockets_cables.stl` | Boîte 1:1 avec poches à câbles |
| `Boite_1a1_sans_pockets_cables.stl` | Boîte 1:1 sans poches à câbles |
| `Boite_mini_1a2.stl` | Version miniature 1:2 (test d'ajustement) |
| `Couvercle_1a1.stl` | Couvercle 1:1 (plaque + cerclage) |
| `Couvercle_mini_1a2.stl` | Couvercle miniature 1:2 |

## Cotes finales (échelle 1:1)

- Boîte : côté intérieur {COTE_INTERIEUR:.1f} mm, parois {PAROI:.1f} mm, fond {FOND:.1f} mm
- Dimensions extérieures boîte : {b['dim'][0]:.2f} x {b['dim'][1]:.2f} x {b['dim'][2]:.2f} mm
- Empreinte casque (à plat) : {LARGEUR_A_PLAT:.1f} x {HAUTEUR_TOTALE:.1f} mm, profondeur {geometrie(1.0)['prof_poche']:.2f} mm
  (épaisseur oreillettes {EPAISSEUR_OREILLETTES:.2f} mm + jeu {JEU:.1f} mm)
- Jeu autour du casque : {JEU:.1f} mm ; milieu sous l'arceau plein (pas de trou traversant)
- Poches à câbles : {COTE_POCKET_CABLE:.1f} mm carrées, chanfrein {CHANFREIN_CABLE:.1f} mm, profondeur {PROFONDEUR_POCKET_CABLE:.1f} mm
- Décroché doigt : rayon {RAYON_DECROCHE:.1f} mm au bas de chaque poche d'oreillette
- Couvercle : plaque {c['dim'][0]:.2f} x {c['dim'][1]:.2f} x {c['dim'][2]:.2f} mm, cerclage avec jeu {JEU_COUVERCLE:.1f} mm

## Volumes et faces (vérifiés : solides valides, watertight, volume > 0)

- Boîte 1:1 avec poches câbles : {b['volume']:.0f} mm3, {b['faces']} faces
- Boîte miniature 1:2 : {bm['volume']:.0f} mm3, {bm['faces']} faces
- Couvercle 1:1 : {c['volume']:.0f} mm3, {c['faces']} faces

## Conseils d'impression

- Matériau : PLA ou PETG
- Hauteur de couche : 0.2 mm
- Remplissage : 2-3 parois (shells), remplissage interne ~15-20 %
- Aucun support nécessaire
- Imprimer la boîte ouverte vers le haut, le couvercle à plat (jupe vers le haut ou à plat)
- La version miniature 1:2 sert d'abord à vérifier l'ajustement du casque
"""
    chemin = os.path.join(dossier, "README.md")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(lignes)
    print(f"  -> README : {chemin}")


# ============================================================
# PROGRAMME PRINCIPAL
# ============================================================

def main():
    os.makedirs(DOSSIER_STL, exist_ok=True)
    resultats = {}

    print("=" * 70)
    print("Boîte 1:1 AVEC poches à câbles")
    print("=" * 70)
    boite_pockets = construire_boite(1.0, avec_pockets_cables=True)
    resultats["Boite_1a1_avec_pockets_cables"] = verifier(boite_pockets, "Boite_1a1_avec_pockets_cables")
    verifier_empreinte(boite_pockets)
    exporter_stl(boite_pockets, os.path.join(DOSSIER_STL, "Boite_1a1_avec_pockets_cables.stl"))

    print("=" * 70)
    print("Boîte 1:1 SANS poches à câbles (CABLE_POCKETS = False)")
    print("=" * 70)
    boite_sans = construire_boite(1.0, avec_pockets_cables=False)
    resultats["Boite_1a1_sans_pockets_cables"] = verifier(boite_sans, "Boite_1a1_sans_pockets_cables")
    exporter_stl(boite_sans, os.path.join(DOSSIER_STL, "Boite_1a1_sans_pockets_cables.stl"))

    print("=" * 70)
    print(f"Boîte miniature 1:{int(1 / ECHELLE_MINI)} (échelle {ECHELLE_MINI})")
    print("=" * 70)
    boite_mini = construire_boite(ECHELLE_MINI, avec_pockets_cables=True)
    resultats["Boite_mini_1a2"] = verifier(boite_mini, "Boite_mini_1a2")
    exporter_stl(boite_mini, os.path.join(DOSSIER_STL, "Boite_mini_1a2.stl"))

    print("=" * 70)
    print("Couvercle 1:1")
    print("=" * 70)
    couv = construire_couvercle(1.0)
    resultats["Couvercle_1a1"] = verifier(couv, "Couvercle_1a1")
    exporter_stl(couv, os.path.join(DOSSIER_STL, "Couvercle_1a1.stl"))

    print("=" * 70)
    print(f"Couvercle miniature 1:{int(1 / ECHELLE_MINI)} (échelle {ECHELLE_MINI})")
    print("=" * 70)
    couv_mini = construire_couvercle(ECHELLE_MINI)
    resultats["Couvercle_mini_1a2"] = verifier(couv_mini, "Couvercle_mini_1a2")
    exporter_stl(couv_mini, os.path.join(DOSSIER_STL, "Couvercle_mini_1a2.stl"))

    print("=" * 70)
    print("Aperçus PNG (matplotlib)")
    print("=" * 70)
    apercu_png(boite_pockets.val(), "Apercu_boite_1a1_avec_pockets", DOSSIER_STL)
    apercu_png(couv.val(), "Apercu_couvercle_1a1", DOSSIER_STL)

    print("=" * 70)
    print("README.md")
    print("=" * 70)
    ecrire_readme(DOSSIER_STL, resultats)

    print("=" * 70)
    print("RÉCAPITULATIF")
    print("=" * 70)
    g = geometrie(1.0)
    print(f"Dimensions extérieures boîte 1:1 : {g['cote_ext']:.2f} x {g['cote_ext']:.2f} "
          f"x {g['h_ext']:.2f} mm")
    print(f"Profondeur d'empreinte casque     : {g['prof_poche']:.2f} mm "
          f"({EPAISSEUR_OREILLETTES} + {JEU} mm de jeu)")
    for r in resultats.values():
        print(f"  {r['nom']:<38} volume = {r['volume']:>12.1f} mm3   faces = {r['faces']}")
    print("Terminé. Fichiers dans ./" + DOSSIER_STL + "/")


if __name__ == "__main__":
    main()
