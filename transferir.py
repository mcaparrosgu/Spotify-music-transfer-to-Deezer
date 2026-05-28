#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║         TRANSFERIDOR DE PLAYLISTS: SPOTIFY → DEEZER          ║
║                                                              ║
║  Mueve TODAS tus listas de reproducción de Spotify a Deezer  ║
║  de forma automática, gratuita y sin límite de canciones.    ║
╚══════════════════════════════════════════════════════════════╝

ANTES DE EJECUTAR lee el archivo INSTRUCCIONES.md paso a paso.

Uso:
    python transferir.py
"""

import os
import sys
import json
import time
import webbrowser
import urllib.parse
import urllib.request
import http.server
import threading
from datetime import datetime


# =====================================================================
# PASO 0: COMPROBACIÓN DE LIBRERÍAS
# (si falta alguna, el script te dice exactamente qué instalar)
# =====================================================================

def comprobar_librerias():
    """Comprueba que están instaladas las librerías necesarias."""
    falta_algo = False

    try:
        import spotipy
    except ImportError:
        print("❌ Falta la librería 'spotipy'. Instálala con:")
        print("   pip install spotipy")
        falta_algo = True

    try:
        import requests
    except ImportError:
        print("❌ Falta la librería 'requests'. Instálala con:")
        print("   pip install requests")
        falta_algo = True

    if falta_algo:
        print("\nUna vez instaladas, vuelve a ejecutar el script.")
        sys.exit(1)

comprobar_librerias()

# Ya sabemos que están instaladas, las importamos
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import requests


# =====================================================================
# PASO 1: CONFIGURACIÓN
# Rellena aquí tus credenciales (mira INSTRUCCIONES.md si no sabes
# cómo obtenerlas, son gratuitas)
# =====================================================================

SPOTIFY_CLIENT_ID     = "PEGA_AQUÍ_TU_SPOTIFY_CLIENT_ID"
SPOTIFY_CLIENT_SECRET = "PEGA_AQUÍ_TU_SPOTIFY_CLIENT_SECRET"
SPOTIFY_REDIRECT_URI  = "http://localhost:8888/callback"

DEEZER_APP_ID         = "PEGA_AQUÍ_TU_DEEZER_APP_ID"
DEEZER_SECRET_KEY     = "PEGA_AQUÍ_TU_DEEZER_SECRET_KEY"
DEEZER_REDIRECT_URI   = "http://localhost:8889/callback"


# =====================================================================
# PASO 2: HERRAMIENTAS DE AYUDA
# Funciones pequeñas que usaremos en todo el script
# =====================================================================

def limpiar_linea():
    """Borra la línea actual del terminal (para la barra de progreso)."""
    print("\r" + " " * 80 + "\r", end="", flush=True)

def barra_progreso(actual, total, nombre_playlist):
    """
    Muestra una barra de progreso en el terminal.

    Ejemplo de lo que verás:
    [████████████░░░░░░░░] 60% (12/20) — Mi playlist favorita
    """
    porcentaje  = int((actual / total) * 100) if total > 0 else 0
    llenos      = int(porcentaje / 5)       # cada █ representa un 5%
    vacios      = 20 - llenos
    barra       = "█" * llenos + "░" * vacios
    nombre_corto = nombre_playlist[:35] + "…" if len(nombre_playlist) > 35 else nombre_playlist
    print(f"\r  [{barra}] {porcentaje:3d}% ({actual}/{total}) — {nombre_corto}",
          end="", flush=True)

def separador(titulo=""):
    """Imprime una línea separadora bonita."""
    if titulo:
        print(f"\n{'─' * 20} {titulo} {'─' * 20}")
    else:
        print("─" * 60)


# =====================================================================
# PASO 3: CONEXIÓN CON SPOTIFY
# Abre el navegador para que inicies sesión con tu cuenta de Spotify
# =====================================================================

def conectar_spotify():
    """
    Conecta con tu cuenta de Spotify usando OAuth.
    La primera vez abrirá el navegador para que des permiso.
    Las siguientes veces lo recuerda automáticamente (guarda un
    archivo .cache-spotify en la carpeta del script).
    """
    print("\n🎵 Conectando con Spotify...")

    # Comprobamos que el usuario ha rellenado sus credenciales
    if "PEGA_AQUÍ" in SPOTIFY_CLIENT_ID:
        print("\n❌ ERROR: No has rellenado tus credenciales de Spotify.")
        print("   Abre el archivo transferir.py y rellena:")
        print("   SPOTIFY_CLIENT_ID y SPOTIFY_CLIENT_SECRET")
        print("   (mira INSTRUCCIONES.md si no sabes cómo obtenerlas)")
        sys.exit(1)

    auth_manager = SpotifyOAuth(
        client_id     = SPOTIFY_CLIENT_ID,
        client_secret = SPOTIFY_CLIENT_SECRET,
        redirect_uri  = SPOTIFY_REDIRECT_URI,
        # Permisos que pedimos: leer playlists, biblioteca y canciones guardadas
        scope         = "playlist-read-private playlist-read-collaborative user-library-read",
        cache_path    = ".cache-spotify",
        open_browser  = True,     # abre el navegador automáticamente
    )

    sp = spotipy.Spotify(auth_manager=auth_manager)

    # Comprobamos que funciona obteniendo el nombre de usuario
    try:
        usuario = sp.current_user()
        print(f"   ✅ Conectado como: {usuario['display_name']} ({usuario['id']})")
        return sp
    except Exception as e:
        print(f"\n❌ No se pudo conectar con Spotify: {e}")
        print("   Revisa tus credenciales en el archivo transferir.py")
        sys.exit(1)


# =====================================================================
# PASO 4: OBTENER TODAS LAS PLAYLISTS DE SPOTIFY
# Soporta cualquier número de playlists (sin límite)
# =====================================================================

def obtener_playlists_spotify(sp):
    """
    Obtiene TODAS las playlists del usuario de Spotify.

    Spotify devuelve las playlists de 50 en 50 (paginación).
    Este bucle va pidiendo páginas hasta tener todas.
    """
    print("\n📋 Obteniendo tus playlists de Spotify...")

    todas = []
    resultado = sp.current_user_playlists(limit=50)  # primera página

    while resultado:
        todas.extend(resultado["items"])
        # si hay más páginas, las pedimos; si no, paramos
        if resultado["next"]:
            resultado = sp.next(resultado)
        else:
            break

    print(f"   ✅ Encontradas {len(todas)} playlists")
    return todas


# =====================================================================
# PASO 5: OBTENER LAS CANCIONES DE UNA PLAYLIST
# Soporta listas de cualquier tamaño (Spotify devuelve 100 en 100)
# =====================================================================

def obtener_canciones_playlist(sp, playlist_id, nombre_playlist):
    """
    Obtiene TODAS las canciones de una playlist de Spotify.

    Devuelve una lista de diccionarios con:
    - nombre: título de la canción
    - artista: nombre del artista principal
    - album: nombre del álbum
    """
    canciones = []
    resultado = sp.playlist_tracks(playlist_id, limit=100)  # primera página

    total = resultado["total"]  # cuántas canciones tiene en total
    obtenidas = 0

    while resultado:
        for item in resultado["items"]:
            # A veces hay "huecos" en las playlists (canciones borradas)
            if item is None or item.get("track") is None:
                continue

            track = item["track"]

            # Saltamos podcasts y episodios (no son canciones)
            if track.get("type") != "track":
                continue

            canciones.append({
                "nombre":  track["name"],
                "artista": track["artists"][0]["name"] if track["artists"] else "",
                "album":   track["album"]["name"] if track.get("album") else "",
            })

        obtenidas += len(resultado["items"])
        barra_progreso(obtenidas, total, f"Leyendo: {nombre_playlist}")

        if resultado["next"]:
            resultado = sp.next(resultado)
        else:
            break

    limpiar_linea()
    return canciones


# =====================================================================
# PASO 6: CONEXIÓN CON DEEZER
# Abre el navegador para que inicies sesión con tu cuenta de Deezer
# =====================================================================

# Variable global donde guardaremos el token de Deezer
_deezer_token = None

class _ManejadorCallbackDeezer(http.server.BaseHTTPRequestHandler):
    """
    Servidor HTTP mínimo que escucha la respuesta de Deezer después
    del login. Deezer redirige aquí con el código de autorización.
    """
    def do_GET(self):
        global _deezer_token

        # Extraemos el código de la URL de callback
        params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

        if "code" in params:
            codigo = params["code"][0]

            # Canjeamos el código por un token de acceso
            url = "https://connect.deezer.com/oauth/access_token.php"
            datos = {
                "app_id":      DEEZER_APP_ID,
                "secret":      DEEZER_SECRET_KEY,
                "code":        codigo,
                "output":      "json",
            }
            respuesta = requests.post(url, data=datos)
            info      = respuesta.json()
            _deezer_token = info.get("access_token")

        # Enviamos una página de "ya puedes cerrar esto"
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"""
            <html><body style="font-family:sans-serif;text-align:center;padding:60px">
            <h2>&#10003; &iexcl;Autorizaci&oacute;n completada!</h2>
            <p>Ya puedes cerrar esta pesta&ntilde;a y volver al script.</p>
            </body></html>
        """)

    def log_message(self, *args):
        pass  # silenciamos los logs del servidor


def conectar_deezer():
    """
    Conecta con tu cuenta de Deezer usando OAuth.
    Abre el navegador, tú inicias sesión, y el script recoge
    el token automáticamente.
    """
    global _deezer_token

    print("\n🎧 Conectando con Deezer...")

    if "PEGA_AQUÍ" in DEEZER_APP_ID:
        print("\n❌ ERROR: No has rellenado tus credenciales de Deezer.")
        print("   Abre el archivo transferir.py y rellena:")
        print("   DEEZER_APP_ID y DEEZER_SECRET_KEY")
        print("   (mira INSTRUCCIONES.md si no sabes cómo obtenerlas)")
        sys.exit(1)

    # Construimos la URL de autorización de Deezer
    permisos = "manage_library,offline_access"
    url_auth = (
        f"https://connect.deezer.com/oauth/auth.php"
        f"?app_id={DEEZER_APP_ID}"
        f"&redirect_uri={urllib.parse.quote(DEEZER_REDIRECT_URI)}"
        f"&perms={permisos}"
    )

    # Arrancamos el servidor local que recibirá el callback
    servidor = http.server.HTTPServer(("localhost", 8889), _ManejadorCallbackDeezer)
    hilo     = threading.Thread(target=servidor.handle_request)
    hilo.start()

    # Abrimos el navegador con la página de login de Deezer
    print("   Abriendo el navegador para que inicies sesión en Deezer...")
    webbrowser.open(url_auth)

    # Esperamos a que el usuario complete el login (máx. 120 segundos)
    tiempo_inicio = time.time()
    while _deezer_token is None and time.time() - tiempo_inicio < 120:
        time.sleep(0.5)

    servidor.server_close()

    if _deezer_token is None:
        print("\n❌ No se recibió autorización de Deezer. Inténtalo de nuevo.")
        sys.exit(1)

    # Comprobamos que el token funciona
    try:
        r = requests.get(f"https://api.deezer.com/user/me?access_token={_deezer_token}")
        usuario = r.json()
        print(f"   ✅ Conectado como: {usuario.get('name', usuario.get('id'))}")
    except Exception as e:
        print(f"\n❌ Error al verificar la conexión con Deezer: {e}")
        sys.exit(1)


def id_usuario_deezer():
    """Devuelve el ID numérico del usuario de Deezer conectado."""
    r = requests.get(f"https://api.deezer.com/user/me?access_token={_deezer_token}")
    return r.json()["id"]


# =====================================================================
# PASO 7: BUSCAR UNA CANCIÓN EN DEEZER
# =====================================================================

def buscar_en_deezer(nombre, artista):
    """
    Busca una canción en Deezer y devuelve su ID si la encuentra.

    Prueba primero con título + artista (más preciso).
    Si no encuentra nada, prueba solo con el título (más flexible).
    Si no encuentra nada en ningún caso, devuelve None.
    """
    # Intento 1: búsqueda precisa con título y artista
    query = f'track:"{nombre}" artist:"{artista}"'
    url   = f"https://api.deezer.com/search?q={urllib.parse.quote(query)}&limit=1"
    try:
        r       = requests.get(url, timeout=10)
        datos   = r.json()
        if datos.get("data"):
            return datos["data"][0]["id"]
    except Exception:
        pass

    # Intento 2: búsqueda más simple (solo título + artista como texto libre)
    query2 = f"{nombre} {artista}"
    url2   = f"https://api.deezer.com/search?q={urllib.parse.quote(query2)}&limit=1"
    try:
        r2     = requests.get(url2, timeout=10)
        datos2 = r2.json()
        if datos2.get("data"):
            return datos2["data"][0]["id"]
    except Exception:
        pass

    return None  # no encontrada


# =====================================================================
# PASO 8: CREAR UNA PLAYLIST EN DEEZER Y AÑADIR CANCIONES
# =====================================================================

def crear_playlist_deezer(nombre, descripcion=""):
    """
    Crea una playlist vacía en la cuenta de Deezer del usuario.
    Devuelve el ID de la playlist recién creada.
    """
    uid = id_usuario_deezer()
    url = f"https://api.deezer.com/user/{uid}/playlists"
    r   = requests.post(url, params={
        "access_token": _deezer_token,
        "title":        nombre,
    })
    datos = r.json()
    return datos.get("id")


def añadir_canciones_deezer(playlist_id, ids_canciones):
    """
    Añade canciones a una playlist de Deezer.

    Deezer acepta hasta 50 canciones por petición, así que si la
    lista es más larga la dividimos en bloques de 50.
    """
    # Dividimos la lista en bloques de 50
    bloque_size = 50
    for i in range(0, len(ids_canciones), bloque_size):
        bloque = ids_canciones[i : i + bloque_size]
        ids_str = ",".join(str(id_c) for id_c in bloque)

        url = f"https://api.deezer.com/playlist/{playlist_id}/tracks"
        requests.post(url, params={
            "access_token": _deezer_token,
            "songs":        ids_str,
        })

        # Pequeña pausa para no saturar la API de Deezer
        time.sleep(0.3)


# =====================================================================
# PASO 9: TRANSFERIR UNA PLAYLIST COMPLETA
# =====================================================================

def transferir_playlist(sp, playlist):
    """
    Transfiere UNA playlist de Spotify a Deezer.

    Devuelve un diccionario con las estadísticas:
    - transferidas: cuántas canciones se encontraron en Deezer
    - no_encontradas: lista de canciones que no están en Deezer
    """
    nombre = playlist["name"]
    pid    = playlist["id"]

    print(f"\n  📁 Playlist: '{nombre}'")

    # 1. Obtener las canciones de Spotify
    canciones = obtener_canciones_playlist(sp, pid, nombre)

    if not canciones:
        print(f"     ⚠️  Lista vacía, se omite.")
        return {"transferidas": 0, "no_encontradas": []}

    print(f"     {len(canciones)} canciones encontradas en Spotify")

    # 2. Buscar cada canción en Deezer
    ids_deezer      = []  # IDs de las canciones encontradas
    no_encontradas  = []  # canciones que no están en Deezer

    for i, cancion in enumerate(canciones, 1):
        barra_progreso(i, len(canciones), f"Buscando en Deezer: {nombre}")

        id_encontrado = buscar_en_deezer(cancion["nombre"], cancion["artista"])

        if id_encontrado:
            ids_deezer.append(id_encontrado)
        else:
            no_encontradas.append(f"{cancion['artista']} — {cancion['nombre']}")

        # Pausa pequeña para respetar los límites de la API de Deezer
        time.sleep(0.15)

    limpiar_linea()
    print(f"     ✅ {len(ids_deezer)} encontradas  |  "
          f"❌ {len(no_encontradas)} no encontradas")

    # 3. Crear la playlist en Deezer y añadir las canciones
    if ids_deezer:
        print(f"     ⏳ Creando playlist en Deezer...")
        playlist_id = crear_playlist_deezer(nombre)

        if playlist_id:
            añadir_canciones_deezer(playlist_id, ids_deezer)
            print(f"     🎉 Playlist creada en Deezer con {len(ids_deezer)} canciones")
        else:
            print(f"     ❌ Error al crear la playlist en Deezer")

    return {
        "transferidas":    len(ids_deezer),
        "no_encontradas":  no_encontradas,
    }


# =====================================================================
# PASO 10: GUARDAR EL INFORME FINAL
# =====================================================================

def guardar_informe(resultados, playlists_spotify):
    """
    Genera un archivo de texto con el resumen de la transferencia:
    cuántas canciones se movieron, cuáles no se encontraron, etc.
    """
    fecha     = datetime.now().strftime("%Y-%m-%d_%H-%M")
    nombre_f  = f"informe_{fecha}.txt"

    total_canciones     = sum(r["transferidas"]     for r in resultados.values())
    total_no_encontradas = sum(len(r["no_encontradas"]) for r in resultados.values())

    with open(nombre_f, "w", encoding="utf-8") as f:
        f.write("══════════════════════════════════════════════════════\n")
        f.write("       INFORME DE TRANSFERENCIA SPOTIFY → DEEZER      \n")
        f.write(f"       Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n")
        f.write("══════════════════════════════════════════════════════\n\n")

        f.write(f"Playlists procesadas : {len(playlists_spotify)}\n")
        f.write(f"Canciones transferidas: {total_canciones}\n")
        f.write(f"Canciones no encontradas: {total_no_encontradas}\n\n")

        # Detalle por playlist
        for nombre_pl, r in resultados.items():
            f.write(f"{'─'*54}\n")
            f.write(f"📁 {nombre_pl}\n")
            f.write(f"   Transferidas:    {r['transferidas']}\n")
            f.write(f"   No encontradas:  {len(r['no_encontradas'])}\n")

            if r["no_encontradas"]:
                f.write("   Canciones no encontradas en Deezer:\n")
                for cancion in r["no_encontradas"]:
                    f.write(f"      · {cancion}\n")

    print(f"\n📄 Informe guardado en: {nombre_f}")
    return nombre_f


# =====================================================================
# PROGRAMA PRINCIPAL
# =====================================================================

def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║         TRANSFERIDOR DE PLAYLISTS: SPOTIFY → DEEZER          ║
╚══════════════════════════════════════════════════════════════╝
""")

    # ── Conectar con Spotify ──────────────────────────────────────────
    sp = conectar_spotify()

    # ── Obtener todas las playlists ───────────────────────────────────
    playlists = obtener_playlists_spotify(sp)

    if not playlists:
        print("\n⚠️  No se encontraron playlists en tu cuenta de Spotify.")
        sys.exit(0)

    # ── Mostrar lista y preguntar cuáles transferir ───────────────────
    separador("TUS PLAYLISTS")
    for i, pl in enumerate(playlists, 1):
        total = pl.get("tracks", {}).get("total", "?")
        print(f"  {i:2d}. {pl['name']}  ({total} canciones)")

    print("\n¿Qué playlists quieres transferir?")
    print("  · Escribe TODAS para transferirlas todas")
    print("  · O escribe los números separados por coma: 1,3,5")
    seleccion = input("\n→ Tu elección: ").strip()

    if seleccion.upper() == "TODAS":
        seleccionadas = playlists
    else:
        try:
            indices       = [int(x.strip()) - 1 for x in seleccion.split(",")]
            seleccionadas = [playlists[i] for i in indices if 0 <= i < len(playlists)]
        except ValueError:
            print("❌ Selección no válida.")
            sys.exit(1)

    if not seleccionadas:
        print("⚠️  No se seleccionó ninguna playlist.")
        sys.exit(0)

    print(f"\n✔ Se transferirán {len(seleccionadas)} playlists.")

    # ── Conectar con Deezer ───────────────────────────────────────────
    conectar_deezer()

    # ── Transferir cada playlist ──────────────────────────────────────
    separador("INICIANDO TRANSFERENCIA")
    resultados = {}

    for pl in seleccionadas:
        resultado = transferir_playlist(sp, pl)
        resultados[pl["name"]] = resultado

    # ── Resumen final ─────────────────────────────────────────────────
    separador("RESUMEN FINAL")

    total_t  = sum(r["transferidas"]       for r in resultados.values())
    total_nf = sum(len(r["no_encontradas"]) for r in resultados.values())

    print(f"\n  🎵 Canciones transferidas a Deezer : {total_t}")
    print(f"  ❌ Canciones no encontradas        : {total_nf}")
    print(f"     (guardadas en el informe para que las busques manualmente)")

    informe = guardar_informe(resultados, seleccionadas)

    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                     ¡TRANSFERENCIA LISTA!                    ║
║  Abre Deezer y verás todas tus playlists ya disponibles.     ║
╚══════════════════════════════════════════════════════════════╝
""")


if __name__ == "__main__":
    main()
