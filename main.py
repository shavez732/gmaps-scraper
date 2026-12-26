import time
import json
import streamlit as st
from playwright.sync_api import sync_playwright

st.set_page_config(page_title="Google Maps Scraper", page_icon="🗺️")
st.title("🗺️ Scraper Google Maps Interactif")
st.write("Entrez vos critères ci-dessous pour lancer la recherche.")

city = st.text_input("Ville", "Douala")
category = st.text_input("Catégorie (ex: pharmacies, boulangeries...)", "pharmacies")
max_results = st.slider("Nombre maximum de résultats", 5, 50, 10)

if st.button("Lancer la recherche 🚀"):
    search_query = f"{category} à {city}"
    with st.spinner(f"Recherche en cours pour : {search_query}... Veuillez patienter."):
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=["--lang=fr-FR"])
                context = browser.new_context(
                    locale="fr-FR",
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                page = context.new_page()
                            page.goto("https://www.google.com/maps", timeout=60000)

                

                try:
                    accept_button = page.locator("button:has-text('Tout accepter')")
                    if accept_button.is_visible(timeout=3000):
                        accept_button.click()
                except Exception:
                    pass

                search_box = page.locator("#searchboxinput")
                search_box.fill(search_query)
                page.keyboard.press("Enter")

                feed = page.locator('div[role="feed"]')
                feed.wait_for(timeout=15000)
                feed.hover()

                previous_count = 0
                for _ in range(12):
                    page.mouse.wheel(0, 5000)
                    time.sleep(2)
                    items = page.locator('div[role="feed"] > div > div[jsaction]').all()
                    if len(items) >= max_results or len(items) == previous_count:
                        break
                    previous_count = len(items)

                listings = page.locator('div[role="feed"] > div > div[jsaction]').all()
                results = []

                for item in listings[:max_results]:
                    try:
                        link_element = item.locator("a").first
                        url = link_element.get_attribute("href")
                        name = link_element.get_attribute("aria-label") or "Nom non disponible"
                        results.append({"nom": name, "lien_gmaps": url})
                    except Exception:
                        continue

                browser.close()

                if results:
                    st.success(f"Succès ! {len(results)} éléments trouvés.")
                    st.json(results)
                    json_str = json.dumps(results, ensure_ascii=False, indent=4)
                    st.download_button(
                        label="📥 Télécharger le fichier JSON",
                        data=json_str,
                        file_name="resultats.json",
                        mime="application/json"
                    )
                else:
                    st.warning("Aucun résultat trouvé.")
        except Exception as e:
            st.error(f"Une erreur est survenue : {e}")
