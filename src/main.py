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


async def main() -> None:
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

        spawn_start: np.ndarray | None = None
        spawn_end: np.ndarray | None = None
        while not rl.window_should_close():
            dt: float = min(rl.get_frame_time() * speedup, 1.0 / 60.0) 
            mouse_pos = np.array([rl.get_mouse_x(), rl.get_mouse_y()], dtype=float)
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

            rl.draw_text(f"Particle Count: {particles.count}", 10, 30, 20, rl.BLACK)
            rl.draw_text(f"FPS: {rl.get_fps()}", 10, 10, 20, rl.BLACK)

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
