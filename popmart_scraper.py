"""Scrape Pop Mart products from qiandao.com.

This module automates a Chromium browser via Selenium to scroll through the
Pop Mart brand page on qiandao.com, collect product links, visit each product
page, extract pricing information, and persist the gathered data to a CSV
file.

The script purposefully keeps the logic in small helper functions so it can be
imported and reused in other contexts (e.g., tests or larger scraping
pipelines). When executed as a script, it will scrape at most 200 products and
write the output to ``popmart_sample.csv`` in the current working directory.
"""

from __future__ import annotations

import csv
import random
import time
from dataclasses import dataclass
from typing import Iterable, List, Sequence

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


BRAND_PAGE_URL = "https://qiandao.com/tag?id=101"
DEFAULT_SAMPLE_SIZE = 200
CSV_FILENAME = "popmart_sample.csv"


@dataclass
class Product:
    """Representation of the data we capture for a single product."""

    brand: str
    ip: str
    series: str
    name: str
    release_price: str
    average_price: str

    def as_row(self) -> List[str]:
        """Return the values in CSV row order."""

        return [
            self.brand,
            self.ip,
            self.series,
            self.name,
            self.release_price,
            self.average_price,
        ]


def create_driver() -> WebDriver:
    """Create and return a Chrome WebDriver instance."""

    return webdriver.Chrome()


def scroll_to_load_all_products(driver: WebDriver, pause_seconds: float = 2.0) -> None:
    """Scroll the brand page until all lazy-loaded product cards are visible."""

    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause_seconds)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height


def collect_product_links(driver: WebDriver) -> List[str]:
    """Collect all product links from the brand listing page."""

    elements = driver.find_elements(By.CSS_SELECTOR, "a[href*='spu?id=']")
    return [element.get_attribute("href") for element in elements]


def choose_sample_links(links: Sequence[str], sample_size: int) -> List[str]:
    """Return up to ``sample_size`` links, sampling randomly when needed."""

    if len(links) <= sample_size:
        return list(links)
    return random.sample(links, sample_size)


def extract_text_or_empty(driver: WebDriver, by: By, value: str) -> str:
    """Retrieve element text if present, otherwise return an empty string."""

    try:
        element = driver.find_element(by, value)
    except Exception:
        return ""
    return element.text.strip()


def parse_product(driver: WebDriver) -> Product:
    """Parse product information from the currently loaded product page."""

    average_price = ""
    try:
        avg_price_elem = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[contains(text(),'成交均价')]/following-sibling::span")
            )
        )
        average_price = avg_price_elem.text.replace("¥", "").strip()
    except Exception:
        average_price = ""

    release_price = extract_text_or_empty(
        driver, By.XPATH, "//span[contains(text(),'Price')]/following-sibling::span"
    )

    name = extract_text_or_empty(driver, By.TAG_NAME, "h1")
    brand = extract_text_or_empty(
        driver, By.XPATH, "//span[contains(text(),'Brand')]/following-sibling::span"
    )
    ip = extract_text_or_empty(
        driver, By.XPATH, "//span[contains(text(),'IP')]/following-sibling::a"
    )
    series = extract_text_or_empty(driver, By.TAG_NAME, "h1")

    return Product(
        brand=brand,
        ip=ip,
        series=series,
        name=name,
        release_price=release_price,
        average_price=average_price,
    )


def scrape_products(
    driver: WebDriver, *, sample_size: int = DEFAULT_SAMPLE_SIZE
) -> List[Product]
    """Scrape the Pop Mart brand page and return a list of products."""

    driver.get(BRAND_PAGE_URL)
    time.sleep(3)
    scroll_to_load_all_products(driver)
    links = collect_product_links(driver)
    sample_links = choose_sample_links(links, sample_size)

    products = []
    for link in sample_links:
        driver.get(link)
        products.append(parse_product(driver))

    return products


def save_products_to_csv(products: Iterable[Product], filename: str = CSV_FILENAME) -> None:
    """Persist the provided products to ``filename`` using UTF-8 BOM encoding."""

    with open(filename, "w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["品类", "IP", "系列", "款式名称", "发行价格", "成交均价"])
        for product in products:
            writer.writerow(product.as_row())


def main() -> None:
    """Entrypoint for command-line execution."""

    driver = create_driver()
    try:
        products = scrape_products(driver)
        save_products_to_csv(products)
    finally:
        driver.quit()

    print(f"Sample data saved to {CSV_FILENAME}.")


if __name__ == "__main__":
    main()

