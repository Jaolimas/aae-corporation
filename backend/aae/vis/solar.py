"""Posição do sol (algoritmo NOAA). Precisão melhor que 0,5 grau para datas atuais."""
import math
from datetime import datetime, timedelta, timezone


def position(lat: float, lon: float, when: datetime) -> tuple[float, float]:
    """(altura, azimute a partir do norte no sentido horário), em graus. `when` precisa de fuso."""
    t = when.astimezone(timezone.utc)
    jd = t.timestamp() / 86400 + 2440587.5
    c = (jd - 2451545) / 36525
    L = (280.46646 + c * (36000.76983 + c * 0.0003032)) % 360
    M = math.radians(357.52911 + c * (35999.05029 - 0.0001537 * c))
    e = 0.016708634 - c * 0.000042037
    C = math.sin(M) * (1.914602 - c * 0.004817) + math.sin(2 * M) * 0.019993 + math.sin(3 * M) * 0.000289
    om = math.radians(125.04 - 1934.136 * c)
    lam = math.radians(L + C - 0.00569 - 0.00478 * math.sin(om))
    eps = math.radians(23.439291 - 0.0130042 * c + 0.00256 * math.cos(om))
    dec = math.asin(math.sin(eps) * math.sin(lam))
    y, Lr = math.tan(eps / 2) ** 2, math.radians(L)
    eot = 4 * math.degrees(y * math.sin(2 * Lr) - 2 * e * math.sin(M) + 4 * e * y * math.sin(M) * math.cos(2 * Lr)
                           - 0.5 * y * y * math.sin(4 * Lr) - 1.25 * e * e * math.sin(2 * M))
    minutes = t.hour * 60 + t.minute + t.second / 60 + eot + 4 * lon
    ha = math.radians(minutes / 4 - 180)
    la = math.radians(lat)
    alt = math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha))
    az = math.atan2(-math.sin(ha), math.tan(dec) * math.cos(la) - math.sin(la) * math.cos(ha))
    return math.degrees(alt), math.degrees(az) % 360


def _solar_noon(lat, lon, day):
    base = datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc) - timedelta(minutes=4 * lon)
    return max((base + timedelta(minutes=m) for m in range(-30, 31)), key=lambda t: position(lat, lon, t)[0])


def day_study(lat: float, lon: float, day) -> dict:
    """Hora solar verdadeira: 12h é o ponto mais alto do sol."""
    noon = _solar_noon(lat, lon, day)
    rows = [{"solar_hour": h, "altitude": round(a, 1), "azimuth": round(z, 1)} for h in range(5, 20)
            for a, z in [position(lat, lon, noon + timedelta(hours=h - 12))] if a > 0]
    up = [m for m in range(-720, 721, 2) if position(lat, lon, noon + timedelta(minutes=m))[0] > -0.833]
    return {"date": f"{day:%Y-%m-%d}", "daylight_hours": round((up[-1] - up[0]) / 60, 1) if up else 0, "positions": rows}


def scene_suns(lat, lon, north_deg) -> dict:
    """Direções do sol para a cena (Y para cima). Sem localização, luz ilustrativa."""
    if None in (lat, lon, north_deg):
        return {"computed": False, "day": [0.5, 0.75, 0.45], "sunset": [-0.9, 0.16, 0.4], "night": [0.3, 0.8, -0.5]}
    noon = _solar_noon(lat, lon, datetime(2026, 3, 20))
    set_ = next((noon + timedelta(minutes=m) for m in range(0, 720, 2) if position(lat, lon, noon + timedelta(minutes=m))[0] < 0), noon + timedelta(hours=6))
    def vec(t):
        a, z = position(lat, lon, t)
        a, z = math.radians(max(a, 3)), math.radians(z + north_deg)
        return [round(math.cos(a) * math.sin(z), 4), round(math.sin(a), 4), round(-math.cos(a) * math.cos(z), 4)]
    return {"computed": True, "day": vec(noon - timedelta(hours=2)), "sunset": vec(set_ - timedelta(minutes=20)), "night": [0.3, 0.8, -0.5]}
