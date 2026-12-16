# Baja los precios de cierre (con dividendos reinvertidos) de cada canasta y empresa del Portafolio Oveja Negra.
# Fuente: Yahoo Finance (gratis, sin clave). Últimos 400 días: un dato por día. Antes, hasta 5 años: un dato por semana (viernes).
# Uso: python3 precios.py tickers.json precios.json
# Corre también solo, todos los días hábiles, en el repo de la calculadora (GitHub Actions, gratis).
import json, sys, time, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor

src, out = sys.argv[1], sys.argv[2]
TS = json.load(open(src))
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def bajar(t):
    for intento in range(3):
        try:
            out = {}
            # Yahoo a veces atrasa uno o dos días en el pedido de 5 años: se pide aparte el último mes y se suma.
            for rango in ('5y', '1mo'):
                u = 'https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=1d&events=div' % (t.replace('.', '-'), rango)
                r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))['chart']['result'][0]
                ts = r['timestamp']; ac = r['indicators']['adjclose'][0]['adjclose']
                out.update({dt.datetime.fromtimestamp(a, dt.timezone.utc).date().isoformat(): round(c, 3 if c < 20 else 2) for a, c in zip(ts, ac) if c})
            return t, out
        except Exception as e:
            time.sleep(2 + 3 * intento)
    return t, {}

with ThreadPoolExecutor(6) as ex:
    data = dict(ex.map(bajar, TS))

ok = {t: v for t, v in data.items() if v}
if len(ok) < 0.9 * len(TS):  # si Yahoo falló, no piso los precios buenos de ayer
    sys.exit('faltan demasiados: %d de %d' % (len(ok), len(TS)))
fechas = sorted(set(f for v in ok.values() for f in v))
hoy = dt.date.fromisoformat(fechas[-1]); corte = (hoy - dt.timedelta(days=400)).isoformat()
eje = [f for f in fechas if f >= corte or dt.date.fromisoformat(f).weekday() == 4]
P = {}
for t, v in ok.items():
    fila, ult = [], None
    for f in eje:
        if f in v: ult = v[f]
        fila.append(ult)  # si un día no cotizó, se repite el último
    P[t] = fila
json.dump({'act': fechas[-1], 'fuente': 'Yahoo Finance, cierre ajustado por dividendos', 'f': eje, 'p': P}, open(out, 'w'), separators=(',', ':'))
print('listo:', len(ok), 'de', len(TS), 'tickers ·', len(eje), 'fechas · hasta', fechas[-1], '· faltan:', sorted(set(TS) - set(ok)))
