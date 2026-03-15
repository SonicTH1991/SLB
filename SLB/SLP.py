import requests
import random
import string
import threading
import time
import sys
import os
import json
from colorama import Fore, Style, init

init(autoreset=True)

class LinkBruter:
    def __init__(self):
        self.config_file = "config.json"
        self.load_settings()
        
        self.target_url = "https://gofile.io/d/"
        self.api_url = "https://api.gofile.io/getContents?contentId="
        self.valid_proxies = []
        self.found_count = 0
        self.checked_count = 0
        self.is_running = False
        self.chars = string.ascii_letters + string.digits
        self.lock = threading.Lock()
        self.proxy_file = "proxies.txt"

    def load_settings(self):
        default = {"path_len": 6, "threads": 50, "proxy_type": "http", "check_method": "target"}
        if os.path.exists(self.config_file):
            with open(self.config_file, "r") as f:
                try:
                    self.settings = {**default, **json.load(f)}
                except:
                    self.settings = default
        else:
            self.settings = default

    def save_settings(self):
        with open(self.config_file, "w") as f:
            json.dump(self.settings, f)

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def log(self, tag, message, color=Fore.WHITE):
        with self.lock:
            print(f"\n{Style.BRIGHT}[{color}{tag}{Style.RESET_ALL}] {message}")

    def fetch_proxies(self):
        self.clear_screen()
        p_type = self.settings["proxy_type"]
        api_url = f"https://api.proxyscrape.com/v2/?request=displayproxies&protocol={p_type}&timeout=10000&country=all&ssl=all&anonymity=all"
        
        try:
            r = requests.get(api_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
            if r.status_code == 200 and len(r.text) > 5:
                raw = [p.strip() for p in r.text.splitlines() if ":" in p]
                self.log("*", f"Проверка {len(raw)} прокси через Gofile API...", Fore.YELLOW)
                self._mass_check(raw)
            else:
                self.log("!", "Ошибка получения списка.", Fore.RED)
                time.sleep(2)
        except Exception as e:
            self.log("!", f"Ошибка: {e}", Fore.RED)

    def _mass_check(self, proxy_list):
        self.valid_proxies = []
        threads = []
        # Проверяем пачкой по 100 потоков
        for p in proxy_list[:800]:
            t = threading.Thread(target=self._check_proxy_worker, args=(p,))
            t.start()
            threads.append(t)
            if len(threads) >= 100:
                for t in threads: t.join()
                threads = []
        for t in threads: t.join()
        
        if self.valid_proxies:
            with open(self.proxy_file, "w") as f:
                for p in self.valid_proxies: f.write(f"{p}\n")
            self.log("OK", f"Рабочих (для Gofile): {len(self.valid_proxies)}", Fore.CYAN)
        time.sleep(1)

    def _check_proxy_worker(self, proxy):
        p_type = self.settings["proxy_type"]
        # Тестируем прокси именно на API Gofile
        test_url = "https://api.gofile.io/getContents?contentId=test" 
        px = {"http": f"{p_type}://{proxy}", "https": f"{p_type}://{proxy}"}
        try:
            # Если прокси живой, API ответит либо 200, либо 404, но не таймаутом
            r = requests.get(test_url, proxies=px, timeout=5)
            if r.status_code == 200 or r.status_code == 404:
                with self.lock: self.valid_proxies.append(proxy)
        except: pass

    def _brute_worker(self):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/110.0.0.0 Safari/537.36',
            'Origin': 'https://gofile.io',
            'Referer': 'https://gofile.io/'
        }
        while self.is_running:
            path = ''.join(random.choice(self.chars) for _ in range(self.settings["path_len"]))
            # Используем API для моментальной проверки существования
            api_check_url = f"{self.api_url}{path}"
            p_type = self.settings["proxy_type"]
            
            proxy = random.choice(self.valid_proxies) if self.valid_proxies else None
            px = {"http": f"{p_type}://{proxy}", "https": f"{p_type}://{proxy}"} if proxy else None

            try:
                resp = requests.get(api_check_url, headers=headers, proxies=px, timeout=6)
                with self.lock:
                    self.checked_count += 1
                    
                    if resp.status_code == 200:
                        data = resp.json()
                        # Если статус "ok", папка существует и доступна
                        if data.get("status") == "ok":
                            self.found_count += 1
                            full_url = f"{self.target_url}{path}"
                            print(f"\n{Fore.GREEN}[FOUND] {full_url}{Style.RESET_ALL}")
                            with open("valid_links.txt", "a") as f:
                                f.write(f"{full_url}\n")
            except:
                continue

    def _monitor(self):
        start_time = time.time()
        while self.is_running:
            elapsed = time.time() - start_time
            speed = self.checked_count / elapsed if elapsed > 0 else 0
            status = (f"\r{Fore.YELLOW} SPEED: {speed:.1f} r/s | "
                      f"{Fore.CYAN}CHECKED: {self.checked_count} | "
                      f"{Fore.GREEN}FOUND: {self.found_count} | "
                      f"{Fore.WHITE}PX: {len(self.valid_proxies)}{Style.RESET_ALL}")
            sys.stdout.write(status)
            sys.stdout.flush()
            time.sleep(0.1)

    def start(self):
        if not self.valid_proxies and os.path.exists(self.proxy_file):
            with open(self.proxy_file, "r") as f:
                self.valid_proxies = [l.strip() for l in f.readlines() if ":" in l]
            
        if not self.valid_proxies:
            self.log("!", "Нет прокси! Сначала пункт 4.", Fore.RED)
            time.sleep(2)
            return
        
        self.clear_screen()
        self.is_running = True
        self.checked_count = 0
        for _ in range(self.settings["threads"]):
            threading.Thread(target=self._brute_worker, daemon=True).start()
        threading.Thread(target=self._monitor, daemon=True).start()
        
        input(f"{Fore.MAGENTA}РАБОТАЕТ. Enter - Стоп.{Style.RESET_ALL}\n")
        self.is_running = False

    def menu(self):
        while True:
            self.clear_screen()
            s = self.settings
            print(f"""
{Fore.CYAN}╔════════════════════════════════════════════════════════════╗
{Fore.WHITE}  GOFILE BRUTE v3.0 - API Check Edition
{Fore.CYAN}╠════════════════════════════════════════════════════════════╝
{Fore.CYAN}║ {Fore.WHITE}1. Потоки/Длина: {Fore.YELLOW}{s['threads']}/{s['path_len']}
{Fore.CYAN}║ {Fore.WHITE}2. {Fore.GREEN}ПУСК (Проверка через API)
{Fore.CYAN}║ {Fore.WHITE}3. Протокол: {Fore.MAGENTA}{s['proxy_type'].upper()}
{Fore.CYAN}║ {Fore.WHITE}4. {Fore.BLUE}Обновить прокси {Fore.WHITE}(Тест через Gofile)
{Fore.CYAN}║ {Fore.WHITE}0. Выход
{Fore.CYAN}╚════════════════════════════════════════════════════════════╝""")
            
            cmd = input(f"{Fore.CYAN} Выберите пункт > {Style.RESET_ALL}")

            if cmd == '1':
                self.settings["path_len"] = int(input("Длина ID: "))
                self.settings["threads"] = int(input("Потоки: "))
                self.save_settings()
            elif cmd == '2':
                self.start()
            elif cmd == '3':
                t = {"1": "http", "2": "socks4", "3": "socks5"}
                print("1.HTTP 2.SOCKS4 3.SOCKS5")
                self.settings["proxy_type"] = t.get(input(": "), "http")
                self.save_settings()
            elif cmd == '4':
                self.fetch_proxies()
            elif cmd == '0': break

if __name__ == "__main__":
    app = LinkBruter()
    app.menu()