import argparse
import re
import json
import time
import urllib3
import cloudscraper
from concurrent.futures import ThreadPoolExecutor, as_completed
from colorama import init, Fore, Style

# Inisialisasi colorama
init(autoreset=True)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Global scraper for thread safety (Cloudscraper is generally thread-safe)
scraper = cloudscraper.create_scraper(
    browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False}
)

# PERBAIKAN: Menggunakan 'rf' (raw string) untuk menghindari SyntaxWarning
BANNER = rf"""{Fore.CYAN}{Style.BRIGHT}
  ______     _______     ____  _____  _    _ _   _ _____ _   _ 
 / ___\ \   / / ____|   |___ \|___ / | |  | | \ | |_   _| | | |
| |    \ \ / /|  _| _____ __) | |_ \ | |__| |  \| | | | | |_| |
| |___  \ V / | |__|_____/ __/ ___) ||  __  | |\  | | | |  _  |
 \____|  \_/  |_____|   |_____|____/ |_|  |_|_| \_| |_| |_| |_|
{Style.RESET_ALL}{Fore.YELLOW}[+] CVE-2026-125812 Scanner V2 (Anti-False Positive)
{Fore.WHITE}[*] Menggunakan Cloudscraper + Cache Bypass
{Fore.WHITE}-------------------------------------------------------------{Style.RESET_ALL}
"""

def check_target(url):
    try:
        if not url.startswith("http"):
            url = "https://" + url
        url = url.rstrip("/")

        # Bypass cache dengan timestamp
        cache_buster = int(time.time())
        req_url = f"{url}/?nocache={cache_buster}"

        r = scraper.get(req_url, timeout=15)
        if r.status_code != 200:
            return None
        
        html = r.text

        # 1. Cek Plugin WP Rocket
        if "wp-rocket/" not in html and "wp-rocket.min.js" not in html:
            return None

        # 2. Cek Data Beacon
        match = re.search(r'rocket_beacon_data\s*=\s*(\{.*?\});', html, re.DOTALL)
        if not match:
            return None
        
        beacon_str = match.group(1)

        # 3. Cek Fitur "preload_fonts" (Kunci Kerentanan)
        if '"preload_fonts"' not in beacon_str:
            return None # Fitur mati, bukan target yang valid

        # 4. Ekstraksi Nonce
        nonce_match = re.search(r'"nonce"\s*:\s*"([a-zA-Z0-9]+)"', beacon_str)
        if not nonce_match:
            return None
        nonce = nonce_match.group(1)

        # 5. Ekstraksi Versi
        version_match = re.search(r'wp-rocket/(?:assets/)?.*?[?&]ver=([0-9.]+)', html)
        version_str = version_match.group(1) if version_match else "Unknown"

        return {
            "url": url,
            "version": version_str,
            "nonce": nonce
        }

    except Exception:
        return None

def main():
    parser = argparse.ArgumentParser(description="Scanner V2 CVE-2026-125812")
    parser.add_argument("-f", "--file", required=True, help="File list URL")
    parser.add_argument("-c", "--concurrency", type=int, default=20, help="Concurrency threads (default 20)")
    parser.add_argument("-o", "--output", default="real_hits.txt", help="File output")
    args = parser.parse_args()

    with open(args.file, "r") as f:
        targets = [line.strip() for line in f if line.strip()]

    print(BANNER)
    print(f"{Fore.WHITE}[*] Memindai {len(targets)} target dengan {args.concurrency} threads...")
    print(f"{Fore.WHITE}[*] Hanya target dengan fitur 'preload_fonts' aktif yang akan ditandai.\n")

    hits = 0
    with open(args.output, "w") as outfile:
        outfile.write("# Hasil Scan V2 (Anti-False Positive)\n")

    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = {executor.submit(check_target, url): url for url in targets}
        
        for i, future in enumerate(as_completed(futures), 1):
            result = future.result()
            if result:
                hits += 1
                print(f"\n{Fore.GREEN}[!!!] VULNERABLE FOUND: {Style.RESET_ALL}{result['url']}")
                print(f"  ├─ Version : {Fore.YELLOW}{result['version']}{Style.RESET_ALL}")
                print(f"  └─ Nonce   : {Fore.MAGENTA}{result['nonce']}{Style.RESET_ALL}")
                
                # Simpan langsung ke file
                with open(args.output, "a") as outfile:
                    outfile.write(f"{result['url']} | Ver: {result['version']} | Nonce: {result['nonce']}\n")

            # Print progress setiap 10 target
            if i % 10 == 0 or i == len(targets):
                print(f"\r{Fore.CYAN}[*] Progress: {i}/{len(targets)} target...{Style.RESET_ALL}", end="", flush=True)

    print(f"\n\n{Fore.WHITE}-------------------------------------------------------------")
    print(f"{Fore.GREEN}[+] Scan Selesai! Total Rentan: {hits}")
    print(f"[*] Hasil disimpan di: {args.output}")
    print(f"{Fore.WHITE}-------------------------------------------------------------")

if __name__ == "__main__":
    main()
