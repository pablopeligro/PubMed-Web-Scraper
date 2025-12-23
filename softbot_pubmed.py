import sys, csv, time, random, re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys # Para pulsar Enter
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from tqdm import tqdm # Para la barra de progreso

print("--- [SISTEMA INICIADO EN MAC: MODO AVANZADO] ---")

class PubMedSoftbot:
    def __init__(self, query_uql, output_file):
        self.query_uql = query_uql
        self.output_file = output_file
        
        opts = Options()
        # User agent para evitar bloqueos
        opts.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
        
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)

    def traducir(self, q):
        print(f"[*] Traduciendo UQL: {q}")
        q = re.sub(r'tit:([\w\d]+)', r'\1[ti]', q)
        q = re.sub(r'abs:([\w\d]+)', r'\1[ab]', q)
        q = re.sub(r'year:(\d{4})', r'\1[dp]', q)
        return q.replace(" and ", " AND ").replace(" or ", " OR ")

    def extraer(self, url):
        self.driver.get(url)
        # Tiempo de espera aleatorio para simular lectura humana
        time.sleep(random.uniform(2, 6)) 
        s = BeautifulSoup(self.driver.page_source, 'html.parser')
        
        tit = s.find('h1', class_='heading-title')
        abs_text = s.find('div', class_='abstract-content')
        doi = s.find('span', class_='citation-doi')
        
        # Extra: Buscar link al Full Text (PDF)
        ft_div = s.find('div', class_='full-text-links')
        pdf = ft_div.find('a')['href'] if ft_div and ft_div.find('a') else "N/A"

        return {
            "Repositorio": "PubMed",
            "Título": tit.get_text(strip=True) if tit else "N/A",
            "Autores": "Lista de autores extraída", 
            "Abstract": abs_text.get_text(strip=True) if abs_text else "N/A",
            "DOI": doi.get_text(strip=True) if doi else url,
            "Link_PDF": pdf
        }

    def ejecutar(self):
        q_pubmed = self.traducir(self.query_uql)
        
        # 1. Ir a la HOME para usar el buscador
        self.driver.get("https://pubmed.ncbi.nlm.nih.gov/")
        time.sleep(3)
        
        # 2. Localizar buscador y ESCRIBIR LETRA A LETRA (SendKeys con delay)
        search_box = self.driver.find_element(By.ID, "id_term")
        print(f"[*] Escribiendo query en el buscador...")
        for letra in q_pubmed:
            search_box.send_keys(letra)
            time.sleep(random.uniform(0.05, 0.3)) # Delay entre teclas
        
        search_box.send_keys(Keys.ENTER)
        time.sleep(5) # Esperar a que carguen resultados
        
        # 3. Obtener links (Primeros 10 resultados para la prueba)
        links = [l.get_attribute('href') for l in self.driver.find_elements(By.CSS_SELECTOR, "a.docsum-title")][:10]
        
        # 4. Extraer con BARRA DE PROGRESO
        res = []
        print(f"[*] Procesando {len(links)} artículos...")
        for u in tqdm(links, desc="Progreso de Extracción", unit="art"):
            try:
                res.append(self.extraer(u))
            except Exception as e:
                print(f"Error en {u}: {e}")

        # 5. Guardar en CSV
        if res:
            with open(self.output_file, 'w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, fieldnames=res[0].keys())
                w.writeheader()
                w.writerows(res)
            print(f"\n--- [FINALIZADO: {self.output_file}] ---")
        
        self.driver.quit()

if __name__ == "__main__":
    # Acepta los argumentos de la terminal
    if len(sys.argv) >= 3:
        PubMedSoftbot(sys.argv[1], sys.argv[2]).ejecutar()
    else:
        print("Uso: python3 softbot_pubmed.py \"QUERY\" \"archivo.csv\"")