# extract_flipkart_selectors.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import json
import time
import re

# ============================= CONFIG =============================
CHROMEDRIVER_PATH = "chromedriver.exe"
PRODUCT_URL = (
    "https://www.flipkart.com/cmf-nothing-phone-2-pro-light-green-256-gb/p/"
    "itm46a119f176627?pid=MOBHAUHA6X5YWPBP&lid=LSTMOBHAUHA6X5YWPBPVY1EW2&"
    "marketplace=FLIPKART&store=tyy%2F4io&srno=b_1_1&otracker=CLP_BannerX3&"
    "fm=organic&iid=c8876100-f0ed-4b44-b067-1e2dfa18a0ad.MOBHAUHA6X5YWPBP."
    "SEARCH&ppt=clp&ppn=mobile-phones-store&ssid=in4cjnjhw00000001762539841157"
)

# ============================= SETUP =============================
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--headless=True")
options.add_argument("--disable-notifications")
# options.add_argument("--headless=new")

driver = webdriver.Chrome(service=Service(CHROMEDRIVER_PATH), options=options)
wait = WebDriverWait(driver, 20)

# ============================= EXTRACTOR =============================
def extract_selectors():
    driver.get(PRODUCT_URL)
    print("[INFO] Loading Flipkart product page...")
    time.sleep(6)  # Wait for full load

    selectors = {
        "buttons": [],
        "inputs": [],
        "links": [],
        "spans": [],
        "divs": [],
        "others": []
    }

    # All elements with class
    elements = driver.find_elements(By.XPATH, "//*[@class]")
    print(f"[INFO] Found {len(elements)} elements with class attributes")

    for el in elements:
        tag = el.tag_name.lower()
        classes = el.get_attribute("class").strip()
        if not classes or classes == "": continue

        # Clean class list
        class_list = [c.strip() for c in classes.split() if c.strip()]

        entry = {
            "tag": tag,
            "classes": class_list,
            "text": el.text.strip()[:50].replace("\n", " ") if el.text else "",
            "xpath": f"//{tag}[contains(@class,'{' '.join(class_list[:1])}')]"
        }

        # Categorize
        if tag == "button":
            selectors["buttons"].append(entry)
        elif tag == "input":
            selectors["inputs"].append(entry)
        elif tag == "a":
            selectors["links"].append(entry)
        elif tag == "span":
            selectors["spans"].append(entry)
        elif tag == "div":
            selectors["divs"].append(entry)
        else:
            selectors["others"].append(entry)

    return selectors

# ============================= SAVE TO JSON =============================
def save_selectors(data, filename="flipkart_selectors.json"):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"[SUCCESS] Selectors saved to {filename}")

# ============================= PRINT SUMMARY =============================
def print_summary(data):
    print("\n" + "="*60)
    print("FLIPKART SELECTORS SUMMARY")
    print("="*60)
    for cat, items in data.items():
        print(f"\n[{cat.upper()}] ({len(items)} found)")
        for item in items[:5]:  # Show first 5
            print(f"  <{item['tag']} class=\"{' '.join(item['classes'])}\"> {item['text'][:40]}...")
    print("\n[INFO] Full list saved to JSON.")

# ============================= RUN =============================
try:
    selectors = extract_selectors()
    save_selectors(selectors)
    print_summary(selectors)

    input("\nPress ENTER to close browser...")
except Exception as e:
    print("[ERROR]", e)
finally:
    driver.quit()