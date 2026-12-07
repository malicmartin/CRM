from urllib.parse import urlparse

def normalize_website(website):


    if not website:
        return None

    website = website.strip().lower()

    if not website.startswith(("http://", "https://")):
        website = "https://" + website

    parsed = urlparse(website)

    hostname = parsed.hostname

    if not hostname:
        return None

    if hostname.startswith("www."):
        hostname = hostname[4:]

    return hostname.rstrip(".")
