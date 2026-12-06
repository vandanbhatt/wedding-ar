"""
Prepare 100% clean, matching stage textures:
1. output/textures/ground_pure_grass.png — 100% pure green grass (no sherwani!), rich lawn depth,
   soft ambient shadow under center couple, scattered blush rose petals around rim.
2. output/textures/card_stage_backdrop.jpg — Frosted blush-cream glass arch + clear top date
   "29 . 1 . 2027" below "SAVE THE DATE" + clean bottom date "29.1.2027".
3. Ensure output/textures/stage_gold_plaque.png has Vandan & Riddhi / 29 . 1 . 2027 / rivawedding.online.
"""
import os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

random.seed(7)
np.random.seed(7)

# 1. Pure Green Grass Lawn (1024 x 1024)
photo = Image.open('output/JAI_3712.jpg').convert('RGB')
pw, ph = photo.size
# Crop strictly right-side pure lawn (x=2980..3700, y=3800..5200) -> 720x1400
grass_crop = photo.crop((2980, 3800, min(pw - 10, 3700), min(ph - 10, 5200)))
# Tile horizontally cleanly by mirror-flipping + blending seam
tile_w = 512
left_tile = grass_crop.crop((0, 150, tile_w, 150 + 1024)).resize((512, 1024), Image.Resampling.LANCZOS)
right_tile = left_tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
lawn = Image.new('RGB', (1024, 1024))
lawn.paste(left_tile, (0, 0))
lawn.paste(right_tile, (512, 0))

# Slightly deepen & add natural fine grass blade texture so it looks lush in 3D AR lighting
arr = np.array(lawn, dtype=np.float32)
# Rich emerald lawn balance (reduce blown-out bright highlight slightly)
arr[:, :, 0] *= 0.80
arr[:, :, 1] *= 0.88
arr[:, :, 2] *= 0.72
# Add delicate organic grass-blade micro variation
noise = np.random.normal(0, 5.5, (1024, 1024, 1))
noise = np.repeat(noise, 3, axis=2)
# Slight vertical streak blur for grass blade feel
arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
lawn = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(0.6)).convert('RGBA')

# Soft radial ambient contact shadow in center (under couple)
shadow = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
sdraw = ImageDraw.Draw(shadow)
sdraw.ellipse((240, 260, 784, 720), fill=(15, 28, 10, 115))
shadow = shadow.filter(ImageFilter.GaussianBlur(55))
lawn = Image.alpha_composite(lawn, shadow)

# Scatter dainty blush-pink & cream rose petals around the outer turf ring
petal_layer = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
pdraw = ImageDraw.Draw(petal_layer)
for _ in range(42):
    ang = random.uniform(0, 2 * np.pi)
    rad = random.uniform(220, 455)
    cx = int(512 + rad * np.cos(ang))
    cy = int(512 + rad * np.sin(ang))
    rw = random.randint(9, 17)
    rh = random.randint(6, 12)
    col = random.choice([
        (240, 178, 184, 235),
        (248, 200, 206, 230),
        (252, 224, 218, 225),
        (232, 162, 172, 235),
    ])
    p_tmp = Image.new('RGBA', (50, 50), (0, 0, 0, 0))
    ImageDraw.Draw(p_tmp).ellipse((25 - rw, 25 - rh, 25 + rw, 25 + rh), fill=col)
    p_rot = p_tmp.rotate(random.uniform(0, 180))
    petal_layer.paste(p_rot, (cx - 25, cy - 25), p_rot)
lawn = Image.alpha_composite(lawn, petal_layer)

# Circular alpha feather around outer rim so it fits cleanly inside oval pedestal
circle_mask = Image.new('L', (1024, 1024), 0)
ImageDraw.Draw(circle_mask).ellipse((18, 18, 1006, 1006), fill=255)
circle_mask = circle_mask.filter(ImageFilter.GaussianBlur(14))
lawn.putalpha(circle_mask)
lawn.save('output/textures/ground_pure_grass.png', format='PNG')
print('Saved 100% pure emerald grass lawn -> output/textures/ground_pure_grass.png')

# 2. Ensure card_stage_backdrop.jpg has clear "29 . 1 . 2027" below SAVE THE DATE
bd = Image.open('output/textures/card_stage_backdrop.jpg').convert('RGB')
bdraw = ImageDraw.Draw(bd)
# Sample color right below SAVE THE DATE at y=166..190
top_font = ImageFont.truetype('output/Cinzel.ttf', 23)
top_date = '29 . 1 . 2027'
bb = bdraw.textbbox((0, 0), top_date, font=top_font)
tw = bb[2] - bb[0]
tx = (bd.width - tw) // 2
ty = 166
bdraw.text((tx + 1, ty + 1), top_date, font=top_font, fill=(235, 220, 205))
bdraw.text((tx, ty), top_date, font=top_font, fill=(138, 105, 68))
bd.save('output/textures/card_stage_backdrop.jpg', format='JPEG', quality=95)
print('Updated top date on output/textures/card_stage_backdrop.jpg')
