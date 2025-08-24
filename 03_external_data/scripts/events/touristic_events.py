#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Scraper de eventos turísticos (fiestas) en España desde Wikipedia,
exportando una LISTA PLANA de eventos con este esquema:

{
  "name": "<Wikipedia title>",
  "province": "<INE code 2 digits or None>",
  "dates": { "months": ["March", "September", ...] },
  "description": "<first paragraph>",
  "categories": ["...", "..."]
}

Robustez:
- User-Agent identificable (requerido por Wikimedia).
- Retries con backoff para 429/5xx y respeto de Retry-After.
- maxlag en API MediaWiki y pausas entre peticiones.
- Evita SPARQL (usa Wikidata Special:EntityData para P580/P582).
"""

import json
import logging
import re
import unicodedata
from time import sleep
from urllib.parse import quote
from datetime import date

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from tqdm import tqdm

# ---------- Config ----------
WIKI_API_URL   = "https://es.wikipedia.org/w/api.php"
BASE_WIKI_URL  = "https://es.wikipedia.org/wiki/"
WIKIDATA_API   = "https://www.wikidata.org/wiki/Special:EntityData/{}.json"

HTTP_TIMEOUT   = 15
SLEEP_BETWEEN  = 0.15   # pequeña pausa entre requests
MAXLAG_SECONDS = 5      # sugerido por Wikimedia

USER_AGENT = (
    "TouristicEventsScraper/1.3 (+https://example.com; contact: YOUR_EMAIL@example.com)"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

# ---------- Session con retries y UA ----------
def build_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/json"
    })
    retry = Retry(
        total=6,
        connect=3,
        read=3,
        backoff_factor=1.2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s

session = build_session()

# ---------- Utilidades de provincias ----------
def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()

PROVINCE_CODES = {
    _norm("Álava"): "01", _norm("Araba"): "01",
    _norm("Albacete"): "02",
    _norm("Alicante"): "03", _norm("Alacant"): "03",
    _norm("Almería"): "04", _norm("Almeria"): "04",
    _norm("Ávila"): "05", _norm("Avila"): "05",
    _norm("Badajoz"): "06",
    _norm("Illes Balears"): "07", _norm("Islas Baleares"): "07", _norm("Baleares"): "07",
    _norm("Barcelona"): "08",
    _norm("Burgos"): "09",
    _norm("Cáceres"): "10", _norm("Caceres"): "10",
    _norm("Cádiz"): "11", _norm("Cadiz"): "11",
    _norm("Castellón"): "12", _norm("Castello"): "12", _norm("Castellon"): "12",
    _norm("Ciudad Real"): "13",
    _norm("Córdoba"): "14", _norm("Cordoba"): "14",
    _norm("A Coruña"): "15", _norm("La Coruña"): "15", _norm("Coruna"): "15",
    _norm("Cuenca"): "16",
    _norm("Girona"): "17", _norm("Gerona"): "17",
    _norm("Granada"): "18",
    _norm("Guadalajara"): "19",
    _norm("Gipuzkoa"): "20", _norm("Guipúzcoa"): "20", _norm("Guipuzcoa"): "20",
    _norm("Huelva"): "21",
    _norm("Huesca"): "22",
    _norm("Jaén"): "23", _norm("Jaen"): "23",
    _norm("León"): "24", _norm("Leon"): "24",
    _norm("Lleida"): "25", _norm("Lérida"): "25", _norm("Lerida"): "25",
    _norm("La Rioja"): "26", _norm("Rioja"): "26",
    _norm("Lugo"): "27",
    _norm("Madrid"): "28",
    _norm("Málaga"): "29", _norm("Malaga"): "29",
    _norm("Murcia"): "30",
    _norm("Navarra"): "31", _norm("Nafarroa"): "31",
    _norm("Ourense"): "32", _norm("Orense"): "32",
    _norm("Asturias"): "33", _norm("Principado de Asturias"): "33",
    _norm("Palencia"): "34",
    _norm("Las Palmas"): "35",
    _norm("Pontevedra"): "36",
    _norm("Salamanca"): "37",
    _norm("Santa Cruz de Tenerife"): "38",
    _norm("Cantabria"): "39",
    _norm("Segovia"): "40",
    _norm("Sevilla"): "41",
    _norm("Soria"): "42",
    _norm("Tarragona"): "43",
    _norm("Teruel"): "44",
    _norm("Toledo"): "45",
    _norm("Valencia"): "46", _norm("València"): "46",
    _norm("Valladolid"): "47",
    _norm("Bizkaia"): "48", _norm("Vizcaya"): "48",
    _norm("Zamora"): "49",
    _norm("Zaragoza"): "50",
    _norm("Ceuta"): "51",
    _norm("Melilla"): "52",
}

def province_code_from_name(name: str) -> str | None:
    return PROVINCE_CODES.get(_norm(name))

def canonicalize_province_name(name: str) -> str:
    """
    Limpia artículos y prefijos administrativos típicos para mapear al nombre
    de provincia estándar (el que tenemos en PROVINCE_CODES).
    """
    s = name.strip()
    # quitar artículos iniciales
    s = re.sub(r"^(la|las|el|los)\s+", "", s, flags=re.IGNORECASE)
    # quitar prefijos administrativos
    s = re.sub(r"^(comunidad\s+aut[oó]noma\s+de)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^(comunidad\s+foral\s+de)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^(comunidad\s+de)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^(regi[oó]n\s+de)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^(provincia\s+de)\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^(principado\s+de)\s+", "", s, flags=re.IGNORECASE)
    # limpiar paréntesis/puntos
    s = re.sub(r"\s+\(.+\)$", "", s).strip()
    s = s.rstrip(" .").strip()
    return s

def parse_province_from_category_title(cat_title: str) -> str | None:
    """Extrae el nombre de la provincia a partir del título de categoría."""
    title = re.sub(r"^Categoría:\s*", "", cat_title, flags=re.IGNORECASE).strip()
    patterns = [
        r"^Fiestas\s+de\s+la\s+provincia\s+de\s+(?P<name>.+)$",
        r"^Fiestas\s+de\s+España\s+por\s+provincia\s+de\s+(?P<name>.+)$",
        r"^Fiestas\s+de\s+(?P<name>.+)$",
    ]
    for pat in patterns:
        m = re.match(pat, title, flags=re.IGNORECASE)
        if m:
            raw = m.group("name").strip()
            return canonicalize_province_name(raw)
    return None

# ---------- Meses ----------
SPANISH_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
EN_MONTHS = {
    1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June",
    7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December",
}
MONTHS_REGEX = re.compile(r"\b(" + "|".join(SPANISH_MONTHS.keys()) + r")\b", re.IGNORECASE)

def months_from_text(text: str) -> list[int]:
    if not text:
        return []
    found = []
    for m in MONTHS_REGEX.finditer(text.lower()):
        num = SPANISH_MONTHS.get(m.group(1).lower())
        if num and num not in found:
            found.append(num)
    return found

def months_from_dates(start_iso: str | None, end_iso: str | None) -> list[int]:
    if not start_iso and not end_iso:
        return []
    try:
        if start_iso and not end_iso:
            return [int(start_iso.split("-")[1])]
        if start_iso and end_iso:
            d1 = date(*map(int, start_iso.split("-")))
            d2 = date(*map(int, end_iso.split("-")))
            if d2 < d1:
                d1, d2 = d2, d1
            months = []
            y, m = d1.year, d1.month
            while (y < d2.year) or (y == d2.year and m <= d2.month):
                if m not in months:
                    months.append(m)
                m += 1
                if m == 13:
                    m = 1; y += 1
            return months
    except Exception:
        pass
    return []

def to_en_months(month_nums: list[int]) -> list[str]:
    return [EN_MONTHS[m] for m in month_nums if m in EN_MONTHS]

# ---------- Helpers HTTP ----------
def get_json(url: str, params: dict | None = None) -> dict:
    """GET con manejo de 429/maxlag y pausas."""
    if params is None:
        params = {}
    params = {**params, "maxlag": MAXLAG_SECONDS}
    while True:
        resp = session.get(url, params=params, timeout=HTTP_TIMEOUT)
        if resp.status_code in (429, 503):
            retry_after = resp.headers.get("Retry-After")
            wait = float(retry_after) if retry_after else 5.0
            logging.warning(f"{resp.status_code} received. Sleeping {wait}s (Retry-After). URL={resp.url}")
            sleep(wait)
            continue
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict) and "error" in data and data["error"].get("code") == "maxlag":
            wait = 5.0
            logging.warning(f"API maxlag: sleeping {wait}s")
            sleep(wait)
            continue
        sleep(SLEEP_BETWEEN)
        return data

# ---------- Wikipedia API ----------
def get_category_members(cat_title: str, cmtype="subcat", limit=500, retries=3) -> list[str]:
    members = []
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "list": "categorymembers", "cmtitle": cat_title,
        "cmtype": cmtype, "cmlimit": limit,
    }
    for attempt in range(1, retries+1):
        try:
            data = get_json(WIKI_API_URL, params)
            members.extend(m["title"] for m in data["query"]["categorymembers"])
            while "continue" in data:
                params.update(data["continue"])
                data = get_json(WIKI_API_URL, params)
                members.extend(m["title"] for m in data["query"]["categorymembers"])
            return members
        except Exception as e:
            logging.warning(f"[{attempt}/{retries}] get_category_members('{cat_title}') -> {e}")
            sleep(2 * attempt)
    logging.error(f"No se pudieron obtener miembros para '{cat_title}'")
    return []

def fetch_wikidata_qids(page_titles: list[str]) -> dict[str, str]:
    """Devuelve { title: QID } usando prop=pageprops (hasta 50 títulos por request)."""
    qids = {}
    for i in range(0, len(page_titles), 50):
        batch = page_titles[i:i+50]
        params = {
            "action": "query", "format": "json", "formatversion": "2",
            "titles": "|".join(batch),
            "prop": "pageprops", "ppprop": "wikibase_item"
        }
        try:
            data = get_json(WIKI_API_URL, params)
            for p in data.get("query", {}).get("pages", []):
                title = p.get("title")
                qid = p.get("pageprops", {}).get("wikibase_item")
                if title and qid:
                    qids[title] = qid
        except Exception as e:
            logging.warning(f"Error batch QIDs [{i}:{i+50}]: {e}")
    return qids

def fetch_dates_via_wikidata_api(qid_map: dict[str, str]) -> dict[str, tuple[str|None, str|None]]:
    """Devuelve { title: (start_iso, end_iso) } leyendo P580/P582 de EntityData."""
    results = {title: (None, None) for title in qid_map}
    for title, qid in qid_map.items():
        try:
            url = WIKIDATA_API.format(qid)
            data = get_json(url)
            claims = data["entities"][qid].get("claims", {})
            start_iso = end_iso = None
            if "P580" in claims and claims["P580"]:
                t = claims["P580"][0]["mainsnak"]["datavalue"]["value"]["time"]
                start_iso = t.lstrip("+").split("T")[0]
            if "P582" in claims and claims["P582"]:
                t2 = claims["P582"][0]["mainsnak"]["datavalue"]["value"]["time"]
                end_iso = t2.lstrip("+").split("T")[0]
            results[title] = (start_iso, end_iso)
        except Exception as e:
            logging.warning(f"Wikidata API error for {qid} ({title}): {e}")
    return results

def parse_event_page(title: str) -> tuple[str|None, str|None, list[str]]:
    """Devuelve (infobox_date_text, description, categories) para la página."""
    try:
        url = BASE_WIKI_URL + quote(title.replace(" ", "_"))
        resp = session.get(url, timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})
        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After")
            wait = float(retry_after) if retry_after else 5.0
            logging.warning(f"429 on page HTML. Sleeping {wait}s. URL={url}")
            sleep(wait)
            resp = session.get(url, timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Fecha (texto) en infobox
        infobox_date_text = None
        infobox = soup.find("table", class_="infobox")
        if infobox:
            for row in infobox.find_all("tr"):
                th = row.find("th"); td = row.find("td")
                if th and td and "fecha" in th.get_text(strip=True).lower():
                    infobox_date_text = td.get_text(" ", strip=True)
                    break

        # Descripción
        description = None
        for p in soup.select("div.mw-parser-output > p"):
            txt = p.get_text(strip=True)
            if txt:
                description = txt
                break

        # Categorías
        categories = []
        catdiv = soup.find("div", id="mw-normal-catlinks")
        if catdiv:
            categories = [a.get_text(strip=True) for a in catdiv.select("ul > li > a")]

        sleep(SLEEP_BETWEEN)
        return infobox_date_text, description, categories
    except Exception as e:
        logging.error(f"parse_event_page('{title}') -> {e}")
        return None, None, []

# ---------- Main ----------
def scrape_events_flat():
    root_cat = "Categoría:Fiestas de España por provincia"
    province_cats = get_category_members(root_cat, cmtype="subcat")
    events_out = []

    for prov_cat in tqdm(province_cats, desc="Provinces"):
        province_name = parse_province_from_category_title(prov_cat) or prov_cat
        province_code = province_code_from_name(province_name)
        logging.info(f"Province: {province_name} (code={province_code})")

        titles = get_category_members(prov_cat, cmtype="page")
        qid_map = fetch_wikidata_qids(titles)
        wd_dates = fetch_dates_via_wikidata_api(qid_map)

        for title in tqdm(titles, desc=f"  Events in {province_name}", leave=False):
            infobox_date_text, description, categories = parse_event_page(title)

            # 1) meses por texto
            months_nums = months_from_text(infobox_date_text or "")
            if not months_nums:
                months_nums = months_from_text(description or "")

            # 2) si vacío, derivar de P580/P582 (rango)
            if not months_nums:
                start_iso, end_iso = wd_dates.get(title, (None, None))
                months_nums = months_from_dates(start_iso, end_iso)

            # deduplicar preservando orden
            seen, dedup = set(), []
            for m in months_nums:
                if 1 <= m <= 12 and m not in seen:
                    dedup.append(m); seen.add(m)

            events_out.append({
                "name": title,
                "province": province_code,
                "dates": {"months": to_en_months(dedup)},
                "description": description,
                "categories": categories
            })

    with open("touristic_events_spain.json", "w", encoding="utf-8") as f:
        json.dump(events_out, f, ensure_ascii=False, indent=2)

    logging.info(f"Saved {len(events_out)} events to 'touristic_events_spain.json'.")

if __name__ == "__main__":
    scrape_events_flat()
