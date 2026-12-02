"""Assemble Stella's original house for the classic title, without new artwork.

The source map's numeric transforms are preserved. The two nonvisual Flash
transition anchors and all gameplay objects are omitted from the decoration.
"""
from pathlib import Path
import hashlib
import json
import re

root = Path(__file__).resolve().parent
source = root / 'decompiled/house-map-chapter1.lua'
text = source.read_text()
objects = []
for match in re.finditer(r'^    ([A-Za-z0-9_]+) = \{\n(.*?)^    \}', text, re.M | re.S):
    body = match.group(2)
    if 'definition = ' not in body:
        continue
    entry = {}
    for name, value in re.findall(r'^        (\w+) = ([^\n,]+)', body, re.M):
        if value.startswith('"'):
            entry[name] = value.strip('"')
        elif value in ('true', 'false'):
            entry[name] = value == 'true'
        else:
            try:
                entry[name] = float(value)
            except ValueError:
                continue
    definition = entry.get('definition', '')
    if ('x' in entry and 'y' in entry and -67.5 < entry['x'] < -59.8
            and -9.6 < entry['y'] < -6.0
            and definition.startswith(('BLOCK_HOMETREE_', 'BLOCK_STELLASHOUSE_'))):
        objects.append(entry)
objects.sort(key=lambda value: (value.get('z_order', 0), value['name']))
assert len(objects) == 61
roof = next(value for value in objects if value['definition'] == 'BLOCK_STELLASHOUSE_ROOF')
origin_x, origin_y = roof['x'], -6.545
parts = []
for entry in objects:
    sprite = entry['definition'].removesuffix('_ANIMATED')
    parts.append({
        'name': entry['name'], 'sprite': sprite,
        # Authored physics coordinates -> original atlas pixel coordinates:
        # physicsToWorld=20 and the house definitions' sprite scale=0.1.
        'x': (entry['x'] - origin_x) * 200,
        'y': (entry['y'] - origin_y) * 200,
        'angle': entry.get('angle', 0),
        'scaleX': entry.get('scaleX', 1) * (-1 if entry.get('horFlip', False) else 1),
        'scaleY': entry.get('scaleY', 1) * (-1 if entry.get('verFlip', False) else 1),
        'z': entry.get('z_order', 0),
    })

# The reference title's bamboo walkway extends beyond the swing. Repeat one
# original plank to match that edge while keeping the house's authored parts.
extension = dict(next(part for part in parts if part['name'] == 'BLOCK_HOMETREE_PLATFORM_2_10'))
extension['name'] = 'revamped_title_walkway_extension'
extension['x'] += 135
parts.append(extension)
parts.sort(key=lambda value: (value['z'], value['name']))

def lua(value):
    if isinstance(value, dict):
        return '{' + ','.join('[' + json.dumps(k) + ']=' + lua(v) for k, v in value.items()) + '}'
    if isinstance(value, list):
        return '{' + ','.join(lua(v) for v in value) + '}'
    return json.dumps(value, ensure_ascii=True)

overlay = (root / 'classic-house-0.5.lua').read_text().replace('__HOUSE_PARTS__', lua(parts))
startup = (root / 'mods/0.4/data/scripts/menus/StartSequencePage.lua').read_text()
draw_boundary = '    ui.Frame.draw(self, ...)'
assert startup.count(draw_boundary) == 1
startup = startup.replace(draw_boundary, '    self:drawHouse()\n' + draw_boundary, 1)
mountain = 'atHeight("THEME_HOMETREE_ISLAND_1", width * 0.53, height * 0.78, height * 0.88)'
assert startup.count(mountain) == 1
startup = startup.replace(mountain,
    'atHeight("THEME_HOMETREE_ISLAND_1", width * 0.5 - height * 0.11, height * 0.748, height * 0.88)')
target = root / 'mods/0.5/data/scripts/menus/StartSequencePage.lua'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(startup + '\n' + overlay)
report = {
    'source_apk': 'Angry Birds Stella Android 1.1.5 (1152)',
    'source_map': 'levels/Chapter01.lua',
    'source_map_sha256': hashlib.sha256((root / 'recovered/data/levels/Chapter01.lua').read_bytes()).hexdigest(),
    'source_atlases': ['TREE_BLOCKS_SHEET_0', 'TREE_BLOCKS_SHEET_1'],
    'reference': 'user screenshot of the original Stella 1.0 title',
    'original_artwork': True, 'generated_artwork': False,
    'authored_house_parts': len(objects), 'reference_walkway_extensions': 1, 'parts': parts,
    'reference_layout': {'logo_height_fraction': 0.22, 'play_height_fraction': 0.256,
        'play_center_y_fraction': 0.505, 'house_floor_y_fraction': 0.931,
        'mountain_position': 'right of Play, matched to the supplied 1000x625 reference'},
}
(root / 'house-assets-0.5.json').write_text(json.dumps(report, indent=2))
print('Prepared', len(parts), 'original house pieces')
