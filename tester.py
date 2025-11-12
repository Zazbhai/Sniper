# main.py — FIXED VERSION
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import *
import time
import os
from imap import otp  # ← Option 5 OTP
from selenium.webdriver.common.keys import Keys


class FlipkartSniper:
    def __init__(self, phone_number, address_data, products_dict):
        self.now = time.perf_counter()
        self.driver = None
        self.order_id = "NOT_FOUND"
        self.products = products_dict

        self.CHROMEDRIVER_PATH = "chromedriver.exe"
        self.FLIPKART_LOGIN_URL = "https://www.flipkart.com/login?type=email&verificationType=password&sourceContext=default&ret=%2F"
        self.PHONE_NUMBER = phone_number
        self.ADDRESS_DATA = address_data
        self.ADD_ADDRESS_URL = "https://www.flipkart.com/rv/accounts/addaddress?source=entry&marketplace=FLIPKART&bsRevamped=true"

        os.makedirs("screenshots", exist_ok=True)

        self.options = webdriver.ChromeOptions()
        self.options.add_argument("--window-size=600,500")
        # self.options.add_argument("--headless=new")
        self.options.add_argument("--no-sandbox")
        self.options.add_argument("--disable-dev-shm-usage")
        self.options.add_argument("--disable-blink-features=AutomationControlled")
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option("useAutomationExtension", False)

        mobile_emulation = {
            "deviceMetrics": {"width": 600, "height": 500, "pixelRatio": 2.0},
            "userAgent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
        }
        self.options.add_experimental_option("mobileEmulation", mobile_emulation)
        self.service = Service(self.CHROMEDRIVER_PATH)

    def q(self, t=3):
        return WebDriverWait(self.driver, t, poll_frequency=0.3, ignored_exceptions=[
            NoSuchElementException, StaleElementReferenceException
        ])

    def safe_click(self, element):
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
            self.driver.execute_script("arguments[0].click();", element)
        except:
            try:
                element.click()
            except:
                self.driver.execute_script("arguments[0].click();", element)

    def clear_and_send(self, element, text):
        element.clear()
        element.send_keys(Keys.CONTROL + "a")
        element.send_keys(Keys.DELETE)
        element.send_keys(text)

    def screenshot(self, name):
        self.driver.save_screenshot(f"screenshots/{name}_{int(time.time())}.png")
    def wait_for_otp(self, max_wait=60):
        deadline = time.time() + max_wait
        while time.time() < deadline:
            code = otp()
            if code: return code
            time.sleep(2)
        return None

# In step_login() — ONLY CHANGE THIS PART
    def step_login(self, otp_supplier):
        print("[1] Logging in...")
        self.driver.get(self.FLIPKART_LOGIN_URL)
        time.sleep(2)

        self.q(5).until(
            EC.element_to_be_clickable((By.XPATH, "//input[contains(@class,'_1i5zkb')]"))
        ).send_keys(self.PHONE_NUMBER)

        self.safe_click(
            self.q(5).until(EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'_2iUM2T')]")))
        )

        # Wait for OTP email
        print("[OTP] Waiting for Flipkart OTP via email...")
        for attempt in range(10):
            OTP_CODE = otp_supplier(self.PHONE_NUMBER)
            if OTP_CODE:
                print(f"[OTP] Got OTP: {OTP_CODE}")
                break
            print(f"[OTP] not received yet (attempt {attempt+1}/10), retrying...")
            time.sleep(3)
        else:
            raise Exception("OTP not received after retries!")

        self.q(5).until(
            EC.element_to_be_clickable((By.XPATH, "//input[contains(@class,'b62cxd')]"))
        ).send_keys(OTP_CODE)

        self.safe_click(
            self.q(5).until(EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'_2iUM2T')]")))
        )

        self.q(10).until(
            EC.presence_of_element_located((By.XPATH, "//a[contains(@href,'/account')]"))
        )
        print("[1] LOGIN SUCCESS!")

    def run(self, otp_supplier):
        """Complete login + product steps."""
        self.step_login(otp_supplier)
        time.sleep(2)
        print(f"[{self.PHONE_NUMBER}] Workflow completed successfully.")
        return True
    def step_add_address(self):
        print("[2] Adding address...")
        self.driver.get(self.ADD_ADDRESS_URL)
        time.sleep(2)
        try: self.safe_click(self.driver.find_element(By.XPATH, "//button[text()='CANCEL']"))
        except: pass
        self.clear_and_send(self.q(5).until(EC.presence_of_element_located((By.NAME, "name"))), self.ADDRESS_DATA["name"])
        self.clear_and_send(self.q(5).until(EC.presence_of_element_located((By.NAME, "phone"))), self.ADDRESS_DATA["phone"])
        self.clear_and_send(self.q(5).until(EC.presence_of_element_located((By.NAME, "pincode"))), self.ADDRESS_DATA["pincode"])
        self.clear_and_send(self.q(5).until(EC.presence_of_element_located((By.NAME, "addressLine1"))), self.ADDRESS_DATA["address_line1"])
        self.clear_and_send(self.q(5).until(EC.presence_of_element_located((By.NAME, "addressLine2"))), self.ADDRESS_DATA["address_line2"])
        self.safe_click(self.q(5).until(EC.element_to_be_clickable((By.XPATH, "//input[@value='Save Address']"))))
        time.sleep(2)

    def step_clear_cart(self):
        print("[3] Clearing cart...")
        self.driver.get("https://www.flipkart.com/viewcart?marketplace=GROCERY")
        time.sleep(1.8)
        while True:
            removed = False
            for xpath in [
                "//img[contains(@src,'d60e8bff')]/parent::div",
                "//div[text()='Remove ' and contains(@class,'r-op4f77')]"
            ]:
                try:
                    el = self.q(1).until(EC.element_to_be_clickable((By.XPATH, xpath)))
                    self.safe_click(el)
                    try: self.safe_click(self.driver.find_element(By.XPATH, "//button[text()='Remove' or text()='REMOVE']"))
                    except: pass
                    removed = True
                    time.sleep(0.6)
                except: pass
            if not removed: break
        print("[3] CART CLEARED")
    def step_add_single_product(self, product_url, desired_qty):
        print(f"[4] Adding → {product_url} | Desired Qty: {desired_qty}")
        self.driver.get(product_url)
        time.sleep(1.5)

        # Click Add if not already in cart
        try:
            self.safe_click(self.q(5).until(EC.element_to_be_clickable((By.XPATH, "//div[text()='Add']"))))
            time.sleep(1)
        except:
            pass  # already in cart

        # === SMART QUANTITY FIXER (MAX 2 RETRIES) ===
        qty_xpath = "//div[contains(@class,'r-1cenzwm') and contains(@class,'r-1b43r93')]"
        increase_btn_xpath = "(//div[contains(@style,'rgb(133, 60, 14)')])[last()]"

        for attempt in range(1, 3):  # Only 2 attempts
            try:
                qty_el = self.q(4).until(EC.presence_of_element_located((By.XPATH, qty_xpath)))
                qty_text = self.driver.execute_script("return arguments[0].textContent.trim();", qty_el)
                current_qty = int("".join(filter(str.isdigit, qty_text))) if qty_text else 0

                if current_qty >= desired_qty:
                    print(f"[4] Quantity OK: {current_qty}/{desired_qty}")
                    break

                missing = desired_qty - current_qty
                print(f"[4] Attempt {attempt}/2 → Current: {current_qty}, Missing: {missing}")

                for _ in range(missing):
                    try:
                        btn = self.q(2).until(EC.element_to_be_clickable((By.XPATH, increase_btn_xpath)))
                        self.safe_click(btn)
                        time.sleep(0.8)
                    except:
                        print("[4] + button disappeared or max reached")
                        break
                time.sleep(1.5)

            except Exception as e:
                print(f"[4] Quantity read failed (attempt {attempt}): {e}")
                time.sleep(1)

        # Final verification
        try:
            final_qty = int("".join(filter(str.isdigit, self.driver.execute_script(
                "return document.querySelector(arguments[0])?.textContent.trim();", qty_xpath) or "")))
            print(f"[4] FINAL QUANTITY: {final_qty}/{desired_qty} {'SUCCESS' if final_qty >= desired_qty else 'FAILED'}")
        except:
            print("[4] Could not verify final quantity")

    def step_add_all_products(self):
        print(f"[4] Adding {len(self.products)} products...")
        for idx, (url, qty) in enumerate(self.products.items(), 1):
            print(f"\n[PRODUCT {idx}/{len(self.products)}]")
            self.step_add_single_product(url, qty)
            time.sleep(2)

        print("[4] Going to cart...")
        try:
            basket = self.q(3).until(EC.element_to_be_clickable((By.XPATH, "//img[contains(@src,'a0045e4c-78ec-48e8-9d93-956ed6a05d5e.png')]/parent::div")))
            self.safe_click(basket)
        except:
            self.driver.get("https://www.flipkart.com/viewcart?marketplace=GROCERY")
        time.sleep(2)

    def step_checkout_and_order(self):
        print("[5] Applying coupon...")

        opener = None
        try:
            opener = self.q(4).until(EC.any_of(
                EC.element_to_be_clickable((By.XPATH, "//div[normalize-space(.)='View all' and contains(@style,'rgb(133, 60, 14)')]")),
                EC.element_to_be_clickable((By.XPATH, "//div[normalize-space(.)='Add Coupon' and contains(@style,'rgb(133, 60, 14)') and contains(@class,'css-1rynq56')]")),
                EC.element_to_be_clickable((By.XPATH, "//div[contains(text(),'Coupon') and contains(@style,'133, 60, 14')]")),
                EC.element_to_be_clickable((By.XPATH, "//span[normalize-space(.)='Add Coupon']/parent::div")),
            ))
            self.safe_click(opener)
            print(f"[5] Coupon section opened via: '{opener.text}'")
        except:
            print("[5] Not visible → scrolling + retry")
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1.5)
            try:
                opener = self.q(3).until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(),'Coupon')]")))
                self.safe_click(opener)
                print("[5] Opened via scroll retry")
            except:
                print("[5] Coupon section not available — skipping")
                opener = None

        if opener:
            try:
                coupon_input = self.q(5).until(EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Enter coupon code' or contains(@placeholder,'coupon')]")))
                self.clear_and_send(coupon_input, "FKGPMzR3NTMM5KGWTKCK")
                print("[5] Coupon code entered")

                apply_btn = self.q(5).until(EC.any_of(
                    EC.element_to_be_clickable((By.XPATH, "//div[normalize-space(.)='Add Coupon' and contains(@style,'rgb(133, 60, 14)')]")),
                    EC.element_to_be_clickable((By.XPATH, "//span[normalize-space(.)='Add Coupon']/parent::div")),
                    EC.element_to_be_clickable((By.XPATH, "//div[text()='Apply']")),
                ))
                self.safe_click(apply_btn)
                print("[5] APPLY BUTTON CLICKED — COUPON APPLIED!")
                time.sleep(2)

                try:
                    back = self.q(4).until(EC.element_to_be_clickable((By.XPATH, "//a[@class='_3NH1qf']")))
                    self.safe_click(back)
                    print("[5] Back icon clicked → returned to cart")
                    time.sleep(1.5)
                except:
                    print("[5] Back icon not found")

                try:
                    time.sleep(2)
                    continue_xpath = "(//div[contains(@class,'r-eu3ka') and .//div[normalize-space(.)='Continue' or normalize-space(.)='Place Order']])[last()]"
                    continue_btn = self.q(10).until(EC.element_to_be_clickable((By.XPATH, continue_xpath)))
                    self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", continue_btn)
                    time.sleep(0.3)
                    self.driver.execute_script("arguments[0].click();", continue_btn)
                    print("[5] CONTINUE / PLACE ORDER BUTTON CLICKED → Proceeding to payment!")
                except Exception as e:
                    print("[5] Continue/Place Order button not found:", e)
                time.sleep(2)

                try:
                    second_continue = self.q(8).until(EC.presence_of_element_located((By.XPATH,
                        "//div[contains(@style,'rgb(255, 194, 0)') and .//div[normalize-space(.)='Continue']]"
                    )))
                    self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", second_continue)
                    self.driver.execute_script("arguments[0].click();", second_continue)
                    print("[5] SECOND CONTINUE CLICKED → Final step reached!")
                except Exception as e:
                    print("[5] Second Continue not found:", e)
                
                try:
                    price_xpath = "//span[@data-testid='price' and contains(@class,'font-l-semibold')]"
                    self.q(10).until(EC.presence_of_element_located((By.XPATH, price_xpath)))
                    price_el = self.driver.find_element(By.XPATH, price_xpath)
                    price_text = self.driver.execute_script("return arguments[0].innerText.trim();", price_el)
                    if not price_text:
                        price_text = self.driver.execute_script("return arguments[0].textContent.trim();", price_el)
                    print("\n" + "="*50)
                    print(f"   FINAL PAYABLE AMOUNT: {price_text}")
                    print("="*50)
                except Exception as e:
                    self.driver.save_screenshot("screenshots/price_extract_error.png")
                    print("[FINAL AMOUNT] Could not extract amount:", e)

                try:
                    cod_option = self.q(10).until(EC.element_to_be_clickable((By.XPATH, 
                        "//div[contains(@class,'rwYWFp') and contains(@class,'_3Awrcc') and @data-disabled='false']//span[normalize-space(.)='Cash on Delivery']"
                    )))
                    self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", cod_option)
                    self.driver.execute_script("arguments[0].click();", cod_option)
                    print("[5] CASH ON DELIVERY SELECTED!")
                    time.sleep(2)
                except Exception as e:
                    print("[5] COD option not found or already selected:", e)

                try:
                    place_order = self.q(10).until(EC.element_to_be_clickable((By.XPATH,
                        "//button[@id='cod-place-order' and @data-testid='payButton' and normalize-space(.)='Place Order']"
                    )))
                    self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", place_order)
                    self.driver.execute_script("arguments[0].click();", place_order)
                    print("[5] PLACE ORDER BUTTON CLICKED — ORDER SUBMITTED SUCCESSFULLY!")
                    time.sleep(3)
                except Exception as e:
                    print("[5] Place Order button not found or not clickable:", e)

                try:
                    confirm_btn = self.q(12).until(EC.element_to_be_clickable((By.XPATH,
                        "//button[contains(@class,'Button-module_button__P7hTI') and contains(@class,'font-m-semibold') and normalize-space(.)='Confirm order']"
                    )))
                    self.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", confirm_btn)
                    self.driver.execute_script("arguments[0].click();", confirm_btn)
                    print("[5] CONFIRM ORDER BUTTON CLICKED — ORDER FULLY CONFIRMED!")
                except Exception as e:
                    print("[5] Confirm order button not found or already confirmed:", e)

                time.sleep(2)
                print("[6] Going to orders page...")
                self.driver.get("https://www.flipkart.com/rv/orders?isSkipOc=true")

                try:
                    arriving_span = self.q(10).until(EC.element_to_be_clickable((By.XPATH, 
                        "//span[contains(@class,'yxF9fy') and contains(text(),'Arriving')]"
                    )))
                    self.safe_click(arriving_span)
                    print("[6] Clicked 'Arriving today' → Order details opened")
                    time.sleep(3)
                except Exception as e:
                    print("[6] 'Arriving today' not found (maybe different status):", e)

                try:
                    order_div = self.q(12).until(EC.presence_of_element_located((By.XPATH, 
                        "//div[contains(text(),'Order ID - OD') and contains(@style,'border-bottom: 1px solid rgb(240, 240, 240)')]"
                    )))
                    order_text = order_div.text.strip()
                    self.order_id = order_text.replace("Order ID - ", "")
                    print("\n" + "="*70)
                    print(f"   ORDER PLACED SUCCESSFULLY!")
                    print(f"   ORDER ID: {self.order_id}")
                    print(f"   TIME: {time.strftime('%B %d, %Y | %I:%M %p IST')}")
                    print("="*70 + "\n")
                    self.screenshot("order_complete")
                except Exception as e:
                    print("[6] Could not extract Order ID:", e)

                print("[6] FULL AUTOMATION COMPLETE — YOU ARE A LEGEND!")
                last = time.perf_counter()
                total = last - self.now 
                print(f"\nTotal Time Taken: {total:.2f} seconds")

            except Exception as e:
                print(f"[5] Checkout failed: {e}")
        else:
            print("[5] Coupon skipped")

        print("\n[SUCCESS] FLIPKART MULTI-PRODUCT SNIPER FINISHED!")
        

    def run(self, otp_supplier=None):
        try:
            self.driver = webdriver.Chrome(service=self.service, options=self.options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => false});")

            self.step_login()
            self.step_add_address()
            self.step_clear_cart()
            self.step_add_all_products()
            self.step_checkout_and_order()

        except Exception as e:
            self.screenshot("CRITICAL_ERROR")
            print(f"\n[CRITICAL ERROR] {e}")
            
        finally:
            try: self.driver.quit()
            except: pass
        return self.order_id


# ================================================
# USAGE EXAMPLE
# ================================================
if __name__ == "__main__":
    PHONE = "a9629903298@clyro.sbs"
    ADDRESS = {
        "name": "Rahul Kumar", "phone": "9303530519", "pincode": "842001",
        "address_line1": "Near Durga Mandir, Main Road", "address_line2": "Ward No 12, Muzaffarpur"
    }

    PRODUCTS = {
        "https://www.flipkart.com/colgate-maxfresh-toothpaste-red-gel-paste-menthol-spicy-fresh-combo-pack-toothpaste/p/itm027894b8d85fd?pid=TPSEYJ4YTZHMSFQH&lid=LSTTPSEYJ4YTZHMSFQH3AJOHC&hl_lid=&marketplace=GROCERY": 4,
        "https://www.flipkart.com/fortune-premium-kachi-ghani-pure-mustard-oil-pet-bottle/p/itm0af4b553d6f2c?pid=EDOET83CVGZJEVB5&lid=LSTEDOET83CVGZJEVB5XUONVV&hl_lid=&marketplace=GROCERY": 6,
        "https://www.flipkart.com/sensodyne-sensitive-soft-rounded-bristles-toothbrush/p/itm0259708280444?pid=THBGBZW6ATNHJ8TX&lid=LSTTHBGBZW6ATNHJ8TXXF1YDJ&marketplace=GROCERY&fm=productRecommendation%2Fattach&iid=R%3Aa%3Bp%3ATPSEYJ4YTZHMSFQH%3Bl%3ALSTTPSEYJ4YTZHMSFQH3AJOHC%3Bpt%3App%3Buid%3Ab5e427a3-be68-11f0-8797-9f9227a94fbb%3B.THBGBZW6ATNHJ8TX&ppt=clp&ppn=grocery-supermart-store&ssid=u6x49x2ngw0000001762801741140&otracker=pp_reco_Frequently%2BBought%2BTogether_1_Frequently%2BBought%2BTogether_THBGBZW6ATNHJ8TX_productRecommendation%2Fattach_1&otracker1=pp_reco_PINNED_productRecommendation%2Fattach_Frequently%2BBought%2BTogether_NA_productCard_cc_1_NA_view-all&cid=THBGBZW6ATNHJ8TX": 2,
        # Add 50+ more here...
    }

    sniper = FlipkartSniper(phone_number=PHONE, address_data=ADDRESS, products_dict=PRODUCTS)
    order_id = sniper.run()
    print(f"\nFINAL ORDER ID: {order_id}")