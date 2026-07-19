import requests

base_url = "https://mimixd.app/images/render/pic/"
extensions = [".png"]

print("Checking Numeric URLs...", flush=True)
for i in range(30):
    for ext in extensions:
        # Check plain number and padded
        filenames = [f"{i}{ext}", f"{i:02d}{ext}", f"rank_{i}{ext}", f"rank_{i:02d}{ext}", f"icon_rank_{i:02d}{ext}"]
        for filename in filenames:
            url = base_url + filename
            try:
                r = requests.head(url, timeout=0.5)
                if r.status_code == 200:
                    print(f"FOUND: {url}", flush=True)
            except:
                pass
print("Done.", flush=True)
