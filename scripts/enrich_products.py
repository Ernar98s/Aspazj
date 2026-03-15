import argparse
import csv
import json
import logging
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}

thread_local = threading.local()


def build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)
    retry = Retry(
        total=5,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "HEAD", "OPTIONS"),
        raise_on_status=False,
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=20, pool_maxsize=20)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def get_session() -> requests.Session:
    session = getattr(thread_local, "session", None)
    if session is None:
        session = build_session()
        thread_local.session = session
    return session


def clean_text(value: str) -> str:
    return " ".join(value.replace("\xa0", " ").split())


def extract_description(soup: BeautifulSoup) -> str:
    selectors = [
        "[data-qaid='product_description']",
        ".b-user-content",
        "[itemprop='description']",
    ]
    for selector in selectors:
        node = soup.select_one(selector)
        if node:
            text = clean_text(node.get_text("\n", strip=True))
            if text:
                return text
    return ""


def extract_additional_images(soup: BeautifulSoup, page_url: str, main_image_url: str) -> list[str]:
    images: list[str] = []
    seen: set[str] = {main_image_url} if main_image_url else set()
    selectors = [
        ".cs-images__img",
        ".cs-product__images img",
        "[data-qaid='product_gallery'] img",
        ".fotorama img",
    ]
    for selector in selectors:
        for image in soup.select(selector):
            value = image.get("src") or image.get("data-src") or image.get("data-original")
            if not value:
                continue
            absolute_url = urljoin(page_url, value)
            if absolute_url in seen:
                continue
            seen.add(absolute_url)
            images.append(absolute_url)
    return images


def enrich_one(index: int, item: dict[str, Any], delay_range: tuple[float, float]) -> tuple[int, dict[str, Any]]:
    product_url = item.get("product_url", "").strip()
    if not product_url:
        return index, item

    time.sleep(random.uniform(*delay_range))
    session = get_session()
    response = session.get(product_url, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    enriched = dict(item)
    enriched["product_description"] = extract_description(soup)
    enriched["additional_image_urls"] = extract_additional_images(
        soup,
        product_url,
        item.get("image_url", ""),
    )
    return index, enriched


def save_json(items: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def save_csv(items: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "title",
        "price",
        "category",
        "subcategory",
        "product_url",
        "image_url",
        "article",
        "availability",
        "additional_image_urls",
        "product_description",
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            row = {key: item.get(key, "") for key in fieldnames}
            row["additional_image_urls"] = json.dumps(row.get("additional_image_urls", []), ensure_ascii=False)
            writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-json", default="output/products.json")
    parser.add_argument("--output-json", default="output/products.json")
    parser.add_argument("--output-csv", default="output/products.csv")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--delay-min", type=float, default=0.05)
    parser.add_argument("--delay-max", type=float, default=0.2)
    parser.add_argument("--save-every", type=int, default=50)
    parser.add_argument("--only-missing", action="store_true")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    input_path = Path(args.input_json)
    items = json.loads(input_path.read_text(encoding="utf-8"))
    delay_range = (args.delay_min, args.delay_max)

    indices = list(range(len(items)))
    if args.only_missing:
        indices = [
            index
            for index, item in enumerate(items)
            if not item.get("product_description")
        ]

    logging.info("Items selected for enrichment: %s", len(indices))

    completed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(enrich_one, index, items[index], delay_range): index
            for index in indices
        }

        for future in as_completed(futures):
            index = futures[future]
            try:
                _, enriched = future.result()
                items[index] = enriched
            except Exception as error:  # noqa: BLE001
                logging.warning("Failed to enrich index=%s url=%s error=%s", index, items[index].get("product_url"), error)
            completed += 1

            if completed % args.save_every == 0 or completed == len(indices):
                save_json(items, Path(args.output_json))
                save_csv(items, Path(args.output_csv))
                descriptions = sum(1 for item in items if item.get("product_description"))
                logging.info(
                    "Progress %s/%s, descriptions=%s",
                    completed,
                    len(indices),
                    descriptions,
                )

    save_json(items, Path(args.output_json))
    save_csv(items, Path(args.output_csv))


if __name__ == "__main__":
    main()
