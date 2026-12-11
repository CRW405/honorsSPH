import asyncio

import numpy as np
import pyray as rl

from particles import Particles
from renderer import ParticleRenderer

screen_width: int = 500
screen_height: int = 500
target_fps: int = 60
speedup: float = 1.0
particle_count: int = 0
particle_size: int = 10  # visual and simulated size of the particles
particle_color: rl.Color = rl.BLUE
smoothing_radius: float = 20.0  # how far to extend the smoothing kernel, eg. how many particles to account for
gravity: float = 9.81 * 20
viscosity: float = 0.2


def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


async def main() -> None:
    rl.set_config_flags(rl.FLAG_WINDOW_RESIZABLE | rl.FLAG_WINDOW_HIGHDPI)
    rl.init_window(screen_width, screen_height, "Honors SPH Fluid Sim")
    rl.set_window_size(screen_width, screen_height)
    rl.set_target_fps(target_fps)

    particle_renderer: ParticleRenderer | None = None

    try:
        particle_renderer = ParticleRenderer(particle_size, particle_color)

        particles = Particles(
            smoothing_radius=smoothing_radius,
            screen_width=screen_width,
            screen_height=screen_height,
            gravity=gravity,
            particle_radius=particle_size / 2,
            viscosity=viscosity,
        )
        particles.create_random_particles(particle_count)

        current_rho_initial: float = particles.rho_initial
        current_speedup: float = speedup
        current_viscosity: float = viscosity
        selected_param: int = 1  # 1: Density, 2: Speed, 3: Fluidity

        spawn_start: np.ndarray | None = None
        spawn_end: np.ndarray | None = None
        delete_start: np.ndarray | None = None
        delete_end: np.ndarray | None = None
        previous_mouse_pos: np.ndarray | None = None

        while not rl.window_should_close():
            scale = rl.get_window_scale_dpi()
            scale_x = scale.x if scale.x > 0.0 else 1.0
            scale_y = scale.y if scale.y > 0.0 else 1.0

            raw_w = float(rl.get_screen_width())
            raw_h = float(rl.get_screen_height())
            particles.screen_width = int(raw_w)
            particles.screen_height = int(raw_h)

            if rl.is_key_pressed(rl.KEY_ONE):
                selected_param = 1
            elif rl.is_key_pressed(rl.KEY_TWO):
                selected_param = 2
            elif rl.is_key_pressed(rl.KEY_THREE):
                selected_param = 3
            elif rl.is_key_pressed(rl.KEY_TAB):
                selected_param = (selected_param % 3) + 1

            if rl.is_key_pressed(rl.KEY_R):
                current_rho_initial = 8.0
                current_speedup = speedup
                current_viscosity = viscosity

            delta_dir = 0.0
            if rl.is_key_down(rl.KEY_RIGHT):
                delta_dir += 1.0
            if rl.is_key_down(rl.KEY_LEFT):
                delta_dir -= 1.0

            if delta_dir != 0.0:
                if selected_param == 1:
                    current_rho_initial = _clamp(
                        current_rho_initial + delta_dir * 0.5, 1.0, 25.0
                    )
                elif selected_param == 2:
                    current_speedup = _clamp(
                        current_speedup + delta_dir * 0.05, 0.1, 3.0
                    )
                elif selected_param == 3:
                    current_viscosity = _clamp(
                        current_viscosity + delta_dir * 0.05, 0.0, 2.0
                    )

            particles.rho_initial = current_rho_initial
            particles.viscosity = current_viscosity

            dt: float = min(rl.get_frame_time() * current_speedup, 1.0 / 60.0)

            mouse_pos = np.array(
                [
                    float(rl.get_mouse_x()) * scale_x,
                    float(rl.get_mouse_y()) * scale_y,
                ],
                dtype=float,
            )

            right_down = rl.is_mouse_button_down(rl.MOUSE_BUTTON_RIGHT)
            right_released = rl.is_mouse_button_released(rl.MOUSE_BUTTON_RIGHT)
            if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_RIGHT):
                delete_start = mouse_pos
                delete_end = mouse_pos
            if delete_start is not None and right_down:
                delete_end = mouse_pos
            if delete_start is not None and right_released:
                particles.remove_volume(delete_start, mouse_pos)
                delete_start = None
                delete_end = None
            if (
                previous_mouse_pos is not None
                and not right_down
                and not right_released
                and delete_start is None
            ):
                particles.push_from_cursor(
                    mouse_pos, mouse_pos - previous_mouse_pos
                )

            if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT):
                spawn_start = mouse_pos
            if spawn_start is not None and rl.is_mouse_button_down(
                rl.MOUSE_BUTTON_LEFT
            ):
                spawn_end = mouse_pos
            if spawn_start is not None and rl.is_mouse_button_released(
                rl.MOUSE_BUTTON_LEFT
            ):
                particles.add_volume(spawn_start, mouse_pos)
                spawn_start = None
                spawn_end = None

            previous_mouse_pos = mouse_pos
            particles.update(dt)

            rl.begin_drawing()
            rl.clear_background(rl.WHITE)
            particle_renderer.render(particles.positions)
            if spawn_start is not None and spawn_end is not None:
                left, top = np.minimum(spawn_start, spawn_end).astype(int)
                width, height = np.abs(spawn_end - spawn_start).astype(int)
                rl.draw_rectangle_lines(
                    int(left), int(top), int(width), int(height), particle_color
                )
            if delete_start is not None and delete_end is not None:
                left, top = np.minimum(delete_start, delete_end).astype(int)
                width, height = np.abs(delete_end - delete_start).astype(int)
                rl.draw_rectangle_lines(
                    int(left), int(top), int(width), int(height), rl.RED
                )

            rl.draw_text(f"Particle Count: {particles.count}", 10, 30, 20, rl.BLACK)
            rl.draw_text(f"FPS: {rl.get_fps()}", 10, 10, 20, rl.BLACK)

            p1 = ">" if selected_param == 1 else " "
            p2 = ">" if selected_param == 2 else " "
            p3 = ">" if selected_param == 3 else " "
            rl.draw_text(
                f"{p1} [1] Density (rho_0): {current_rho_initial:.1f}",
                10,
                60,
                18,
                rl.DARKBLUE if selected_param == 1 else rl.BLACK,
            )
            rl.draw_text(
                f"{p2} [2] Speed: {current_speedup:.2f}x",
                10,
                82,
                18,
                rl.DARKBLUE if selected_param == 2 else rl.BLACK,
            )
            rl.draw_text(
                f"{p3} [3] Fluidity (visc): {current_viscosity:.2f}",
                10,
                104,
                18,
                rl.DARKBLUE if selected_param == 3 else rl.BLACK,
            )
            rl.draw_text(
                "Left/Right: adjust | 1-3/Tab: select | R: reset",
                10,
                126,
                15,
                rl.DARKGRAY,
            )

            rl.end_drawing()
            await asyncio.sleep(0)
    finally:
        try:
            if particle_renderer is not None:
                particle_renderer.close()
        finally:
            rl.close_window()


if __name__ == "__main__":
    asyncio.run(main())