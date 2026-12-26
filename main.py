import time
import json
from playwright.sync_api import sync_playwright

def scrape_google_maps(category, city, max_results=20):
    search_query = f"{category} à {city}"
    print(f"[*] Recherche en cours pour : {search_query}...")

    with sync_playwright() as p:
        # Lancement du navigateur en mode headless (sans interface graphique pour plus de fluidité)
        browser = p.chromium.launch(headless=True, args=["--lang=fr-FR"])
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # Accès à Google Maps
        page.goto("https://www.google.com/maps", timeout=60000)

        # Gestion des cookies si le bandeau apparaît
        try:
            accept_button = page.locator("button:has-text('Tout accepter')")
            if accept_button.is_visible(timeout=3000):
                accept_button.click()
        except:
            pass

        # Saisie de la requête
        search_box = page.locator("#searchboxinput")
        search_box.fill(search_query)
        page.keyboard.press("Enter")

        print("[*] Chargement des résultats...")
        try:
            page.wait_for_selector('div[role="feed"]', timeout=10000)
        except:
            print("[!] Aucun panneau de résultats trouvé ou blocage détecté.")
            browser.close()
            return []

        # Défilement (Infinite Scroll) pour charger plus de résultats
        previous_count = 0
        for _ in range(10): # Ajustez le nombre de boucles pour charger plus de données
            page.mouse.wheel(0, 5000)
            time.sleep(2)
            items = page.locator('div[role="feed"] > div > div[jsaction]').all()
            if len(items) >= max_results:
                break
            if len(items) == previous_count:
                print("[*] Fin de la liste atteinte.")
                break
            previous_count = len(items)

        # Extraction des données
        listings = page.locator('div[role="feed"] > div > div[jsaction]').all()
        results = []

        print(f"[*] Extraction de {min(len(listings), max_results)} fiches...")

        for item in listings[:max_results]:
            try:
                link_element = item.locator("a").first
                url = link_element.get_attribute("href")
                name = link_element.get_attribute("aria-label")

                if not name:
                    name = "Nom non disponible"

                results.append({
                    "nom": name,
                    "lien_gmaps": url
                })
            except Exception:
                continue

        browser.close()
        return results

if __name__ == "__main__":
    # Paramètres modifiables selon vos besoins
    CATEGORIE = "pharmacies"
    VILLE = "Marseille"

    data = scrape_google_maps(CATEGORIE, VILLE, max_results=20)

    # Sauvegarde des résultats dans un fichier JSON
    output_file = "resultats.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    print(f"\n[Succès] {len(data)} éléments sauvegardés dans '{output_file}'.")
