"""Layer the classic title and restored Toons route over version 0.3 assets."""
from pathlib import Path
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parent
output = root / 'mods/0.4/data'
startup = output / 'scripts/menus/StartSequencePage.lua'
startup.parent.mkdir(parents=True, exist_ok=True)
startup.write_text((root / 'mods/0.3/data/scripts/menus/StartSequencePage.lua').read_text()
                   + '\n' + (root / 'classic-title-0.4.lua').read_text())
relative = 'scripts_common/cloud/channel/ChannelManager.lua'
original = root / 'recovered/data' / relative
native = root / 'channel-original-native64.luac'
wrapper = root / 'channel-original-native64.lua'
tool = root / 'rehost/target/android/stella-tool'
subprocess.run([str(tool), 'transcode-lua', str(original), str(native)], check=True)
subprocess.run([str(tool), 'wrap-lua-text', str(native), str(wrapper),
                '--chunk-name', '@original/ChannelManager.lua'], check=True)
source = '-- Revamped: original channel class with fan-restoration launch route\n' + wrapper.read_text().split('\n', 1)[1]
source = source.replace('return __stella_chunk(...)', '__stella_chunk(...)')
destination = output / relative
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(source + '\n' + (root / 'toons-channel-0.4.lua').read_text())
(root / 'classic-title-assets-0.4.json').write_text(json.dumps({
    'reference': 'user-provided screenshot of Stella 1.0 title',
    'implementation': 'native Lua UI recreation using unmodified 1.1.5 APK artwork',
    'new_game_artwork': False,
    'sprites': ['AB_STELLA_LOGO_MAINMENU', 'BTN_PLAY', 'ICON_TOONS_TV',
        'LEVEL_END_CORNER_STAR', 'THEME_HOMETREE_BG_SKY', 'THEME_HOMETREE_CLOUDS1',
        'THEME_HOMETREE_CLOUDS2', 'THEME_HOMETREE_ISLAND_1', 'THEME_HOMETREE_ISLAND2',
        'THEME_HOMETREE_ISLAND3'],
    'original_channel_bytecode_sha256': hashlib.sha256(original.read_bytes()).hexdigest(),
    'toons_url': 'https://toonstvclassicremastered.netlify.app/'
}, indent=2))
print('Prepared classic title and Toons channel overrides')
