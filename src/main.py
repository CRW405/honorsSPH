import asyncio

import numpy as np
import pyray as rl

from particles import Particles, create_particle_texture

screen_width: int = 500
screen_height: int = 500
target_fps: int = 30
speedup: float = 1.0


async def main() -> None:
    rl.init_window(screen_width, screen_height, "Honors SPH Fluid Sim")
    rl.set_window_size(screen_width, screen_height)
    rl.set_target_fps(target_fps)

    create_particle_texture()

    random_partcle_amount: int = 100
    particles = Particles(screen_width=screen_width, screen_height=screen_height)
    particles.create_random_particles(random_partcle_amount)

    while not rl.window_should_close():
        dt: float = rl.get_frame_time() * speedup
        rl.begin_drawing()
        rl.clear_background(rl.WHITE)

        if rl.is_mouse_button_down(rl.MOUSE_BUTTON_LEFT):
            mouse_pos = np.array([rl.get_mouse_x(), rl.get_mouse_y()])
            particles.add(mouse_pos, np.array([0.0, 0.0]), 1.0, 1.0)

        particles.update(dt)
        particles.render_textures()

        rl.draw_text(f"Particle Count: {particles.count}", 10, 30, 20, rl.BLACK)
        rl.draw_text(f"FPS: {rl.get_fps()}", 10, 10, 20, rl.BLACK)

        rl.end_drawing()
        await asyncio.sleep(0)
    rl.close_window()


if __name__ == "__main__":
    asyncio.run(main())
