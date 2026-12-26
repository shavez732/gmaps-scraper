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

    try:
        with sync_playwright() as p:
            nav = p.chromium.launch(headless=True, args=["--lang=fr-FR"])
            ctx = nav.new_context(
                locale="fr-FR",
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            onglet = ctx.new_page()

            for i, (ville, cat) in enumerate(requetes):
                q = f"{cat} à {ville}"
                info.info(f"Recherche ({i + 1}/{len(requetes)}) : {q} | Extraits : {len(lignes_js)}")
                domaine = "https://www." + "google.com"
                url_rech = f"{domaine}/maps/search/{urllib.parse.quote(q)}"
                onglet.goto(url_rech, timeout=60000)

                try:
                    btn = onglet.locator("button:has-text('Tout accepter'), button:has-text('Accept all')").first
                    if btn.is_visible(timeout=2500):
                        btn.click()
                        time.sleep(2)
                except Exception:
                    pass

                try:
                    zone = onglet.locator('div[role="feed"]')
                    zone.wait_for(timeout=15000)
                    zone.hover()
                    prec, stagne = 0, 0
                    for _ in range(30):
                        onglet.mouse.wheel(0, 6000)
                        time.sleep(2)
                        items = onglet.locator('div[role="feed"] > div > div[jsaction]').all()
                        if len(items) >= limite:
                            break
                        if len(items) == prec:
                            stagne += 1
                            if stagne >= 2:
                                break
                        else:
                            stagne = 0
                        prec = len(items)

                    for el in onglet.locator('div[role="feed"] > div > div[jsaction]').all()[:limite]:
                        lien = el.locator("a").first.get_attribute("href") or ""
                        nom = (el.locator("a").first.get_attribute("aria-label") or "").strip().lower()
                        coords = re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", lien)
                        if nom and coords and nom not in vus:
                            vus.add(nom)
                            nom_propre = nom.replace('"', '\\"')
                            lignes_js.append(f'"{nom_propre}": {{ lat: {coords.group(1)}, lon: {coords.group(2)} }}, // {cat}')
                except Exception:
                    pass

                barre.progress((i + 1) / len(requetes))
            nav.close()

        info.empty()
        if lignes_js:
            bloc_final = "\n".join(lignes_js)
            st.success(f"{len(lignes_js)} lieux extraits avec coordonnées GPS !")
            st.code(bloc_final, language="javascript")
            st.download_button("📥 Télécharger pour JS", bloc_final, "lieux_gps.js", "text/plain")
        else:
            st.warning("Aucun lieu trouvé.")
    except Exception as err:
        st.error(f"Erreur : {err}")
