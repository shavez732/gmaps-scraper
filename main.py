import re
import time
import urllib.parse
import streamlit as st
from playwright.sync_api import sync_playwright

st.set_page_config(page_title="Extracteur GPS & JS", page_icon="📍")
st.title("📍 Extracteur Google Maps -> Format JS")

villes_txt = st.text_area("Villes ou quartiers (séparés par des virgules)", "Yaoundé")
cats_txt = st.text_area(
    "Catégories (séparées par des virgules)",
    "ministère, mairie, préfecture, sous préfecture, commissariat, gendarmerie, tribunal, ambassade, consulat, centre des impôts, cnps, camwater, eneo, camtel, poste"
)
limite = st.slider("Limite par recherche", 10, 120, 60)

if st.button("Lancer l'extraction GPS 🚀"):
    villes = [v.strip() for v in villes_txt.split(",") if v.strip()]
    cats = [c.strip() for c in cats_txt.split(",") if c.strip()]
    requetes = [(v, c) for v in villes for c in cats]
    lignes_js = []
    vus = set()
    barre = st.progress(0)
    info = st.empty()
    debug_box = st.empty()

    try:
        with sync_playwright() as p:
            nav = p.chromium.launch(headless=True, args=["--lang=fr-FR"])
            ctx = nav.new_context(
                locale="fr-FR",
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
            )
            onglet = ctx.new_page()

            for i, (ville, cat) in enumerate(requetes):
                q = f"{cat} {ville}"
                info.info(f"Recherche ({i + 1}/{len(requetes)}) : {q} | Extraits : {len(lignes_js)}")
                domaine = "https://www." + "google.com"
                url_rech = f"{domaine}/maps/search/{urllib.parse.quote(q)}"
                onglet.goto(url_rech, timeout=60000)
                time.sleep(3)

                for texte_btn in ["Tout accepter", "Accept all", "J'accepte", "I agree"]:
                    try:
                        btn = onglet.locator(f"button:has-text('{texte_btn}')").first
                        if btn.is_visible(timeout=1500):
                            btn.click()
                            time.sleep(3)
                            break
                    except Exception:
                        pass

                zone = onglet.locator('div[role="feed"]')
                if zone.count() > 0:
                    try:
                        zone.hover()
                        prec, stagne = 0, 0
                        for _ in range(25):
                            onglet.mouse.wheel(0, 6000)
                            time.sleep(1.5)
                            liens = onglet.locator('a[href*="/maps/place/"]').all()
                            if len(liens) >= limite:
                                break
                            if len(liens) == prec:
                                stagne += 1
                                if stagne >= 2:
                                    break
                            else:
                                stagne = 0
                            prec = len(liens)
                    except Exception:
                        pass

                liens_places = onglet.locator('a[href*="/maps/place/"]').all()
                if liens_places:
                    for a in liens_places[:limite]:
                        lien = a.get_attribute("href") or ""
                        nom = (a.get_attribute("aria-label") or a.inner_text() or "").strip().lower()
                        coords = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", lien) or re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", lien)
                        if nom and coords and nom not in vus:
                            vus.add(nom)
                            nom_propre = nom.replace('"', '\\"').splitlines()[0]
                            lignes_js.append(f'"{nom_propre}": {{ lat: {coords.group(1)}, lon: {coords.group(2)} }}, // {cat}')
                else:
                    url_actuelle = onglet.url
                    coords_url = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", url_actuelle) or re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", url_actuelle)
                    titre_h1 = onglet.locator("h1").first.inner_text().strip().lower() if onglet.locator("h1").count() > 0 else ""
                    if titre_h1 and coords_url and titre_h1 not in vus and "google" not in titre_h1:
                        vus.add(titre_h1)
                        nom_propre = titre_h1.replace('"', '\\"')
                        lignes_js.append(f'"{nom_propre}": {{ lat: {coords_url.group(1)}, lon: {coords_url.group(2)} }}, // {cat}')
                    else:
                        debug_box.caption(f"Dernier statut ({q}) : titre='{onglet.title()}'")

                barre.progress((i + 1) / len(requetes))
            nav.close()

        info.empty()
        debug_box.empty()
        if lignes_js:
            bloc_final = "\n".join(lignes_js)
            st.success(f"{len(lignes_js)} lieux extraits avec coordonnées GPS !")
            st.code(bloc_final, language="javascript")
            st.download_button("📥 Télécharger pour JS", bloc_final, "lieux_gps.js", "text/plain")
        else:
            st.warning("Aucun lieu trouvé. Vérifiez si Google bloque les requêtes depuis ce serveur.")
    except Exception as err:
        st.error(f"Erreur : {err}")
