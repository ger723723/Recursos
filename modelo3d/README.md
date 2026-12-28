# Modelo 3D del dúplex · opción A

- `casa.py`: la casa, con las medidas del plano en centímetros.
- `render.py`: las imágenes fijas. `python render.py salida 1 32 [vista ...]`
- `video.py`: los cuadros del recorrido. `python video.py carpeta`
- `montar.py`: arma el video con rótulos. `TRABAJO=carpeta python montar.py recorrido.mp4` (la carpeta tiene `vid/` con los cuadros y la fuente Archivo: `archivo500.ttf`, `archivo700.ttf`).

Se corre con el módulo de Blender para Python: `pip install bpy` (Python 3.13).

- `foto.py`: materiales fotografiados y cielo real. Usa `texturas/` (Poly Haven y ambientCG, CC0).
