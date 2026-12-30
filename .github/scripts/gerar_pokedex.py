from io import BytesIO
import random
import re
import time
import requests
from PIL import Image, ImageSequence

# 1. Sorteia um Pokémon (1ª geração: 1 a 151)
poke_id = random.randint(1, 151)
res = requests.get(f"https://pokeapi.co/api/v2/pokemon/{poke_id}", timeout=20)
res.raise_for_status()
data = res.json()

nome = data["name"].capitalize()
tipos = " / ".join(t["type"]["name"].upper() for t in data["types"])

sprite_url = (
    data.get("sprites", {})
    .get("versions", {})
    .get("generation-v", {})
    .get("black-white", {})
    .get("animated", {})
    .get("front_default")
    or data["sprites"]["front_default"]
)

# 2. Carrega a Pokédex e redimensiona para gerar um GIF leve
base = Image.open("pokedex.png").convert("RGBA")
largura_alvo = 320
altura_alvo = int(base.height * (largura_alvo / base.width))
base = base.resize((largura_alvo, altura_alvo), Image.Resampling.LANCZOS)

# Coordenadas da tela principal da pokedex.png
tela_x = int(base.width * 0.21)
tela_y = int(base.height * 0.28)
tela_w = int(base.width * 0.49)
tela_h = int(base.height * 0.26)

# 3. Baixa o sprite animado do Pokémon e calcula o encaixe na tela
sprite_res = requests.get(sprite_url, timeout=20)
sprite_res.raise_for_status()
sprite_img = Image.open(BytesIO(sprite_res.content))

max_w = int(tela_w * 0.80)
max_h = int(tela_h * 0.82)
escala = min(max_w / sprite_img.width, max_h / sprite_img.height, 2.2)
novo_w = max(1, int(sprite_img.width * escala))
novo_h = max(1, int(sprite_img.height * escala))

pos_x = tela_x + (tela_w - novo_w) // 2
pos_y = tela_y + (tela_h - novo_h) // 2

# 4. Combina cada quadro do Pokémon dentro da Pokédex
frames = []
durations = []

for frame in ImageSequence.Iterator(sprite_img):
    durations.append(frame.info.get("duration", 80) or 80)
    sprite_rgba = frame.convert("RGBA").resize((novo_w, novo_h), Image.Resampling.NEAREST)
    quadro = base.copy()
    quadro.alpha_composite(sprite_rgba, (pos_x, pos_y))
    frames.append(quadro)

frames[0].save(
    "pokedex-atual.gif",
    save_all=True,
    append_images=frames[1:],
    duration=durations,
    loop=0,
    disposal=2,
)

# 5. Atualiza o README.md (?v= força o GitHub a atualizar a imagem sem cache)
versao = int(time.time())
bloco = f"""<!-- POKEDEX:START -->
<p align="center">
  <img src="./pokedex-atual.gif?v={versao}" alt="Pokédex - {nome}" width="260" /><br/>
  <strong>#{poke_id:03d} - {nome}</strong><br/>
  <sub>Tipo: {tipos}</sub>
</p>
<!-- POKEDEX:END -->"""

with open("README.md", "r", encoding="utf-8") as f:
    readme = f.read()

atualizado = re.sub(
    r"<!-- POKEDEX:START -->[\s\S]*?<!-- POKEDEX:END -->",
    lambda _: bloco,
    readme,
)

with open("README.md", "w", encoding="utf-8") as f:
    f.write(atualizado)
