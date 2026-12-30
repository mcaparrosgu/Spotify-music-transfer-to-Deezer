# Spotify a Deezer

Script en Python que copia tus playlists de Spotify a Deezer. Se ejecuta en tu ordenador, desde la terminal.

## Qué hace

1. Lee tus playlists de Spotify y te deja elegir cuáles copiar.
2. Busca cada canción en Deezer por título y artista.
3. Crea las playlists en tu cuenta de Deezer.
4. Guarda un informe con las canciones que no ha encontrado.

## Uso

```bash
pip install -r requirements.txt
python transferir.py
```

Antes necesitas credenciales de Spotify y de Deezer: están explicadas en [`INSTRUCCIONES.md`](INSTRUCCIONES.md). Se escriben dentro de `transferir.py`, así que no subas tu copia a ningún repositorio.

## Tecnología

Python 3, [Spotipy](https://spotipy.readthedocs.io/) y la [API de Deezer](https://developers.deezer.com/api).

## Relacionado

[TuneHop](https://github.com/mcaparrosgu/tunehop-app), mi aplicación web para copiar playlists de Spotify a TIDAL.
