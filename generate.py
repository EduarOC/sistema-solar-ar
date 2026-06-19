"""
Sistema Solar AR — generate.py
Genera solar_system.usda + solar_system.usdz con:
  · Texturas reales NASA (Sol, Tierra, Marte)
  · Sol emisivo y más grande
  · Anillos de Saturno (UsdGeomMesh)
  · Tamaños y velocidades orbitales proporcionales
  · Colores y roughness mejorados por planeta
  · Marcadores de posición sobre cada planeta
    (USD/USDZ no tiene primitiva de texto; se usan esferas
     indicadoras como referencia visual hasta v2)
"""

import math
import zipfile
import os
import urllib.request

from pxr import Usd, UsdGeom, UsdShade, Gf, Sdf

# ── Configuración general ──────────────────────────────────────────────────────
TOTAL_FRAMES  = 240
FPS           = 24
TEXTURES_DIR  = "textures"
RING_SEGMENTS = 64

TEXTURE_URLS = {
    "sun":   "https://upload.wikimedia.org/wikipedia/commons/b/b4/The_Sun_by_the_Atmospheric_Imaging_Assembly_of_NASA%27s_Solar_Dynamics_Observatory_-_20100819.jpg",
    "earth": "https://upload.wikimedia.org/wikipedia/commons/9/97/The_Earth_seen_from_Apollo_17.jpg",
    "mars":  "https://upload.wikimedia.org/wikipedia/commons/0/02/OSIRIS_Mars_true_color.jpg",
}

PLANETS = [
    {
        "name": "Mercury", "orbit": 0.35, "radius": 0.018,
        "color": (0.6,  0.6,  0.6 ), "roughness": 0.9,  "speed": 4.0,
    },
    {
        "name": "Venus",   "orbit": 0.55, "radius": 0.045,
        "color": (0.95, 0.85, 0.5 ), "roughness": 0.7,  "speed": 1.6,
    },
    {
        "name": "Earth",   "orbit": 0.75, "radius": 0.048,
        "color": (0.2,  0.45, 0.85), "roughness": 0.6,  "speed": 1.0,
        "texture": "earth",
    },
    {
        "name": "Mars",    "orbit": 0.95, "radius": 0.026,
        "color": (0.78, 0.28, 0.08), "roughness": 0.85, "speed": 0.53,
        "texture": "mars",
    },
    {
        "name": "Jupiter", "orbit": 1.40, "radius": 0.150,
        "color": (0.85, 0.65, 0.45), "roughness": 0.6,  "speed": 0.08,
    },
    {
        "name": "Saturn",  "orbit": 1.85, "radius": 0.125,
        "color": (0.90, 0.80, 0.55), "roughness": 0.65, "speed": 0.034,
        "rings": True,
    },
    {
        "name": "Uranus",  "orbit": 2.20, "radius": 0.075,
        "color": (0.45, 0.85, 0.90), "roughness": 0.5,  "speed": 0.012,
    },
    {
        "name": "Neptune", "orbit": 2.55, "radius": 0.070,
        "color": (0.15, 0.25, 0.85), "roughness": 0.45, "speed": 0.006,
    },
]

# ── Descarga de texturas ───────────────────────────────────────────────────────

def download_textures():
    os.makedirs(TEXTURES_DIR, exist_ok=True)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; SistemaSolarAR/1.0)"}
    for name, url in TEXTURE_URLS.items():
        dest = os.path.join(TEXTURES_DIR, f"{name}.jpg")
        if os.path.exists(dest):
            print(f"  [cache] {dest}")
            continue
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            with open(dest, "wb") as f:
                f.write(data)
            print(f"  [OK]    {dest}  ({len(data) // 1024} KB)")
        except Exception as exc:
            print(f"  [WARN]  No se pudo descargar '{name}': {exc}")

# ── Utilidades de materiales ───────────────────────────────────────────────────

def _base_shader(stage, shader_path, roughness, metallic):
    shader = UsdShade.Shader.Define(stage, shader_path)
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(roughness)
    shader.CreateInput("metallic",  Sdf.ValueTypeNames.Float).Set(metallic)
    return shader


def create_material(stage, path, color, roughness=0.6, metallic=0.0, emissive=None, opacity=1.0):
    material = UsdShade.Material.Define(stage, path)
    shader   = _base_shader(stage, path + "/PBRShader", roughness, metallic)
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    if emissive:
        shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emissive))
    if opacity < 1.0:
        shader.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(opacity)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return material


def create_textured_material(stage, path, texture_file, roughness=0.6, emissive=None):
    material = UsdShade.Material.Define(stage, path)
    shader   = _base_shader(stage, path + "/PBRShader", roughness, 0.0)

    st_reader = UsdShade.Shader.Define(stage, path + "/stReader")
    st_reader.CreateIdAttr("UsdPrimvarReader_float2")
    st_reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")

    tex = UsdShade.Shader.Define(stage, path + "/DiffuseTexture")
    tex.CreateIdAttr("UsdUVTexture")
    tex.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(texture_file)
    tex.CreateInput("st",   Sdf.ValueTypeNames.Float2).ConnectToSource(
        st_reader.ConnectableAPI(), "result"
    )
    tex.CreateInput("wrapS", Sdf.ValueTypeNames.Token).Set("repeat")
    tex.CreateInput("wrapT", Sdf.ValueTypeNames.Token).Set("repeat")
    tex.CreateOutput("rgb", Sdf.ValueTypeNames.Float3)

    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(
        tex.ConnectableAPI(), "rgb"
    )
    if emissive:
        shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emissive))

    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    return material

# ── Geometría auxiliar ─────────────────────────────────────────────────────────

def create_ring_mesh(stage, path, inner_r, outer_r, segments=RING_SEGMENTS):
    """Disco anular plano (anillos de Saturno) en el plano XZ."""
    mesh = UsdGeom.Mesh.Define(stage, path)

    points = []
    for i in range(segments):
        angle = (i / segments) * 2.0 * math.pi
        ca, sa = math.cos(angle), math.sin(angle)
        points.append(Gf.Vec3f(inner_r * ca, 0.0, inner_r * sa))
        points.append(Gf.Vec3f(outer_r * ca, 0.0, outer_r * sa))

    face_counts   = []
    face_indices  = []
    for i in range(segments):
        i0 = i * 2
        i1 = i * 2 + 1
        i2 = ((i + 1) % segments) * 2 + 1
        i3 = ((i + 1) % segments) * 2
        face_counts.append(4)
        face_indices.extend([i0, i1, i2, i3])

    mesh.CreatePointsAttr(points)
    mesh.CreateFaceVertexCountsAttr(face_counts)
    mesh.CreateFaceVertexIndicesAttr(face_indices)
    mesh.CreateDoubleSidedAttr(True)
    return mesh


def create_label_marker(stage, planet_path, planet_radius, color):
    """
    Pequeña esfera luminosa sobre el planeta como marcador de posición.
    USD/USDZ no tiene primitiva de texto; para texto real se necesitaría
    renderizar tipografía en una textura PNG.
    """
    marker_path = planet_path + "/LabelMarker"
    marker_size = planet_radius * 0.25
    y_offset    = planet_radius + 0.05

    xform = UsdGeom.Xform.Define(stage, marker_path)
    UsdGeom.Xformable(xform).AddTranslateOp().Set(Gf.Vec3d(0.0, y_offset, 0.0))

    sphere = UsdGeom.Sphere.Define(stage, marker_path + "/Dot")
    sphere.CreateRadiusAttr(marker_size)

    mat = create_material(
        stage,
        planet_path + "/LabelMarkerMat",
        color=color,
        roughness=0.0,
        emissive=color,
    )
    UsdShade.MaterialBindingAPI(sphere).Bind(mat)

# ── Creación de cuerpos celestes ───────────────────────────────────────────────

def create_sun(stage):
    sun_path = "/SolarSystem/Sun"
    UsdGeom.Xform.Define(stage, sun_path)

    sphere = UsdGeom.Sphere.Define(stage, sun_path + "/Mesh")
    sphere.CreateRadiusAttr(0.20)

    mat_path = "/SolarSystem/Materials/SunMat"
    tex_file = os.path.join(TEXTURES_DIR, "sun.jpg")

    if os.path.exists(tex_file):
        material = create_textured_material(
            stage, mat_path, tex_file,
            roughness=0.0,
            emissive=(1.0, 0.6, 0.1),
        )
    else:
        material = create_material(
            stage, mat_path,
            color=(1.0, 0.85, 0.1),
            roughness=0.0, metallic=0.0,
            emissive=(1.0, 0.6, 0.1),
        )

    UsdShade.MaterialBindingAPI(sphere).Bind(material)
    print("  [prim] Sol creado")


def create_planet(stage, planet):
    name       = planet["name"]
    orbit      = planet["orbit"]
    radius     = planet["radius"]
    color      = planet["color"]
    roughness  = planet["roughness"]
    speed      = planet["speed"]
    has_rings  = planet.get("rings", False)
    texture_key = planet.get("texture")

    planet_path = f"/SolarSystem/{name}"
    UsdGeom.Xform.Define(stage, planet_path)

    # ── Esfera del planeta ──
    sphere = UsdGeom.Sphere.Define(stage, planet_path + "/Mesh")
    sphere.CreateRadiusAttr(radius)

    mat_path = f"/SolarSystem/Materials/{name}Mat"
    tex_file  = os.path.join(TEXTURES_DIR, f"{texture_key}.jpg") if texture_key else None

    if tex_file and os.path.exists(tex_file):
        material = create_textured_material(stage, mat_path, tex_file, roughness=roughness)
    else:
        emissive = None
        if name in ("Uranus", "Neptune"):
            emissive = tuple(c * 0.06 for c in color)
        material = create_material(stage, mat_path, color, roughness=roughness, emissive=emissive)

    UsdShade.MaterialBindingAPI(sphere).Bind(material)

    # ── Anillos de Saturno ──
    if has_rings:
        ring_path  = planet_path + "/Rings"
        ring_xform = UsdGeom.Xform.Define(stage, ring_path)
        UsdGeom.Xformable(ring_xform).AddRotateXOp().Set(26.0)

        ring_mesh     = create_ring_mesh(stage, ring_path + "/Mesh", 0.13, 0.22)
        ring_mat_path = "/SolarSystem/Materials/SaturnRingsMat"
        if not stage.GetPrimAtPath(ring_mat_path).IsValid():
            ring_mat = create_material(
                stage, ring_mat_path,
                color=(0.8, 0.7, 0.5),
                roughness=0.7,
                opacity=0.75,
            )
        else:
            ring_mat = UsdShade.Material(stage.GetPrimAtPath(ring_mat_path))
        UsdShade.MaterialBindingAPI(ring_mesh).Bind(ring_mat)

    # ── Marcador luminoso encima del planeta ──
    create_label_marker(stage, planet_path, radius, color)

    # ── Animación orbital ──
    translate_op = UsdGeom.Xformable(
        stage.GetPrimAtPath(planet_path)
    ).AddTranslateOp()

    for frame in range(TOTAL_FRAMES + 1):
        angle = (frame / TOTAL_FRAMES) * 2.0 * math.pi * speed * 10
        translate_op.Set(
            Gf.Vec3d(orbit * math.cos(angle), 0.0, orbit * math.sin(angle)),
            frame,
        )

    print(f"  [prim] {name} creado (órbita {orbit}m, r={radius}m, speed×{speed})")

# ── Construcción del stage USD ────────────────────────────────────────────────

def build_usda(output_path):
    stage = Usd.Stage.CreateNew(output_path)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(TOTAL_FRAMES)
    stage.SetTimeCodesPerSecond(FPS)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)

    root = UsdGeom.Xform.Define(stage, "/SolarSystem")
    stage.SetDefaultPrim(root.GetPrim())
    UsdGeom.Xform.Define(stage, "/SolarSystem/Materials")

    create_sun(stage)
    for planet in PLANETS:
        create_planet(stage, planet)

    stage.GetRootLayer().Save()
    print(f"\n[OK] USD guardado: {output_path}")

# ── Empaquetado USDZ ──────────────────────────────────────────────────────────

def package_usdz(usda_path, usdz_path):
    with zipfile.ZipFile(usdz_path, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.write(usda_path, arcname=os.path.basename(usda_path))
        for name in TEXTURE_URLS:
            tex_file = os.path.join(TEXTURES_DIR, f"{name}.jpg")
            if os.path.exists(tex_file):
                arcname = f"textures/{name}.jpg"
                zf.write(tex_file, arcname=arcname)
                size_kb = os.path.getsize(tex_file) // 1024
                print(f"  [zip]  {arcname}  ({size_kb} KB)")
    size_mb = os.path.getsize(usdz_path) / (1024 * 1024)
    print(f"[OK] USDZ empaquetado: {usdz_path}  ({size_mb:.1f} MB)")

# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 48)
    print("  Sistema Solar AR — generador v2")
    print("=" * 48)

    print("\n[1/3] Descargando texturas NASA...")
    download_textures()

    print("\n[2/3] Generando escena USD...")
    usda_file = "solar_system.usda"
    usdz_file = "solar_system.usdz"
    build_usda(usda_file)

    print("\n[3/3] Empaquetando USDZ...")
    package_usdz(usda_file, usdz_file)

    print("\n" + "=" * 48)
    print("  Archivos generados:")
    print(f"    {usda_file}  (texto USD)")
    print(f"    {usdz_file}  (paquete AR para iPhone)")
    print("=" * 48)
    print("\nSube solar_system.usdz + index.html a GitHub Pages")
    print("y abre la URL en Safari en iPhone para ver la AR.\n")
