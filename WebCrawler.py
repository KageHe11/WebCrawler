import time #Funciones relacionadas con el tiempo, lo utilizamos para poner pausa entre solicitudes y no saturar 
from urllib.parse import urljoin, urlparse, urldefrag #Clave para el crawler urljoin sirve para convertir link relativos en absoultos, urlparse divide una url en partes, urldefrag quita la parte despues #
import requests #La libreria que hace http
from bs4 import BeautifulSoup #Un parser de HTML, sirve para leer HTML como estructura, no como texto crudo

def es_https(url: str) -> bool: #Esta funcion devuelve un booleano
    try:
        return urlparse(url).scheme.lower() == "https" #Conseguimos el protocolo (http, https, ftp, etc) y lower convierte todo a minusculas
    except Exception: 
        return False
    
def normalizar_url(url_base: str, href: str): #Recibie como parametros la url base actual y href que es lo que contiene el link que se va analizar
    if not href: #si <a> esta vacio quiere decir que href va a estar vacio por eso devolves none
        return None
    
    href = href.strip() #elimna espacios
    low = href.lower() #convierte todo a minusculas

    #ignoramos links de paginas web que no son normales
    if low.startswith(("mailto:","tel:","javascript:","data:")): #filtramos para que no sean link raros
        return None
    if low.startswith("#"): #filtramos para que no sea la misma pagina
        return None
    
    #convertimos relativo en abosluto
    absoluto = urljoin(url_base, href) #Arregla los links incopletos, se utiliza para saber a que link apunto.
    absoluto, _= urldefrag(absoluto) #quita la parte de la url que empiza con #, en realidad de vuelve una tupla de 2 con el contenido antes del # y despues pero con el ,_ ignoramos la segunda parte

    #validamos url completa
    p = urlparse(absoluto)
    if not p.scheme or not p.netloc:
        return None
    
    return absoluto 

def crawler(url_comienzo: str, max_visitas: int=30, delay_s: float=1.5, timeout_s: float=20.0):
    if not es_https(url_comienzo): #Controlamos la URL inicial
        raise ValueError("La url inicial es incorrecta") #Cortamos el programas en esta parte
    sesion = requests.session() #Creamos un objeto que representa la sesion para reutilzar conexiones y no tener que abrir una por cada solicitud GET.
    sesion.headers.update({"User-Agent":"SimpleCrawler"}) 
    lista = [url_comienzo] #Definimos una cola de url pendientes por visitar
    visitados = set() #Conjunto de URL ya visitadas

    while lista and len(visitados) < max_visitas: #Repite mientras haya algo en la cola y no supere el limite de paginas maximas
        url = lista.pop(0) #Sacamos la primer url de la lista 
        url,_ = urldefrag(url) #Sacamos alguna parte con #

        if not es_https(url): #Si la url no es HTTPS ignoramos
            continue
        if url in visitados: #Si ya la visitamos la ignoramos
            continue
         
        visitados.add(url) #Marcamos la url como visitada

        try:
            r = sesion.get(url, timeout=timeout_s, allow_redirects=True) #Intentamos hacer el request, enviamos la solicitud get y esperamos la respuesta
        except requests.exceptions as e:
            print("Request fallo:",e) #Controlamos fallos
            continue
        
        final_url = r.url #Esta es la url final despues de los redirects
        if not es_https(final_url): #Si el redirect termina en algo que no es HTTPS ignoramos
            continue
        if r.status_code != 200: #Validamos si no fue correcto
            continue
        
        ctype = r.headers.get("content-type","").lower() #Leemos el header para buscar si contiene "text/html"
        if "text/html" not in ctype: #Si no es HTML no lo parseamos
            continue
        
        soup = BeautifulSoup(r.text, "html.parser") #Convierte el HTML en estructura para buscar <a>
        title = soup.title.string.strip() if soup.title and soup.title.string else "" #Tomamos el <title> si existe solo para imprimi
        print(f"[{len(visitados)}/{max_visitas}] {final_url} | {title[:80]}")

        for a in soup.find_all("a", href=True): #Recorremos todas las etiquetas <a> que tengan href
            link = normalizar_url(final_url, a["href"]) #Normalizamos el link
            
            if not link: #Si normalizar devolvio none ingoramos
                continue
            if not es_https(link): #Si no es HTTPS ignoramos
                continue

            if link not in visitados: #Si aun no lo visitamos lo agregamos a la cola
                lista.append(link)

        time.sleep(delay_s)
    print("\nTerminado. visitadas:", len(visitados))
    return visitados
if __name__ == "__main__":
    START_URL = "https://en.wikipedia.org/wiki/Main_Page"
    crawler(START_URL, max_visitas=30, delay_s=1.5)        

