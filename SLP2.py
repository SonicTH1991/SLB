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
        self.valid_proxies = []
        self.found_count = 0
        self.checked_count = 0
        self.is_running = False
        self.chars = string.ascii_letters + string.digits
        self.lock = threading.Lock()
        self.proxy_file = "proxies.txt"

    def load_settings(self):
        default = {"path_len": 6, "threads": 50, "proxy_type": "http"}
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
        
        # Ссылки на GitHub репозиторий с обновляемыми прокси
        proxy_sources = {
            "http": "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/http.txt",
            "socks4": "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/socks4.txt",
            "socks5": "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/socks5.txt"
        }
        
        url = proxy_sources.get(p_type, proxy_sources["http"])
        
        try:
            self.log("*", f"Загрузка {p_type.upper()} прокси с GitHub...", Fore.BLUE)
            r = requests.get(url, timeout=15)
            if r.status_code == 200 and len(r.text) > 10:
                raw = [p.strip() for p in r.text.splitlines() if ":" in p]
                self.log("*", f"Проверка {len(raw)} прокси через Gofile...", Fore.YELLOW)
                self._mass_check(raw)
            else:
                self.log("!", "Не удалось загрузить прокси с GitHub.", Fore.RED)
                time.sleep(2)
        except Exception as e:
            self.log("!", f"Ошибка сети: {e}", Fore.RED)

    def _mass_check(self, proxy_list):
        self.valid_proxies = []
        threads = []
        # Проверяем первые 600 штук для баланса скорости и качества
        for p in proxy_list[:600]:
            t = threading.Thread(target=self._check_proxy_worker, args=(p,))
            t.daemon = True
            t.start()
            threads.append(t)
            if len(threads) >= 100:
                for t in threads: t.join()
                threads = []
        for t in threads: t.join()
        
        if self.valid_proxies:
            with open(self.proxy_file, "w") as f:
                for p in self.valid_proxies: f.write(f"{p}\n")
            self.log("OK", f"Рабочих для Gofile: {len(self.valid_proxies)}", Fore.CYAN)
        else:
            self.log("!", "Ни один прокси не прошел проверку Gofile.", Fore.RED)
        time.sleep(2)

    def _check_proxy_worker(self, proxy):
        p_type = self.settings["proxy_type"]
        test_url = "https://gofile.io/" 
        px = {"http": f"{p_type}://{proxy}", "https": f"{p_type}://{proxy}"}
        try:
            r = requests.get(test_url, proxies=px, timeout=5)
            if r.status_code == 200:
                with self.lock: self.valid_proxies.append(proxy)
        except: pass

    def _brute_worker(self):
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        }
        
        while self.is_running:
            path = ''.join(random.choice(self.chars) for _ in range(self.settings["path_len"]))
            url = f"{self.target_url}{path}"
            p_type = self.settings["proxy_type"]
            
            proxy = random.choice(self.valid_proxies) if self.valid_proxies else None
            px = {"http": f"{p_type}://{proxy}", "https": f"{p_type}://{proxy}"} if proxy else None

            try:
                resp = requests.get(url, headers=headers, proxies=px, timeout=8)
                
                with self.lock:
                    self.checked_count += 1
                    
                    # Жесткий фильтр: 200 OK + нет текста ошибки + размер более 10кб
                    if resp.status_code == 200:
                        if "This content does not exist" not in resp.text and len(resp.text) > 10000:
                            self.found_count += 1
                            print(f"\n{Fore.GREEN}[FOUND] {url} | Size: {len(resp.text)}{Style.RESET_ALL}")
                            with open("valid_links.txt", "a") as f:
                                f.write(f"{url}\n")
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
            self.log("!", "Нет живых прокси! Сначала пункт 4.", Fore.RED)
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
{Fore.WHITE}  GOFILE BRUTE v3.2 - Final Web Edition
{Fore.CYAN}╠════════════════════════════════════════════════════════════╝
{Fore.CYAN}║ {Fore.WHITE}1. Потоки/Длина: {Fore.YELLOW}{s['threads']}/{s['path_len']}
{Fore.CYAN}║ {Fore.WHITE}2. {Fore.GREEN}ПУСК (Поиск через фильтр контента)
{Fore.CYAN}║ {Fore.WHITE}3. Протокол: {Fore.MAGENTA}{s['proxy_type'].upper()}
{Fore.CYAN}║ {Fore.WHITE}4. {Fore.BLUE}Обновить прокси {Fore.WHITE}(GitHub + Gofile Test)
{Fore.CYAN}║ {Fore.WHITE}0. Выход
{Fore.CYAN}╚════════════════════════════════════════════════════════════╝""")
            
            cmd = input(f"{Fore.CYAN} Выберите пункт > {Style.RESET_ALL}")

            if cmd == '1':
                self.settings["path_len"] = int(input("Длина ID (рекомендуется 6): "))
                self.settings["threads"] = int(input("Потоки: "))
                self.save_settings()
            elif cmd == '2':
                self.start()
            elif cmd == '3':
                print(f"\n{Fore.WHITE}Выберите протокол:")
                print("1. HTTP/HTTPS")
                print("2. SOCKS4")
                print("3. SOCKS5")
                t = {"1": "http", "2": "socks4", "3": "socks5"}
                self.settings["proxy_type"] = t.get(input(": "), "http")
                self.save_settings()
            elif cmd == '4':
                self.fetch_proxies()
            elif cmd == '0': break

if __name__ == "__main__":
    app = LinkBruter()
    app.menu()