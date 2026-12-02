//! Exercise the actual startup, classic touch controls and native Toons request.
use std::{path::PathBuf, time::Duration};
use stella_script::{AudioOutputClock, PlatformActionRequest, StellaLua};

fn tick(runtime: &StellaLua, clock: &mut AudioOutputClock, frames: usize) -> Result<(), Box<dyn std::error::Error>> {
    for _ in 0..frames {
        let edges = clock.synchronize(&runtime.audio_output_state(), Duration::from_secs_f64(1.0 / 60.0));
        runtime.apply_audio_playback_transitions(&edges);
        runtime.update(1.0 / 60.0)?;
        runtime.take_render_commands();
        runtime.draw()?;
        runtime.take_render_commands();
    }
    Ok(())
}

fn click(runtime: &StellaLua, clock: &mut AudioOutputClock, x: f64, y: f64) -> Result<(), Box<dyn std::error::Error>> {
    runtime.set_cursor(x, y, true)?;
    tick(runtime, clock, 1)?;
    runtime.set_cursor(x, y, false)?;
    tick(runtime, clock, 2)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let data = PathBuf::from(std::env::args().nth(1).expect("staged game data"));
    let runtime = StellaLua::new_with_resolution(&data, 1280, 575)?;
    runtime.enable_local_services()?;
    runtime.boot("scripts/game.lua")?;
    runtime.set_application_active(true)?;
    runtime.set_application_audio_active(true)?;
    let mut clock = AudioOutputClock::default();
    tick(&runtime, &mut clock, 900)?;
    runtime.execute_source(r#"
        if menuManager:getRoot().name ~= 'revampedClassicTitle' then
            error('startup did not reach classic title: '..tostring(menuManager:getRoot().name))
        end
        if not g_gameStartUpTransitionDone then error('startup transition not complete') end
        if not rovioChannel:isAvailable() then error('restored Toons unavailable') end
    "#)?;
    println!("PASS full original startup reaches classic title");
    click(&runtime, &mut clock, 1280.0 - 575.0 * 0.17, 575.0 * 0.87)?;
    let requests = runtime.take_platform_action_requests();
    assert!(matches!(requests.as_slice(), [PlatformActionRequest::OpenUrl { url }]
        if url == "https://toonstvclassicremastered.netlify.app/"), "Unexpected Toons launch: {requests:?}");
    println!("PASS real title touch emits exactly the requested HTTPS Toons URL");
    runtime.set_application_active(false)?;
    runtime.set_application_audio_active(false)?;
    runtime.set_application_active(true)?;
    runtime.set_application_audio_active(true)?;
    tick(&runtime, &mut clock, 3)?;
    runtime.execute_source("if menuManager:getRoot().name ~= 'revampedClassicTitle' then error('resume lost title') end")?;
    println!("PASS native pause/resume retains classic menu");
    click(&runtime, &mut clock, 575.0 * 0.075, 575.0 * 0.92)?;
    runtime.execute_source("if not menuManager:getRoot():getChild('classicSounds').visible then error('options did not open') end")?;
    println!("PASS classic settings touch exposes options");
    click(&runtime, &mut clock, 575.0 * 0.36, 575.0 * 0.92)?;
    runtime.execute_source("if SettingsWrapper:isAudioEnabled() then error('sound toggle did not mute') end")?;
    click(&runtime, &mut clock, 575.0 * 0.36, 575.0 * 0.92)?;
    runtime.execute_source("if not SettingsWrapper:isAudioEnabled() then error('sound toggle did not restore') end")?;
    println!("PASS sound control toggles and restores persisted audio setting");
    click(&runtime, &mut clock, 640.0, 575.0 * 0.555)?;
    tick(&runtime, &mut clock, 360)?;
    runtime.execute_source(r#"
        if menuManager:getRoot().name == 'revampedClassicTitle' then error('Play did not leave title') end
        if levelName ~= 'Chapter01' then error('Play selected unexpected map: '..tostring(levelName)) end
    "#)?;
    println!("PASS classic Play touch enters original Chapter01 map");
    runtime.execute_source("rovioChannel:openView('', 'map_screen')")?;
    let requests = runtime.take_platform_action_requests();
    assert!(requests.iter().any(|request| matches!(request, PlatformActionRequest::OpenUrl {url}
        if url == "https://toonstvclassicremastered.netlify.app/")));
    println!("PASS existing map Toons route uses restored viewer");
    runtime.execute_source("LevelLoad.transitionToMenu('IslandMap')")?;
    tick(&runtime, &mut clock, 360)?;
    runtime.execute_source("if menuManager:getRoot().name ~= 'revampedClassicTitle' then error('Home did not return: root='..tostring(menuManager:getRoot().name)..' level='..tostring(levelName)..' startup='..tostring(g_gameStartUpTransitionDone)..' wrapper='..tostring(gotoMenuLevel == ui.revampedGotoMenuLevel)) end")?;
    println!("PASS original map Home transition returns to classic title");
    runtime.set_application_active(false)?;
    runtime.set_application_audio_active(false)?;
    Ok(())
}
