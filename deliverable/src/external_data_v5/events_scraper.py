#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TUI Agent V5 - Spanish Touristic Events Scraper
===============================================

Scraper de eventos turísticos (fiestas) en España desde Wikipedia,
adaptado para TUI Agent V5 con integración MongoDB.

Migration from: ai-recommender/03_external_data/scripts/events/touristic_events.py
Enhancements: 
- MongoDB integration for TUI Agent V5
- Error handling improvements
- Logging standardization  
- API endpoint preparation

Schema de eventos:
{
  "name": "<Wikipedia title>",
  "province_code": "<INE code 2 digits or None>", 
  "province_name": "<Province name>",
  "dates": { "months": ["March", "September", ...] },
  "description": "<first paragraph>",
  "categories": ["...", "..."],
  "source": "wikipedia",
  "scraped_at": "<ISO timestamp>",
  "tui_agent_version": "5.4.0"
}
"""

import json
import logging
import re
import unicodedata
from time import sleep
from urllib.parse import quote
from datetime import date, datetime
from typing import Optional, List, Dict, Tuple, Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from tqdm import tqdm

# ---------- Config ----------
WIKI_API_URL = "https://es.wikipedia.org/w/api.php"
BASE_WIKI_URL = "https://es.wikipedia.org/wiki/"
WIKIDATA_API = "https://www.wikidata.org/wiki/Special:EntityData/{}.json"

HTTP_TIMEOUT = 15
SLEEP_BETWEEN = 0.15
MAXLAG_SECONDS = 5

USER_AGENT = (
    "TUI_Agent_V5_EventsScraper/5.4.0 (+https://github.com/tui-agent; contact: tui-agent@example.com)"
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# ---------- Province Mapping (52 territories) ----------
def _norm(s: str) -> str:
    """Normalize string for province matching."""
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

# Create reverse mapping for province names
PROVINCE_NAMES = {
    "01": "Álava", "02": "Albacete", "03": "Alicante", "04": "Almería", "05": "Ávila",
    "06": "Badajoz", "07": "Illes Balears", "08": "Barcelona", "09": "Burgos", "10": "Cáceres",
    "11": "Cádiz", "12": "Castellón", "13": "Ciudad Real", "14": "Córdoba", "15": "A Coruña",
    "16": "Cuenca", "17": "Girona", "18": "Granada", "19": "Guadalajara", "20": "Gipuzkoa",
    "21": "Huelva", "22": "Huesca", "23": "Jaén", "24": "León", "25": "Lleida",
    "26": "La Rioja", "27": "Lugo", "28": "Madrid", "29": "Málaga", "30": "Murcia",
    "31": "Navarra", "32": "Ourense", "33": "Asturias", "34": "Palencia", "35": "Las Palmas",
    "36": "Pontevedra", "37": "Salamanca", "38": "Santa Cruz de Tenerife", "39": "Cantabria", "40": "Segovia",
    "41": "Sevilla", "42": "Soria", "43": "Tarragona", "44": "Teruel", "45": "Toledo",
    "46": "Valencia", "47": "Valladolid", "48": "Bizkaia", "49": "Zamora", "50": "Zaragoza",
    "51": "Ceuta", "52": "Melilla"
}

def province_code_from_name(name: str) -> Optional[str]:
    """Get province code from province name."""
    return PROVINCE_CODES.get(_norm(name))

def province_name_from_code(code: str) -> Optional[str]:
    """Get province name from province code."""
    return PROVINCE_NAMES.get(code)

def canonicalize_province_name(name: str) -> str:
    """Clean province name from administrative prefixes."""
    s = name.strip()
    # Remove articles
    s = re.sub(r"^(la|las|el|los)\s+", "", s, flags=re.IGNORECASE)
    # Remove administrative prefixes
    patterns = [
        r"^(comunidad\s+aut[oó]noma\s+de)\s+",
        r"^(comunidad\s+foral\s+de)\s+",
        r"^(comunidad\s+de)\s+",
        r"^(regi[oó]n\s+de)\s+",
        r"^(provincia\s+de)\s+",
        r"^(principado\s+de)\s+"
    ]
    for pattern in patterns:
        s = re.sub(pattern, "", s, flags=re.IGNORECASE)
    # Clean parentheses/dots
    s = re.sub(r"\s+\(.+\)$", "", s).strip()
    return s.rstrip(" .").strip()

def parse_province_from_category_title(cat_title: str) -> Optional[str]:
    """Extract province name from category title."""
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

# ---------- Month Processing ----------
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

def months_from_text(text: str) -> List[int]:
    """Extract month numbers from Spanish text."""
    if not text:
        return []
    found = []
    for m in MONTHS_REGEX.finditer(text.lower()):
        num = SPANISH_MONTHS.get(m.group(1).lower())
        if num and num not in found:
            found.append(num)
    return found

def months_from_dates(start_iso: Optional[str], end_iso: Optional[str]) -> List[int]:
    """Extract month numbers from ISO date range."""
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
    except Exception as e:
        logger.warning(f"Error parsing dates {start_iso}-{end_iso}: {e}")
    return []

def to_en_months(month_nums: List[int]) -> List[str]:
    """Convert month numbers to English month names."""
    return [EN_MONTHS[m] for m in month_nums if m in EN_MONTHS]

# ---------- HTTP Session ----------
def build_session() -> requests.Session:
    """Build HTTP session with retries and proper headers."""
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

def get_json(url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    """GET request with maxlag and rate limit handling."""
    if params is None:
        params = {}
    params = {**params, "maxlag": MAXLAG_SECONDS}
    
    while True:
        try:
            resp = session.get(url, params=params, timeout=HTTP_TIMEOUT)
            if resp.status_code in (429, 503):
                retry_after = resp.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else 5.0
                logger.warning(f"{resp.status_code} received. Sleeping {wait}s")
                sleep(wait)
                continue
            resp.raise_for_status()
            data = resp.json()
            if isinstance(data, dict) and "error" in data and data["error"].get("code") == "maxlag":
                logger.warning("API maxlag: sleeping 5s")
                sleep(5.0)
                continue
            sleep(SLEEP_BETWEEN)
            return data
        except Exception as e:
            logger.error(f"Error in get_json({url}): {e}")
            raise

# ---------- Wikipedia API Functions ----------
def get_category_members(cat_title: str, cmtype: str = "subcat", limit: int = 500, retries: int = 3) -> List[str]:
    """Get members of a Wikipedia category."""
    members = []
    params = {
        "action": "query", "format": "json", "formatversion": "2",
        "list": "categorymembers", "cmtitle": cat_title,
        "cmtype": cmtype, "cmlimit": limit,
    }
    
    for attempt in range(1, retries + 1):
        try:
            data = get_json(WIKI_API_URL, params)
            members.extend(m["title"] for m in data["query"]["categorymembers"])
            while "continue" in data:
                params.update(data["continue"])
                data = get_json(WIKI_API_URL, params)
                members.extend(m["title"] for m in data["query"]["categorymembers"])
            return members
        except Exception as e:
            logger.warning(f"[{attempt}/{retries}] get_category_members('{cat_title}') -> {e}")
            sleep(2 * attempt)
    
    logger.error(f"Failed to get members for '{cat_title}'")
    return []

def fetch_wikidata_qids(page_titles: List[str]) -> Dict[str, str]:
    """Fetch Wikidata QIDs for Wikipedia pages (batches of 50)."""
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
            logger.warning(f"Error batch QIDs [{i}:{i+50}]: {e}")
    return qids

def fetch_dates_via_wikidata_api(qid_map: Dict[str, str]) -> Dict[str, Tuple[Optional[str], Optional[str]]]:
    """Fetch P580/P582 dates from Wikidata EntityData API."""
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
            logger.warning(f"Wikidata API error for {qid} ({title}): {e}")
    return results

def parse_event_page(title: str) -> Tuple[Optional[str], Optional[str], List[str]]:
    """Parse event page to extract date text, description, and categories."""
    try:
        url = BASE_WIKI_URL + quote(title.replace(" ", "_"))
        resp = session.get(url, timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})
        
        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After")
            wait = float(retry_after) if retry_after else 5.0
            logger.warning(f"429 on page HTML. Sleeping {wait}s")
            sleep(wait)
            resp = session.get(url, timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})
        
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Extract date from infobox
        infobox_date_text = None
        infobox = soup.find("table", class_="infobox")
        if infobox:
            for row in infobox.find_all("tr"):
                th = row.find("th")
                td = row.find("td")
                if th and td and "fecha" in th.get_text(strip=True).lower():
                    infobox_date_text = td.get_text(" ", strip=True)
                    break

        # Extract description
        description = None
        for p in soup.select("div.mw-parser-output > p"):
            txt = p.get_text(strip=True)
            if txt:
                description = txt
                break

        # Extract categories
        categories = []
        catdiv = soup.find("div", id="mw-normal-catlinks")
        if catdiv:
            categories = [a.get_text(strip=True) for a in catdiv.select("ul > li > a")]

        sleep(SLEEP_BETWEEN)
        return infobox_date_text, description, categories
        
    except Exception as e:
        logger.error(f"parse_event_page('{title}') -> {e}")
        return None, None, []

# ---------- Main Scraping Function ----------
def scrape_spanish_events(output_file: str = "touristic_events_spain.json") -> List[Dict[str, Any]]:
    """
    Scrape Spanish touristic events from Wikipedia.
    
    Returns:
        List of event dictionaries with TUI Agent V5 schema
    """
    logger.info("🎪 Starting Spanish Events Scraping - TUI Agent V5")
    
    root_cat = "Categoría:Fiestas de España por provincia"
    province_cats = get_category_members(root_cat, cmtype="subcat")
    events_out = []
    
    logger.info(f"Found {len(province_cats)} province categories")

    for prov_cat in tqdm(province_cats, desc="Processing provinces"):
        province_name = parse_province_from_category_title(prov_cat) or prov_cat
        province_code = province_code_from_name(province_name)
        
        logger.info(f"Province: {province_name} (code={province_code})")

        # Get events in this province
        titles = get_category_members(prov_cat, cmtype="page")
        if not titles:
            logger.warning(f"No events found for {province_name}")
            continue
            
        qid_map = fetch_wikidata_qids(titles)
        wd_dates = fetch_dates_via_wikidata_api(qid_map)

        for title in tqdm(titles, desc=f"  Events in {province_name}", leave=False):
            try:
                infobox_date_text, description, categories = parse_event_page(title)

                # Extract months from text
                months_nums = months_from_text(infobox_date_text or "")
                if not months_nums:
                    months_nums = months_from_text(description or "")

                # If no months from text, try Wikidata dates
                if not months_nums:
                    start_iso, end_iso = wd_dates.get(title, (None, None))
                    months_nums = months_from_dates(start_iso, end_iso)

                # Deduplicate months preserving order
                seen, dedup = set(), []
                for m in months_nums:
                    if 1 <= m <= 12 and m not in seen:
                        dedup.append(m)
                        seen.add(m)

                # Build event record with TUI Agent V5 schema
                event = {
                    "name": title,
                    "province_code": province_code,
                    "province_name": province_name_from_code(province_code) if province_code else province_name,
                    "dates": {"months": to_en_months(dedup)},
                    "description": description,
                    "categories": categories,
                    "source": "wikipedia",
                    "scraped_at": datetime.now().isoformat(),
                    "tui_agent_version": "5.4.0"
                }
                
                events_out.append(event)
                
            except Exception as e:
                logger.error(f"Error processing event '{title}': {e}")
                continue

    # Save to file
    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(events_out, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ Saved {len(events_out)} events to '{output_file}'")

    logger.info(f"🎉 Events scraping completed: {len(events_out)} total events")
    return events_out

class EventsScraper:
    """
    TUI Agent V5 Events Scraper
    
    Provides interface for scraping Spanish touristic events from Wikipedia
    """
    
    def __init__(self):
        """Initialize the events scraper"""
        self.logger = logging.getLogger('EventsScraper')
    
    def get_supported_provinces(self) -> List[str]:
        """Get list of supported Spanish provinces"""
        return list(PROVINCE_CODES.keys())
    
    def scrape_province_events(self, province: str, max_events: int = 50, 
                              min_date=None, max_date=None) -> List[Dict]:
        """
        Scrape events for a specific province
        
        Args:
            province: Province name (e.g., 'madrid', 'barcelona')  
            max_events: Maximum events to return
            min_date: Minimum date filter (not implemented yet)
            max_date: Maximum date filter (not implemented yet)
            
        Returns:
            List of events for the province
        """
        try:
            # Get province code
            province_code = PROVINCE_CODES.get(province.lower())
            if not province_code:
                self.logger.warning(f"Province {province} not found in mapping")
                return []
            
            # Scrape events (using existing function)
            all_events = scrape_touristic_events(output_file=None)
            
            # Filter by province
            province_events = [
                event for event in all_events 
                if event.get('province_code') == province_code
            ]
            
            # Limit results
            return province_events[:max_events]
            
        except Exception as e:
            self.logger.error(f"Error scraping events for {province}: {e}")
            return []

def get_events_by_province(province_code: str, events_data: Optional[List[Dict]] = None) -> List[Dict[str, Any]]:
    """
    Filter events by province code.
    
    Args:
        province_code: 2-digit INE province code (e.g., "28" for Madrid)
        events_data: Optional pre-loaded events data
        
    Returns:
        List of events for the specified province
    """
    if events_data is None:
        # Try to load from default file
        try:
            with open("touristic_events_spain.json", "r", encoding="utf-8") as f:
                events_data = json.load(f)
        except FileNotFoundError:
            logger.warning("No events data found. Run scrape_spanish_events() first.")
            return []
    
    return [event for event in events_data if event.get("province_code") == province_code]

# ---------- For testing ----------
if __name__ == "__main__":
    # Test scraping
    events = scrape_spanish_events()
    
    # Test filtering
    madrid_events = get_events_by_province("28", events)
    logger.info(f"Madrid events: {len(madrid_events)}")
    
    valencia_events = get_events_by_province("46", events) 
    logger.info(f"Valencia events: {len(valencia_events)}")