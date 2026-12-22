import json
import urllib.request
import urllib.error


IP_API_URL = "https://ipapi.co/json/"


def _http_get_json(url, timeout=10):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "CiefpAIAssistant/0.1"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_geolocation():
    """Vraća dict sa geolokacijskim podacima preko ipapi.co."""
    try:
        data = _http_get_json(IP_API_URL)
    except urllib.error.HTTPError as e:
        return {"error": "HTTP error: " + str(e)}
    except Exception as e:
        return {"error": "Network error: " + str(e)}

    return {
        "ip": data.get("ip"),
        "city": data.get("city"),
        "region": data.get("region"),
        "country": data.get("country_name"),
        "country_code": data.get("country_code"),
        "postal": data.get("postal"),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "timezone": data.get("timezone"),
        "isp": data.get("org"),
        "asn": data.get("asn"),
    }


def format_geolocation():
    """Formatiran tekst za AI."""
    g = get_geolocation()
    if "error" in g:
        return "Geolocation error: " + g["error"]

    lines = ["=== Geolocation ===", ""]
    lines.append("IP: " + str(g.get("ip", "N/A")))
    lines.append("City: " + str(g.get("city", "N/A")))
    lines.append("Region: " + str(g.get("region", "N/A")))
    lines.append("Country: " + str(g.get("country", "N/A")))
    lines.append("Postal: " + str(g.get("postal", "N/A")))
    lines.append("Latitude: " + str(g.get("latitude", "N/A")))
    lines.append("Longitude: " + str(g.get("longitude", "N/A")))
    lines.append("Timezone: " + str(g.get("timezone", "N/A")))
    lines.append("ISP: " + str(g.get("isp", "N/A")))
    lines.append("ASN: " + str(g.get("asn", "N/A")))
    return "\n".join(lines)