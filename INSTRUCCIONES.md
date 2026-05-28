# 📋 INSTRUCCIONES — Transferidor Spotify → Deezer

Sigue los pasos **en orden**. Son 4 pasos cortos antes de ejecutar el script.

---

## PASO 1 — Instalar Python (si no lo tienes)

Escribe esto en tu terminal:

```
python --version
```

Si ves algo como `Python 3.x.x` ya lo tienes. Si no:
→ Ve a https://www.python.org/downloads/ y descárgalo.

---

## PASO 2 — Instalar las librerías necesarias

Abre la terminal en la carpeta del script y escribe:

```
pip install spotipy requests
```

Espera a que termine (puede tardar un minuto).

---

## PASO 3 — Obtener tus credenciales de Spotify (gratis, 2 minutos)

1. Ve a https://developer.spotify.com/dashboard
2. Inicia sesión con tu cuenta de Spotify de siempre
3. Haz clic en **"Create app"**
4. Rellena así:
   - App name: `Transferidor`
   - App description: `Para transferir mis playlists`
   - Redirect URI: `http://localhost:8888/callback`  ← **cópialo exacto**
   - Marca la casilla de los términos
5. Haz clic en **"Save"**
6. Ya dentro de la app, haz clic en **"Settings"**
7. Copia el **Client ID** y el **Client secret** (el secret está oculto, haz clic en "View client secret")

Ahora abre el archivo `transferir.py` y pega los valores aquí:

```python
SPOTIFY_CLIENT_ID     = "pega aquí el Client ID"
SPOTIFY_CLIENT_SECRET = "pega aquí el Client secret"
```

---

## PASO 4 — Obtener tus credenciales de Deezer (gratis, 2 minutos)

1. Ve a https://developers.deezer.com/myapps
2. Inicia sesión con tu cuenta de Deezer
3. Haz clic en **"Create a new Application"**
4. Rellena así:
   - Application name: `Transferidor`
   - Application domain: `localhost`
   - Redirect URL after authentication: `http://localhost:8889/callback`  ← **cópialo exacto**
5. Acepta los términos y haz clic en **"Next"**
6. Copia el **Application ID** y la **Secret Key**

Ahora en `transferir.py` pega los valores aquí:

```python
DEEZER_APP_ID     = "pega aquí el Application ID"
DEEZER_SECRET_KEY = "pega aquí la Secret Key"
```

---

## ¡Listo! Ahora ejecuta el script

En la terminal, desde la carpeta del script:

```
python transferir.py
```

El script te irá guiando:
1. Abrirá el navegador → inicia sesión en **Spotify** y acepta
2. Abrirá el navegador → inicia sesión en **Deezer** y acepta
3. Te mostrará tu lista de playlists para que elijas cuáles transferir
4. Hará todo el trabajo automáticamente
5. Al final generará un archivo `informe_fecha.txt` con las canciones que no encontró en Deezer (si las hay)

---

## ¿Cuánto tarda?

Depende del tamaño de tus playlists:

| Canciones totales | Tiempo aproximado |
|---|---|
| hasta 100 | menos de 1 minuto |
| hasta 500 | 2–3 minutos |
| hasta 2.000 | 8–10 minutos |
| más de 2.000 | unos 20 minutos |

El script va despacio a propósito para no sobrecargar las APIs.
Puedes dejarlo corriendo y hacer otras cosas mientras.

---

## ¿Qué pasa con las canciones que no se encuentran?

Algunas canciones de Spotify no están disponibles en Deezer (por licencias de cada país).
El script las detecta y las guarda en el archivo `informe_fecha.txt` para que puedas
buscarlas manualmente en Deezer si quieres.

---

## Problemas frecuentes

**"ModuleNotFoundError: No module named 'spotipy'"**
→ Ejecuta: `pip install spotipy requests`

**"Error: No has rellenado tus credenciales"**
→ Abre `transferir.py` y rellena los 4 valores en el PASO 1 del script

**"INVALID_CLIENT" en Spotify**
→ Comprueba que la Redirect URI en Spotify Developer Dashboard es exactamente:
   `http://localhost:8888/callback`

**"Error al crear la playlist en Deezer"**
→ Comprueba que la Redirect URL en Deezer Developers es exactamente:
   `http://localhost:8889/callback`
