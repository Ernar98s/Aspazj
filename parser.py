import argparse
import csv
import json
import logging
import random
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse
import json as json_lib

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


BASE_URL = "https://proftorg.kz/product_list"
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}
PRODUCT_LINK_RE = re.compile(r"/product(?:/|_detail|_list_detail|_view)?", re.IGNORECASE)
GROUP_LINK_RE = re.compile(r"/g\d+", re.IGNORECASE)
PRODUCT_PAGE_RE = re.compile(r"/p\d+.*\.html?$", re.IGNORECASE)
SKU_LABEL_RE = re.compile(r"(артикул|sku|код товара|код|article)", re.IGNORECASE)
AVAILABILITY_RE = re.compile(r"(в наличии|нет в наличии|под заказ|ожидается)", re.IGNORECASE)
PRICE_RE = re.compile(r"(\d[\d\s]*)")
DETAIL_ROW_RE = re.compile(r"\s*[:\-]\s*")


@dataclass
class ProductRecord:
    title: str
    price: str
    category: str
    subcategory: str
    product_url: str
    image_url: str
    article: str
    availability: str
    additional_image_urls: list[str]
    product_description: str


class ProftorgParser:
    def __init__(self, base_url: str = BASE_URL, delay_range: tuple[float, float] = (1.0, 2.0)) -> None:
        self.base_url = base_url
        self.delay_range = delay_range
        self.session = self._build_session()
        self._playwright_warned = False

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update(DEFAULT_HEADERS)
        retry = Retry(
            total=5,
            backoff_factor=1.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET", "HEAD", "OPTIONS"),
            raise_on_status=False,
            respect_retry_after_header=True,
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def _sleep(self) -> None:
        delay = random.uniform(*self.delay_range)
        logging.debug("Sleep %.2f seconds before next request", delay)
        time.sleep(delay)

    def _fetch_with_requests(self, url: str) -> str:
        self._sleep()
        logging.info("GET %s", url)
        response = self.session.get(url, timeout=30)
        if response.status_code in {403, 406}:
            raise requests.HTTPError(f"Blocked with status {response.status_code}", response=response)
        response.raise_for_status()
        return response.text

    def _fetch_with_playwright(self, url: str) -> str:
        try:
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Playwright fallback requested, but playwright is not installed. "
                "Install it with `pip install playwright` and then run `playwright install chromium`."
            ) from exc

        if not self._playwright_warned:
            logging.warning("Switching to Playwright for %s", url)
            self._playwright_warned = True

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(user_agent=DEFAULT_HEADERS["User-Agent"])
            try:
                page.goto(url, wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(1200)
                return page.content()
            except PlaywrightTimeoutError as exc:
                raise RuntimeError(f"Playwright timeout while loading {url}") from exc
            finally:
                browser.close()

    def fetch_html(self, url: str, allow_playwright: bool = True) -> str:
        try:
            html = self._fetch_with_requests(url)
        except (requests.RequestException, requests.HTTPError) as exc:
            logging.warning("Requests failed for %s: %s", url, exc)
            if allow_playwright:
                return self._fetch_with_playwright(url)
            raise
        return html

    def get_catalog_pages(self) -> list[dict[str, str]]:
        soup = BeautifulSoup(self.fetch_html(self.base_url), "html.parser")
        categories = self._extract_categories(soup)
        if categories:
            logging.info("Found %s category links", len(categories))
            return categories

        logging.warning("No categories found via requests HTML, retrying with Playwright")
        soup = BeautifulSoup(self._fetch_with_playwright(self.base_url), "html.parser")
        categories = self._extract_categories(soup)
        logging.info("Found %s category links after Playwright fallback", len(categories))
        return categories

    def _extract_categories(self, soup: BeautifulSoup) -> list[dict[str, str]]:
        seen: set[str] = set()
        categories: list[dict[str, str]] = []
        selectors = [
            ".cs-product-groups-gallery__title[href]",
            ".cs-product-groups-gallery__image-link[href]",
            ".cs-nav__link[href]",
        ]
        for selector in selectors:
            for anchor in soup.select(selector):
                href = anchor.get("href", "").strip()
                if not href:
                    continue
                absolute_url = urljoin(self.base_url, href)
                parsed = urlparse(absolute_url)
                if parsed.netloc and parsed.netloc != urlparse(self.base_url).netloc:
                    continue
                if not GROUP_LINK_RE.search(parsed.path):
                    continue
                if absolute_url in seen:
                    continue

                text = self._clean_text(anchor.get_text(" ", strip=True))
                if not text:
                    slug = parsed.path.strip("/").split("-", 1)
                    text = slug[1].replace("-", " ").strip() if len(slug) > 1 else parsed.path.strip("/")
                if not text:
                    continue

                seen.add(absolute_url)
                categories.append(
                    {
                        "name": "Товары и услуги",
                        "url": absolute_url,
                        "subcategory": text,
                    }
                )
        return categories

    def parse_category_page(self, category_name: str, category_url: str) -> list[ProductRecord]:
        results: list[ProductRecord] = []
        queue = [category_url]
        visited: set[str] = set()

        while queue:
            page_url = queue.pop(0)
            if page_url in visited:
                continue
            visited.add(page_url)

            soup = BeautifulSoup(self.fetch_html(page_url), "html.parser")
            page_products = self._extract_products_from_category_page(
                soup=soup,
                category=category_name,
                default_subcategory=self._category_name_from_url(category_url),
            )
            if not page_products:
                logging.warning("No product cards found on %s, trying Playwright", page_url)
                soup = BeautifulSoup(self._fetch_with_playwright(page_url), "html.parser")
                page_products = self._extract_products_from_category_page(
                    soup=soup,
                    category=category_name,
                    default_subcategory=self._category_name_from_url(category_url),
                )

            logging.info(
                "Category page parsed: %s (%s product cards)",
                page_url,
                len(page_products),
            )
            results.extend(page_products)

            for pagination_url in self._extract_pagination_links(soup, page_url):
                if pagination_url not in visited and pagination_url not in queue:
                    queue.append(pagination_url)

        return self._deduplicate_products(results)

    def parse_product_page(self, product_url: str, category: str, subcategory: str) -> ProductRecord:
        soup = BeautifulSoup(self.fetch_html(product_url), "html.parser")
        schema_product = self._extract_product_schema(soup)
        title = (
            str(schema_product.get("name", "")).strip()
            if schema_product
            else ""
        ) or self._first_text(
            soup,
            [
                "h1",
                ".product__title",
                ".title",
                ".content h1",
            ],
        )
        if not title:
            logging.warning("Product title missing on %s, trying Playwright", product_url)
            soup = BeautifulSoup(self._fetch_with_playwright(product_url), "html.parser")
            schema_product = self._extract_product_schema(soup)
            title = self._first_text(soup, ["h1", ".product__title", ".title", ".content h1"])

        detail_map = self._extract_detail_rows(soup)
        price = self._extract_price(soup, schema_product)
        image_url = self._extract_image_url(soup, product_url)
        article = self._extract_article(detail_map, soup, schema_product)
        availability = self._extract_availability(detail_map, soup, schema_product)

        return ProductRecord(
            title=title,
            price=price,
            category=category,
            subcategory=subcategory,
            product_url=product_url,
            image_url=image_url,
            article=article,
            availability=availability,
            additional_image_urls=self._extract_additional_image_urls(soup, product_url, image_url),
            product_description=self._extract_product_description(soup),
        )

    def _extract_products_from_category_page(
        self,
        soup: BeautifulSoup,
        category: str,
        default_subcategory: str,
    ) -> list[ProductRecord]:
        results: list[ProductRecord] = []
        for card in soup.select("li.cs-product-gallery__item[data-product-id], li.cs-product-list__item[data-product-id]"):
            title_link = card.select_one(".cs-goods-title[href]")
            image_link = card.select_one(".cs-product-gallery__image-link[href], .cs-product-list__image-link[href]")
            primary_link = title_link or image_link
            product_url = urljoin(self.base_url, primary_link.get("href", "")) if primary_link else ""
            if not product_url or not PRODUCT_PAGE_RE.search(urlparse(product_url).path):
                button = card.select_one("[data-product-url]")
                if button:
                    product_url = urljoin(self.base_url, button.get("data-product-url", ""))
            if not product_url:
                continue

            title = self._clean_text(title_link.get_text(" ", strip=True)) if title_link else ""
            if not title and image_link:
                title = self._clean_text(image_link.get("title", ""))
            price_node = card.select_one(".cs-goods-price__value, [data-product-price]")
            price = ""
            if price_node:
                price = self._clean_text(price_node.get_text(" ", strip=True)) or self._clean_text(
                    price_node.get("data-product-price", "")
                )

            image_node = card.select_one("img")
            image_url = ""
            if image_node:
                image_url = urljoin(self.base_url, image_node.get("src") or image_node.get("data-src") or "")

            sku_node = card.select_one(".cs-goods-sku, [data-qaid='product_code']")
            article = self._clean_text(sku_node.get_text(" ", strip=True)) if sku_node else ""
            article = article.removeprefix("Код:").strip()

            availability_node = card.select_one("[data-qaid='presence_data'], .cs-goods-data__state_val_avail")
            availability = self._clean_text(availability_node.get_text(" ", strip=True)) if availability_node else ""

            subcategory = self._extract_subcategory(soup, default_subcategory) or default_subcategory
            product = ProductRecord(
                title=title,
                price=price,
                category=category,
                subcategory=subcategory,
                product_url=product_url,
                image_url=image_url,
                article=article,
                availability=availability,
                additional_image_urls=[],
                product_description="",
            )

            if not product.title or not product.price:
                try:
                    enriched = self.parse_product_page(product_url, category, subcategory)
                    product = ProductRecord(
                        title=product.title or enriched.title,
                        price=product.price or enriched.price,
                        category=category,
                        subcategory=subcategory,
                        product_url=product_url,
                        image_url=product.image_url or enriched.image_url,
                        article=product.article or enriched.article,
                        availability=product.availability or enriched.availability,
                        additional_image_urls=enriched.additional_image_urls,
                        product_description=enriched.product_description,
                    )
                except Exception as exc:  # noqa: BLE001
                    logging.exception("Failed to enrich product %s: %s", product_url, exc)

            results.append(product)
        return results

    def _extract_pagination_links(self, soup: BeautifulSoup, current_url: str) -> list[str]:
        links: list[str] = []
        seen: set[str] = set()
        current_page = self._page_number_from_url(current_url)
        rel_next = soup.select_one("link[rel='next'][href]")
        if rel_next:
            absolute_url = self._normalize_catalog_url(urljoin(self.base_url, rel_next.get("href", "")))
            seen.add(absolute_url)
            links.append(absolute_url)

        for anchor in soup.select("a[href], link[rel='next'][href]"):
            href = anchor.get("href", "").strip()
            text = self._clean_text(anchor.get_text(" ", strip=True)).lower()
            absolute_url = self._normalize_catalog_url(urljoin(self.base_url, href))
            if absolute_url == current_url:
                continue
            parsed_path = urlparse(absolute_url).path
            if "/page_" not in parsed_path and absolute_url != current_url:
                continue
            page_number = self._page_number_from_url(absolute_url)
            looks_like_pagination = text in {"следующая", "next", ">", "»", "→"} or text.isdigit() or "/page_" in parsed_path
            if not looks_like_pagination and page_number == current_page:
                continue
            if absolute_url in seen:
                continue
            seen.add(absolute_url)
            links.append(absolute_url)
        return links

    def _extract_subcategory(self, soup: BeautifulSoup, category_name: str) -> str:
        breadcrumb_candidates = [
            self._clean_text(node.get_text(" ", strip=True))
            for node in soup.select(".breadcrumb li, .breadcrumbs li, .breadcrumb a, .breadcrumbs a")
        ]
        breadcrumb_candidates = [item for item in breadcrumb_candidates if item and item != category_name]
        if breadcrumb_candidates:
            return breadcrumb_candidates[-1]

        heading_candidates = [
            self._clean_text(node.get_text(" ", strip=True))
            for node in soup.select("h1, h2")
        ]
        for text in heading_candidates:
            if text and text != category_name:
                return text
        return ""

    def _extract_price(self, soup: BeautifulSoup, schema_product: dict | None = None) -> str:
        if schema_product:
            offers = schema_product.get("offers", {})
            if isinstance(offers, dict):
                price = str(offers.get("price", "")).strip()
                currency = str(offers.get("priceCurrency", "")).strip()
                if price:
                    return f"{price} {currency}".strip()
        selectors = [
            "[data-qaid='product_price']",
            ".product-price",
            ".price",
            "[class*='price']",
            ".product__price",
        ]
        for selector in selectors:
            for node in soup.select(selector):
                text = self._clean_text(node.get_text(" ", strip=True))
                if "тенге" in text.lower() or "тг" in text.lower() or PRICE_RE.search(text):
                    return text
        return ""

    def _extract_image_url(self, soup: BeautifulSoup, page_url: str) -> str:
        selectors = [
            ".cs-product-image__img",
            ".product img",
            ".product-card img",
            ".content img",
            "img",
        ]
        for selector in selectors:
            for image in soup.select(selector):
                for attr in ("src", "data-src", "data-original"):
                    value = image.get(attr)
                    if value:
                        return urljoin(page_url, value)
        return ""

    def _extract_additional_image_urls(self, soup: BeautifulSoup, page_url: str, main_image_url: str) -> list[str]:
        images: list[str] = []
        seen: set[str] = {main_image_url} if main_image_url else set()
        for image in soup.select(".cs-images__img, .cs-product__images img"):
            value = image.get("src") or image.get("data-src") or image.get("data-original")
            if not value:
                continue
            absolute_url = urljoin(page_url, value)
            if absolute_url in seen:
                continue
            seen.add(absolute_url)
            images.append(absolute_url)
        return images

    def _extract_product_description(self, soup: BeautifulSoup) -> str:
        node = soup.select_one("[data-qaid='product_description'], .b-user-content")
        if not node:
            return ""
        return self._clean_text(node.get_text("\n", strip=True))

    def _extract_detail_rows(self, soup: BeautifulSoup) -> dict[str, str]:
        detail_map: dict[str, str] = {}
        row_selectors = [
            "table tr",
            ".properties li",
            ".характеристики li",
            ".product-properties li",
            ".product-params li",
        ]
        for selector in row_selectors:
            for row in soup.select(selector):
                cells = [self._clean_text(item.get_text(" ", strip=True)) for item in row.select("th, td, span, div")]
                cells = [cell for cell in cells if cell]
                if len(cells) >= 2:
                    key = cells[0].rstrip(":")
                    value = " ".join(cells[1:])
                    detail_map[key] = value

                text = self._clean_text(row.get_text(" ", strip=True))
                if not text:
                    continue
                parts = DETAIL_ROW_RE.split(text, maxsplit=1)
                if len(parts) == 2:
                    detail_map.setdefault(parts[0], parts[1])
        return detail_map

    def _extract_article(self, detail_map: dict[str, str], soup: BeautifulSoup, schema_product: dict | None = None) -> str:
        if schema_product and schema_product.get("sku"):
            return str(schema_product["sku"]).strip()

        sku_node = soup.select_one("[data-qaid='product_code']")
        if sku_node:
            return self._clean_text(sku_node.get_text(" ", strip=True))

        for key, value in detail_map.items():
            if SKU_LABEL_RE.search(key):
                return value

        text = self._clean_text(soup.get_text(" ", strip=True))
        match = re.search(r"(?:артикул|sku|код товара|код)\s*[:\-]?\s*([A-Za-zА-Яа-я0-9\-_/]+)", text, re.IGNORECASE)
        if match:
            return match.group(1)
        return ""

    def _extract_availability(
        self,
        detail_map: dict[str, str],
        soup: BeautifulSoup,
        schema_product: dict | None = None,
    ) -> str:
        if schema_product:
            offers = schema_product.get("offers", {})
            if isinstance(offers, dict):
                availability = str(offers.get("availability", "")).strip()
                if availability:
                    return availability.rsplit("/", maxsplit=1)[-1]

        for key, value in detail_map.items():
            if "налич" in key.lower() or "availability" in key.lower():
                return value

        for selector in (".availability", "[class*='stock']", "[class*='availability']"):
            for node in soup.select(selector):
                text = self._clean_text(node.get_text(" ", strip=True))
                if text:
                    return text

        text = self._clean_text(soup.get_text(" ", strip=True))
        match = AVAILABILITY_RE.search(text)
        if match:
            return match.group(1)
        return ""

    def _first_text(self, soup: BeautifulSoup, selectors: Iterable[str]) -> str:
        for selector in selectors:
            node = soup.select_one(selector)
            if node:
                text = self._clean_text(node.get_text(" ", strip=True))
                if text:
                    return text
        return ""

    def _clean_text(self, value: str) -> str:
        return re.sub(r"\s+", " ", value or "").strip()

    def _page_number_from_url(self, url: str) -> int:
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        for key in ("page", "PAGEN_1", "p"):
            if key in query:
                raw = query[key][0]
                if raw.isdigit():
                    return int(raw)
        path_match = re.search(r"/page_(\d+)", parsed.path)
        if path_match:
            return int(path_match.group(1))
        return 1

    def _normalize_catalog_url(self, url: str) -> str:
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        filtered = {
            key: value
            for key, value in query.items()
            if key not in {"view_as", "product_items_per_page"}
        }
        normalized_query = urlencode(filtered, doseq=True)
        return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, normalized_query, ""))

    def _category_name_from_url(self, url: str) -> str:
        path = urlparse(url).path.strip("/")
        if not path:
            return ""
        parts = path.split("-", maxsplit=1)
        if len(parts) == 2:
            return parts[1].replace("-", " ").strip()
        return path

    def _extract_product_schema(self, soup: BeautifulSoup) -> dict:
        for script in soup.select("script[type='application/ld+json']"):
            raw = script.string or script.get_text()
            if not raw:
                continue
            try:
                data = json_lib.loads(raw)
            except json_lib.JSONDecodeError:
                continue
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get("@type") == "Product":
                    return item
        return {}

    def _deduplicate_products(self, products: list[ProductRecord]) -> list[ProductRecord]:
        deduplicated: list[ProductRecord] = []
        seen: set[str] = set()
        for product in products:
            if product.product_url in seen:
                continue
            seen.add(product.product_url)
            deduplicated.append(product)
        return deduplicated


def save_to_json(products: list[ProductRecord], output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump([asdict(product) for product in products], file, ensure_ascii=False, indent=2)
    logging.info("Saved %s records to %s", len(products), path)


def save_to_csv(products: list[ProductRecord], output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(ProductRecord.__annotations__.keys())
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for product in products:
            row = asdict(product)
            row["additional_image_urls"] = json.dumps(row["additional_image_urls"], ensure_ascii=False)
            writer.writerow(row)
    logging.info("Saved %s records to %s", len(products), path)


def parse_all_products(base_url: str, json_path: str, csv_path: str) -> list[ProductRecord]:
    parser = ProftorgParser(base_url=base_url)
    catalog_pages = parser.get_catalog_pages()
    if not catalog_pages:
        raise RuntimeError("No catalog categories found")

    all_products: list[ProductRecord] = []
    for category in catalog_pages:
        category_name = category["name"]
        category_url = category["url"]
        logging.info("Parsing category %s -> %s", category_name, category_url)
        try:
            products = parser.parse_category_page(category_name, category_url)
        except Exception as exc:  # noqa: BLE001
            logging.exception("Failed to parse category %s: %s", category_url, exc)
            continue
        all_products.extend(products)

    all_products = parser._deduplicate_products(all_products)
    save_to_json(all_products, json_path)
    save_to_csv(all_products, csv_path)
    return all_products


def load_products_from_json(input_path: str | Path) -> list[ProductRecord]:
    path = Path(input_path)
    with path.open("r", encoding="utf-8") as file:
        raw_products = json.load(file)

    products: list[ProductRecord] = []
    for item in raw_products:
        additional_image_urls = item.get("additional_image_urls", [])
        if isinstance(additional_image_urls, str):
            try:
                additional_image_urls = json.loads(additional_image_urls)
            except json.JSONDecodeError:
                additional_image_urls = [additional_image_urls] if additional_image_urls else []

        products.append(
            ProductRecord(
                title=item.get("title", ""),
                price=item.get("price", ""),
                category=item.get("category", ""),
                subcategory=item.get("subcategory", ""),
                product_url=item.get("product_url", ""),
                image_url=item.get("image_url", ""),
                article=item.get("article", ""),
                availability=item.get("availability", ""),
                additional_image_urls=additional_image_urls,
                product_description=item.get("product_description", ""),
            )
        )
    return products


def enrich_products_from_urls(
    input_json: str,
    output_json: str,
    output_csv: str,
    delay_range: tuple[float, float] = (1.0, 2.0),
) -> list[ProductRecord]:
    parser = ProftorgParser(delay_range=delay_range)
    products = load_products_from_json(input_json)
    enriched_products: list[ProductRecord] = []

    for index, product in enumerate(products, start=1):
        logging.info("Enriching product %s/%s: %s", index, len(products), product.product_url)
        try:
            enriched = parser.parse_product_page(product.product_url, product.category, product.subcategory)
            enriched_products.append(
                ProductRecord(
                    title=product.title or enriched.title,
                    price=product.price or enriched.price,
                    category=product.category or enriched.category,
                    subcategory=product.subcategory or enriched.subcategory,
                    product_url=product.product_url,
                    image_url=product.image_url or enriched.image_url,
                    article=product.article or enriched.article,
                    availability=product.availability or enriched.availability,
                    additional_image_urls=enriched.additional_image_urls,
                    product_description=enriched.product_description,
                )
            )
        except Exception as exc:  # noqa: BLE001
            logging.exception("Failed to enrich %s: %s", product.product_url, exc)
            enriched_products.append(product)

    save_to_json(enriched_products, output_json)
    save_to_csv(enriched_products, output_csv)
    return enriched_products


def build_arg_parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description="Parse proftorg.kz catalog into JSON and CSV")
    cli.add_argument("--base-url", default=BASE_URL, help="Catalog URL to start from")
    cli.add_argument("--json", default="output/products.json", help="Path to output JSON")
    cli.add_argument("--csv", default="output/products.csv", help="Path to output CSV")
    cli.add_argument(
        "--mode",
        default="crawl",
        choices=("crawl", "enrich"),
        help="crawl: parse full catalog, enrich: read existing JSON and fetch product details by product_url",
    )
    cli.add_argument(
        "--input-json",
        default="output/products.json",
        help="Existing JSON to enrich when --mode enrich is used",
    )
    cli.add_argument("--delay-min", default=1.0, type=float, help="Minimum delay between requests in seconds")
    cli.add_argument("--delay-max", default=2.0, type=float, help="Maximum delay between requests in seconds")
    cli.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        help="Logging level",
    )
    return cli


def main() -> None:
    args = build_arg_parser().parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    delay_range = (args.delay_min, args.delay_max)
    if args.mode == "enrich":
        products = enrich_products_from_urls(args.input_json, args.json, args.csv, delay_range=delay_range)
    else:
        parser = ProftorgParser(base_url=args.base_url, delay_range=delay_range)
        catalog_pages = parser.get_catalog_pages()
        if not catalog_pages:
            raise RuntimeError("No catalog categories found")

        all_products: list[ProductRecord] = []
        for category in catalog_pages:
            category_name = category["name"]
            category_url = category["url"]
            logging.info("Parsing category %s -> %s", category_name, category_url)
            try:
                products_for_category = parser.parse_category_page(category_name, category_url)
            except Exception as exc:  # noqa: BLE001
                logging.exception("Failed to parse category %s: %s", category_url, exc)
                continue
            all_products.extend(products_for_category)

        all_products = parser._deduplicate_products(all_products)
        save_to_json(all_products, args.json)
        save_to_csv(all_products, args.csv)
        products = all_products
    logging.info("Completed: %s products collected", len(products))


if __name__ == "__main__":
    main()
