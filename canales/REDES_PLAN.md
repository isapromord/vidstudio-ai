# Plan de redes sociales (multi-marca, multi-plataforma)

## Marcas y cuentas
| Marca | YouTube | Instagram | TikTok | Facebook |
|---|---|---|---|---|
| La Mente Observadora | @lamenteobservadora (YA funciona, `publicar.py`) | @lamenteobservadora | @lamenteobservadora | — |
| Alveare (bienes raíces) | @howard.alveare | @howard.alveare | @howard.alveare | Página howard.alveare |

## Lo que ya existe
- YouTube: `publicar.py` (OAuth, verifica canal, programa, enlaza Shorts).
- DMs automáticos: `../comment2dm/server.js` (Node, sin dependencias). Webhook de Instagram: comentario con palabra clave -> respuesta privada. Hoy: 1 cuenta, palabra `APEX`, mensaje fijo. Ya hay una app de Meta creada (login de Instagram).

## Decisión técnica: APIs directas (no plugins/agregadores)
- Gratis, sin intermediarios, reutiliza la app de Meta que ya tienes y el patrón de `publicar.py`.
- Agregadores (Postiz, Buffer, Ayrshare) solo si TikTok bloquea el acceso directo (ver abajo).

## Por plataforma
1. **Instagram Reels** (ambas marcas): Graph API. Requiere cuenta Profesional, permiso `instagram_business_content_publish`, y el video en una **URL pública** (se crea contenedor -> `media_publish`). Hay que hospedar el MP4 temporalmente (tunnel/Cloudflare R2/similar).
2. **Facebook Reels (Alveare)**: Página de Facebook + mismo app de Meta, permisos `pages_manage_posts`. Mismo flujo con subida resumible.
3. **TikTok**: Content Posting API. Hasta que TikTok **audite** la app, los posts salen privados (solo yo). Plan: crear app, pedir auditoría; mientras tanto, subir como borrador/privado y publicar a mano. Si la auditoría se rechaza -> Postiz/Buffer.
4. **YouTube Alveare**: igual que La Mente, segunda autorización (token propio `token_alveare.json`).
5. **DMs**: generalizar `comment2dm` a multi-cuenta, multi-palabra clave y mensaje por marca (archivo de reglas), con límite de ventana de 24 h y sin duplicados (ya lo tiene).

## Arquitectura (a construir)
- `redes.json` (en el repo, SIN secretos): marcas, handles, plataformas habilitadas, ID esperado de cada cuenta.
- `~/.vidstudio/redes/<marca>.<plataforma>.json`: tokens (solo tú los pones).
- `redes.py <produccion> --marca X --plataforma ig|tt|fb|yt [--subir]`: simulacro por defecto; **verifica que la cuenta autorizada sea la esperada** antes de publicar; nunca publica sin `--subir`; registra en `publicado_redes.json` (idempotente).

## Orden de trabajo
1. (Yo) `redes.json`, perfil Alveare en `canales/`, `redes.py` con simulacro e Instagram Reels.
2. (Tú) Meta: añadir las 2 cuentas de IG como testers/roles de la app, generar token por cuenta (te guío paso a paso). Convertir IG de Alveare a Profesional y vincular la Página de FB.
3. (Yo) Facebook Reels + hosting temporal del video.
4. (Tú) TikTok Developers: crear app, solicitar auditoría. (Yo) módulo TikTok.
5. (Yo) YouTube Alveare (reusa `publicar.py` con `--canal`).
6. (Yo) Generalizar comment2dm.
7. Actualizar PLAYBOOK, skills y memoria.

## Reglas
- Credenciales siempre las configuras tú; yo no leo `.env` ni tokens.
- Nada se publica sin tu aprobación.
