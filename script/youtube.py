from urllib.parse import urlparse
import requests
import subprocess
import requests
import random
import time
import sys
import os


VIDEO_ID = os.getenv("VIDEO_ID")
QUALITY = os.getenv("QUALITY")
FAV_PROXY = os.getenv("FAV_PROXY")
START_TIME = os.getenv("START_TIME")
END_TIME = os.getenv("END_TIME")
MODE = os.getenv("MODE")
USE_PROXY = os.getenv("USE_PROXY").lower() == "true"
COMPRESS = os.getenv("COMPRESS").lower() == "true"
PROXY_URL = "https://raw.githubusercontent.com/proxygenerator1/ProxyGenerator/refs/heads/main/ForSites/youtube.com/socks5.txt"


def fetch_proxies(url):
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.text.splitlines()
    except requests.RequestException as e:
        print(f"Failed to fetch proxies: {e}")
        return []


def download_video(url, proxies):
    is_section = START_TIME != "00:00" or END_TIME != "00:00"

    for proxy in proxies:
        try:
            command = []

            if USE_PROXY:
                print(f"Trying proxy: {proxy}")

                ip, port = (lambda u: (u.hostname, u.port))(urlparse("socks5://"+proxy))
                set_proxy(ip, port)

                command.append('proxychains4')
            

            command.extend([
                'yt-dlp',
                '--retries', '0',
                '--extractor-retries', '0',
                '-f', f'bv[height<={QUALITY}]+ba/b[height<={QUALITY}]' if MODE == "Video" else 'bestaudio',
                '--ignore-errors',
                '--remote-components', 'ejs:npm',
            ])

            if is_section:
                command.append('--download-sections')
                command.append(f'*{START_TIME}-{END_TIME}')
            if MODE == "Audio":
                command.append('-x')
                command.append('--audio-format')
                command.append('mp3')
            command.append(url)
            
            # Execute the command
            print("Executing Command...")
            process = subprocess.run(command, check=True, capture_output=False)
            print("Download successful!")

            time.sleep(2)

            output_file = find_output_file()
            print(f"Output file: {output_file}")

            if COMPRESS:
                compress_and_split(output_file)

            return True
        except Exception as e:
            print(f"An unexpected error occurred: {e}")

        if not USE_PROXY:
            break

    print("All proxies failed.")
    return False


def set_proxy(ip, port):
    print(ip)
    print(port)
    os.system("echo '' > /etc/proxychains4.conf")

    os.system("echo 'strict_chain' >> /etc/proxychains4.conf")
    os.system("echo 'quiet_mode' >> /etc/proxychains4.conf")
    os.system("echo 'proxy_dns' >> /etc/proxychains4.conf")
    os.system("echo 'remote_dns_subnet 224' >> /etc/proxychains4.conf")
    os.system("echo 'tcp_read_time_out 15000' >> /etc/proxychains4.conf")
    os.system("echo 'tcp_connect_time_out 8000' >> /etc/proxychains4.conf")

    os.system("echo '[ProxyList]' >> /etc/proxychains4.conf")
    os.system(f"echo 'socks5 {ip} {port}' >> /etc/proxychains4.conf")


def find_output_file():
    webm_files = [f for f in os.listdir('.') if f.endswith('.webm')]
    mp4_files = [f for f in os.listdir('.') if f.endswith('.mp4')]
    mkv_files = [f for f in os.listdir('.') if f.endswith('.mkv')]
    mp3_files = [f for f in os.listdir('.') if f.endswith('.mp3')]

    if MODE == "Video" and webm_files:
        latest_webm = max(webm_files, key=os.path.getmtime)
        return latest_webm
    elif MODE == "Video" and mp4_files:
        latest_mp4 = max(mp4_files, key=os.path.getmtime)
        return latest_mp4
    elif MODE == "Video" and mkv_files:
        latest_mkv = max(mkv_files, key=os.path.getmtime)
        return latest_mkv
    elif MODE == "Audio" and mp3_files:
        latest_mp3 = max(mp3_files, key=os.path.getmtime)
        return latest_mp3
    else:
        print("No .webm or .mp4 files found — aborting compression.")
        return None


def compress_and_split(file_path):
    """Compress file to .tar.xz and split if larger than 24 MB."""
    tar_file = f"{file_path}.tar.xz"
    print("Compressing...")
    subprocess.run(['tar', '-cJf', tar_file, file_path], check=True)

    # Delete the main file to save space
    os.system(f'rm -f "{file_path}"')
    
    size = os.path.getsize(tar_file)
    if size > 24 * 1024 * 1024:  # 24 MB
        print(f"File size {size} bytes exceeds 24 MB — splitting...")
        subprocess.run(['split', '-b', '24M', tar_file, f"{tar_file}.part."], check=True)
        os.system(f'rm -f "{tar_file}"')
        print("Split parts created successfully.")
    else:
        print(f"Compressed file created: {tar_file} ({size} bytes)")


if __name__ == "__main__":
    proxy_list = fetch_proxies(PROXY_URL)
    if not proxy_list:
        print("No proxies available. Exiting.")
        sys.exit(1)
    random.shuffle(proxy_list)

    if FAV_PROXY:
        proxy_list = [FAV_PROXY, *proxy_list]

    download_video(VIDEO_ID, proxy_list)
