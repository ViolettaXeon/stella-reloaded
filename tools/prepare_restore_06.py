"""Restore the original functional island menu while retaining the loading overlay."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

root = Path(__file__).resolve().parent
relative = Path('scripts/menus/StartSequencePage.lua')
source = root / 'mods/0.3/data' / relative
target = root / 'mods/0.6/data' / relative
target.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source, target)
text = target.read_text()
assert 'RevampedClassicTitle' not in text
assert 'installClassicNavigation' not in text
tool = root / 'rehost/target/android/stella-tool'
level = root / 'mods/0.6/data/levels/IslandMap.lua'
level.parent.mkdir(parents=True, exist_ok=True)
native_level = root / 'island-map-original-native64.luac'
subprocess.run([str(tool), 'transcode-lua', str(root / 'recovered/data/levels/IslandMap.lua'), str(native_level)], check=True)
subprocess.run([str(tool), 'wrap-lua-text', str(native_level), str(level), '--chunk-name', '@original/IslandMap.lua'], check=True)
wrapped = '-- Revamped: original island level with a small Play position adjustment\n' + level.read_text().split('\n', 1)[1]
wrapped = wrapped.replace('return __stella_chunk(...)', '__stella_chunk(...)')
level.write_text(wrapped + '''
-- Original functional island, with Play lowered slightly as requested.
-- Move the authored world object so its original hit area follows the artwork.
if world and world.PlayButton_1 then
    world.PlayButton_1.y = world.PlayButton_1.y + 0.4
end
''')
report = {
    'version': '0.6-native',
    'root_cause': 'The 0.4/0.5 gotoMenuLevel wrapper redirected IslandMap and MainMenu to the decorative classic title.',
    'fix': 'Use the original APK startup chunk plus the loading-only 0.3 overlay; do not install the classic navigation wrapper.',
    'original_scripts_preserved': ['scripts/menus/island/IslandMap.lua', 'scripts/menus/island/IslandEventManager.lua', 'scripts/menus/island/CollectionRoom.lua'],
    'startup_override_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
    'startup_identical_to_loading_only_03': source.read_bytes() == target.read_bytes(),
    'play_button_downward_offset_physics_units': 0.4,
    'play_hit_target_moves_with_original_world_object': True,
    'original_island_level_sha256': hashlib.sha256((root / 'recovered/data/levels/IslandMap.lua').read_bytes()).hexdigest(),
    'retained_features': ['native ARM64 engine', 'adaptive and themed icons', 'original Helipig/Spacepig loading animations', 'lower foreground foliage', 'Toons.TV restoration route'],
    'save_data_modified': False,
    'game_progress_unlocks_modified': False,
}
(root / 'restored-menu-0.6.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
