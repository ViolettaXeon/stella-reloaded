//! Headless native 64-bit validation of the exact Android resource set.
use std::{path::PathBuf, time::Duration};
use stella_script::{AudioOutputClock, StellaLua};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let data = PathBuf::from(std::env::args().nth(1).expect("resource directory"));
    let runtime = StellaLua::new_with_resolution(&data, 1604, 720)?;
    runtime.enable_local_services()?;
    runtime.set_preferred_language("es_ES")?;
    runtime.boot("scripts/game.lua")?;
    runtime.set_application_active(true)?;
    runtime.post_application_resumed();
    runtime.set_application_audio_active(true)?;
    let mut clock = AudioOutputClock::default();
    let mut draw_commands = 0;
    for _ in 0..600 {
        let state = runtime.audio_output_state();
        let transitions = clock.synchronize(&state, Duration::from_secs_f64(1.0 / 60.0));
        runtime.apply_audio_playback_transitions(&transitions);
        runtime.update(1.0 / 60.0)?;
        draw_commands += runtime.take_render_commands().len();
        runtime.draw()?;
        draw_commands += runtime.take_render_commands().len();
        let state = runtime.audio_output_state();
        let transitions = clock.synchronize(&state, Duration::ZERO);
        runtime.apply_audio_playback_transitions(&transitions);
    }
    runtime.set_application_active(false)?;
    runtime.set_application_audio_active(false)?;
    assert!(draw_commands > 0, "Original scripts must produce render commands");
    println!("PASS native 64-bit Lua: 600 frames, {draw_commands} draw commands, 1604x720");
    Ok(())
}
