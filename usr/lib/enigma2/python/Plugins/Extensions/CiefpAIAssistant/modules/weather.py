import json
import urllib.request
import urllib.parse
import urllib.error


GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
IP_URL = "https://ipapi.co/json/"

WMO_CODES = {
    0: "Vedro",
    1: "Pretežno vedro",
    2: "Delimično oblačno",
    3: "Oblačno",
    45: "Magla",
    48: "Magla sa injem",
    51: "Slaba rosulja",
    53: "Rosulja",
    55: "Jaka rosulja",
    56: "Slaba ledena rosulja",
    57: "Jaka ledena rosulja",
    61: "Slaba kiša",
    63: "Kiša",
    65: "Jaka kiša",
    66: "Slaba ledena kiša",
    67: "Jaka ledena kiša",
    71: "Slab sneg",
    73: "Sneg",
    75: "Jak sneg",
    77: "Snežne pahulje",
    80: "Slabi pljuskovi",
    81: "Pljuskovi",
    82: "Jaki pljuskovi",
    85: "Slabi snežni pljuskovi",
    86: "Jaki snežni pljuskovi",
    95: "Grmljavina",
    96: "Grmljavina sa gradom",
    99: "Jaka grmljavina sa gradom",
}


def _http_get_json(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "CiefpAIAssistant/0.1"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _detect_location_by_ip():
    """Vraća (city, lat, lon) preko IP geolokacije ili None."""
    try:
        data = _http_get_json(IP_URL)
        city = data.get("city") or data.get("region") or ""
        lat = data.get("latitude")
        lon = data.get("longitude")
        if lat is not None and lon is not None:
            return city, float(lat), float(lon)
    except Exception:
        pass
    return None


def _geocode(city):
    """Vraća (name, lat, lon) za zadati grad ili None."""
    try:
        q = urllib.parse.quote(city)
        url = GEOCODE_URL + "?name=" + q + "&count=1&language=sr&format=json"
        data = _http_get_json(url)
        results = data.get("results") or []
        if not results:
            return None
        r = results[0]
        return (
            r.get("name", city),
            float(r.get("latitude")),
            float(r.get("longitude")),
        )
    except Exception:
        return None


def _resolve_location(location=None):
    """
    Redosled:
    1) eksplicitno zadat grad
    2) IP geolokacija
    Vraća (display_name, lat, lon).
    """
    if location:
        geo = _geocode(location)
        if geo:
            return geo
        # ako geocoding ne uspe, probaj IP
        ip = _detect_location_by_ip()
        if ip:
            return ip
        return None

    ip = _detect_location_by_ip()
    if ip:
        return ip

    # poslednji fallback: Beograd
    geo = _geocode("Belgrade")
    if geo:
        return geo
    return None


def get_weather(location=None, days=1):
    """
    Vraća dict sa prognozom.
    days: 1 = danas + sutra (current + daily), max 7.
    """
    loc = _resolve_location(location)
    if not loc:
        return {"error": "Could not determine location."}

    name, lat, lon = loc
    days = max(1, min(int(days or 1), 7))

    params = (
        "?latitude=" + str(lat) +
        "&longitude=" + str(lon) +
        "&current=temperature_2m,relative_humidity_2m,"
        "apparent_temperature,weather_code,wind_speed_10m" +
        "&daily=weather_code,temperature_2m_max,"
        "temperature_2m_min,precipitation_probability_max" +
        "&timezone=auto&forecast_days=" + str(days + 1)
    )

    try:
        data = _http_get_json(FORECAST_URL + params)
    except urllib.error.HTTPError as e:
        return {"error": "HTTP error: " + str(e)}
    except Exception as e:
        return {"error": "Network error: " + str(e)}

    current = data.get("current", {})
    daily = data.get("daily", {})

    result = {
        "location": name,
        "latitude": lat,
        "longitude": lon,
        "current": {
            "temperature": current.get("temperature_2m"),
            "feels_like": current.get("apparent_temperature"),
            "humidity": current.get("relative_humidity_2m"),
            "wind": current.get("wind_speed_10m"),
            "code": current.get("weather_code"),
            "description": WMO_CODES.get(
                current.get("weather_code"), "Nepoznato"
            ),
        },
        "daily": [],
    }

    dates = daily.get("time", [])
    codes = daily.get("weather_code", [])
    tmax = daily.get("temperature_2m_max", [])
    tmin = daily.get("temperature_2m_min", [])
    precip = daily.get("precipitation_probability_max", [])

    for i in range(len(dates)):
        result["daily"].append({
            "date": dates[i],
            "code": codes[i] if i < len(codes) else None,
            "description": WMO_CODES.get(
                codes[i] if i < len(codes) else None, "Nepoznato"
            ),
            "tmax": tmax[i] if i < len(tmax) else None,
            "tmin": tmin[i] if i < len(tmin) else None,
            "precip": precip[i] if i < len(precip) else None,
        })

    return result


def format_weather(location=None, days=1):
    """Formatiran tekst za AI / prikaz."""
    w = get_weather(location=location, days=days)
    if "error" in w:
        return "Weather error: " + w["error"]

    lines = []
    lines.append("=== Weather: " + w["location"] + " ===")
    cur = w["current"]
    lines.append("")
    lines.append("Current:")
    lines.append("  Temperature: " + str(cur["temperature"]) + " °C")
    lines.append("  Feels like: " + str(cur["feels_like"]) + " °C")
    lines.append("  Humidity: " + str(cur["humidity"]) + " %")
    lines.append("  Wind: " + str(cur["wind"]) + " km/h")
    lines.append("  Condition: " + str(cur["description"]))
    lines.append("")

    if w["daily"]:
        lines.append("Daily forecast:")
        for d in w["daily"]:
            lines.append(
                "  {0}: {1}, min {2}°C, max {3}°C, "
                "precip {4}%".format(
                    d["date"],
                    d["description"],
                    d["tmin"],
                    d["tmax"],
                    d["precip"],
                )
            )
    return "\n".join(lines)