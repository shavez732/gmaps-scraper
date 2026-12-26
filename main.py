import time
import json
import streamlit as st
from playwright.sync_api import sync_playwright

st.set_page_config(page_title="Google Maps Scraper Pro", page_icon="🗺️")
st.title("🗺️ Scraper Google Maps Multi-Catégories & Zones")
st.write("Séparez vos villes/quartiers et vos catégories par des virgules pour extraire un maximum de lieux sans doublons.")

cities_input = st.text_area(
    "Villes ou quartiers (séparés par des virgules)",
    "Akwa Douala, Bonapriso Douala"
)
categories_input = st.text_area(
    "Catégories (séparées par des virgules)",
    "pharmacies, restaurants, banques, hôtels"
)
max_results = st.slider("Maximum de résultats par recherche (plafond Google Maps : 120)", 10, 120, 60)

if st.button("Lancer l'extraction maximale 🚀"):
    cities = [c.strip() for c in cities_input.split(",") if c.strip()]
    categories = [cat.strip() for cat in categories_input.split(",") if cat.strip()]

    if not cities or not categories:
        st.warning("Veuillez entrer au moins une ville/quartier et une catégorie.")
    else:
        queries = [(city, cat) for city in cities for cat in categories]
        total_queries = len(queries)
        all_results = []
        seen_urls = set()
        progress_bar = st.progress(0)
        status_text = st.empty()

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

                for idx, (city, category) in enumerate(queries):
                    search_query = f"{category} à {city}"
                    status_text.info(f"Recherche ({idx + 1}/{total_queries}) : **{search_query}** | Total extrait : {len(all_results)}")

                    search_box = page.locator("#searchboxinput")
                    search_box.fill("")
                    search_box.fill(search_query)
                    page.keyboard.press("Enter")
                    time.sleep(3)

                    try:
                        feed = page.locator('div[role="feed"]')
                        feed.wait_for(timeout=15000)
                        feed.hover()

                        previous_count = 0
                        stagnant_loops = 0
                        for _ in range(35):
                            page.mouse.wheel(0, 6000)
                            time.sleep(2)
                            items = page.locator('div[role="feed"] > div > div[jsaction]').all()
                            current_count = len(items)

                            if current_count >= max_results:
                                break
                            if current_count == previous_count:
                                stagnant_loops += 1
                                if stagnant_loops >= 2:
                                    break
                            else:
                                stagnant_loops = 0
                            previous_count = current_count

                        listings = page.locator('div[role="feed"] > div > div[jsaction]').all()
                        for item in listings[:max_results]:
                            try:
                                link_element = item.locator("a").first
                                url = link_element.get_attribute("href")
                                name = link_element.get_attribute("aria-label") or "Nom non disponible"
                                if url and url not in seen_urls:
                                    seen_urls.add(url)
                                    all_results.append({
                                        "zone": city,
                                        "categorie": category,
                                        "nom": name,
                                        "lien_gmaps": url
                                    })
                            except Exception:
                                continue

                        with open("sauvegarde_lieux.json", "w", encoding="utf-8") as f:
                            json.dump(all_results, f, ensure_ascii=False, indent=4)

                    except Exception:
                        st.warning(f"Aucun résultat ou délai dépassé pour : {search_query}")

                    progress_bar.progress((idx + 1) / total_queries)

                browser.close()

            status_text.empty()
            if all_results:
                st.success(f"Terminé ! {len(all_results)} lieux uniques extraits au total.")
                st.json(all_results)
                json_str = json.dumps(all_results, ensure_ascii=False, indent=4)
                st.download_button(
                    label="📥 Télécharger le fichier JSON complet",
                    data=json_str,
                    file_name="lieux_douala_complet.json",
                    mime="application/json"
                )
            else:
                st.warning("Aucun résultat trouvé.")
        except Exception as e:
            st.error(f"Une erreur est survenue : {e}")
