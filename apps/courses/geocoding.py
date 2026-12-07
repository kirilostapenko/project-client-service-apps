import hashlib
import os
import math
import requests
from django.core.cache import cache


class ExternalGeocodingService:
    BASE_URL = "https://api.geoapify.com/v1/geocode/search"

    @classmethod
    def geocode(cls, address):
        if not address or not address.strip():
            return None
        normalized = " ".join(address.split()).casefold()
        key = "geo:" + hashlib.sha256(normalized.encode()).hexdigest()
        cached = cache.get(key)
        if cached is not None:
            return cached or None
        api_key = os.getenv("GEOCODING_API_KEY")
        if not api_key:
            return None
        try:
            response = requests.get(cls.BASE_URL, params={"text": address.strip(),
                "apiKey": api_key, "format": "json", "limit": 1}, timeout=5)
            response.raise_for_status()
            results = response.json()["results"]
            if not isinstance(results, list):
                return None
            if not results:
                cache.set(key, {}, 600)
                return None
            lat, lon = float(results[0]["lat"]), float(results[0]["lon"])
            if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
                return None
            coords = {"lat": lat, "lon": lon}
            cache.set(key, coords, 3600)
            return coords
        except (requests.RequestException, ValueError, KeyError, TypeError, IndexError):
            return None
