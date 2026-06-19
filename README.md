# Sistema Solar AR — iPhone / AR Quick Look

Genera un sistema solar animado en 3D y lo visualiza en **Realidad Aumentada** directamente desde Safari en iPhone, sin apps adicionales, gracias a [AR Quick Look](https://developer.apple.com/augmented-reality/quick-look/) de Apple.

---

## Requisitos

| Herramienta | Versión mínima |
|-------------|----------------|
| Python      | 3.9+           |
| pip         | cualquiera     |
| iPhone/iPad | iOS 12+ con Safari |

---

## Paso 1 — Instalar dependencias

```bash
pip install usd-core
```

> `usd-core` incluye las librerías de Pixar USD (Universal Scene Description) necesarias para crear y empaquetar el archivo `.usdz`.

---

## Paso 2 — Generar el sistema solar

```bash
python generate.py
```

Esto crea dos archivos:

| Archivo | Descripción |
|---------|-------------|
| `solar_system.usda` | Escena USD en texto plano (útil para depurar) |
| `solar_system.usdz` | Paquete AR listo para iPhone |

La animación tiene **240 frames a 24 fps** (10 segundos en loop). Los 8 planetas orbitan con velocidades relativas aproximadas a las reales.

---

## Paso 3 — Publicar en GitHub Pages

1. Sube estos archivos a un repositorio de GitHub:
   - `index.html`
   - `solar_system.usdz`
   - `preview.png` *(opcional, imagen de portada del botón AR)*

2. Ve a **Settings → Pages** en tu repositorio.

3. En **Source**, selecciona la rama `main` (o `master`) y la carpeta `/ (root)`.

4. GitHub Pages asignará una URL del tipo:
   ```
   https://<tu-usuario>.github.io/<tu-repo>/
   ```

5. Abre esa URL en **Safari en iPhone** y toca **"Ver en AR"**.

> **Importante:** el archivo `.usdz` debe servirse con el tipo MIME `model/vnd.usdz+zip`. GitHub Pages lo hace automáticamente.

---

## Estructura del proyecto

```
SistemaSolarUSDZ/
├── generate.py          # Script generador del USD/USDZ
├── requirements.txt     # Dependencia usd-core
├── index.html           # Página web con botón AR Quick Look
├── preview.png          # (opcional) miniatura del botón AR
├── solar_system.usda    # ← generado al ejecutar generate.py
└── solar_system.usdz    # ← generado al ejecutar generate.py
```

---

## Cómo funciona AR Quick Look

Apple AR Quick Look se activa automáticamente cuando Safari detecta un enlace con `rel="ar"` apuntando a un `.usdz`:

```html
<a href="solar_system.usdz" rel="ar">
  <img src="preview.png">
  Ver en AR
</a>
```

No requiere WebXR, no requiere instalar ninguna app. Solo Safari + iOS 12+.

---

## Planetas incluidos

| Planeta   | Radio | Órbita | Color principal |
|-----------|-------|--------|-----------------|
| Mercurio  | 0.025 | 0.35   | Gris            |
| Venus     | 0.050 | 0.55   | Amarillo pálido |
| Tierra    | 0.055 | 0.75   | Azul            |
| Marte     | 0.035 | 0.95   | Naranja/rojo    |
| Júpiter   | 0.120 | 1.30   | Naranja         |
| Saturno   | 0.100 | 1.65   | Beige           |
| Urano     | 0.070 | 1.95   | Cian            |
| Neptuno   | 0.060 | 2.20   | Azul oscuro     |

Todas las medidas están en metros (escala de sala — el Sol mide 15 cm de radio).

---

## Solución de problemas

**El botón AR no aparece en iPhone**
- Verifica que estés abriendo la página desde **Safari** (no Chrome ni Firefox).
- iOS 12 o superior es necesario.

**El archivo `.usdz` no se descarga / da error**
- Asegúrate de que el servidor sirve el tipo MIME correcto (`model/vnd.usdz+zip`). GitHub Pages lo hace automáticamente.

**`from pxr import Usd` falla**
- Reinstala: `pip install --upgrade usd-core`
- Si usas Python 3.12+, prueba con un entorno virtual: `python -m venv venv && venv\Scripts\activate && pip install usd-core`

---

## Licencia

MIT — libre para usar, modificar y distribuir.
