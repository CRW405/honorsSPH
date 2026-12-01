import asyncio

import numpy as np
import pyray as rl

from particles import Particles
from renderer import ParticleRenderer

screen_width: int = 500
screen_height: int = 500
target_fps: int = 60
speedup: float = 1.0
particle_count: int = 2000
particle_size: int = 5
particle_color: rl.Color = rl.BLUE
smoothing_radius: float = 20.0
gravity: float = 9.81 * 10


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
        )
        particles.create_random_particles(particle_count)

        while not rl.window_should_close():
            dt: float = rl.get_frame_time() * speedup
            if rl.is_mouse_button_down(rl.MOUSE_BUTTON_LEFT):
                mouse_pos = np.array([rl.get_mouse_x(), rl.get_mouse_y()])
                particles.add(mouse_pos, np.zeros(2))
            particles.update(dt)

            rl.begin_drawing()
            rl.clear_background(rl.WHITE)
            particle_renderer.render(particles.positions)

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
