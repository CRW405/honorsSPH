import asyncio

import numpy as np
import pyray as rl

from particles import Particles
from renderer import ParticleRenderer

screen_width: int = 500
panel_width: int = 260 #side panel width for UI
window_width: int = 760 #full panel width with UI included
screen_height: int = 500
target_fps: int = 60
speedup: float = 1.0
particle_count: int = 0
particle_size: int = 10  # visual and simulated size of the particles
particle_color: rl.Color = rl.BLUE
smoothing_radius: float = 20.0  # how far to extend the smoothing kernel, eg. how many particles to account for
gravity: float = 9.81 * 20
viscosity: float = 0.2
viscosity_slider_x = 625  # initial position of the viscosity slider handle
density_slider_x = 625 #setting slider to middle of track
rest_density: float = 8.0 
particle_mass: float = 1.0
dragging_viscosity = False
dragging_density = False

async def main() -> None:
    global viscosity_slider_x, viscosity
    global density_slider_x, smoothing_radius, rest_density
    global dragging_viscosity, dragging_density
    global particle_mass
    rl.set_config_flags(rl.FLAG_WINDOW_RESIZABLE | rl.FLAG_WINDOW_HIGHDPI)
    rl.init_window(screen_width, screen_height, "Honors SPH Fluid Sim")
    rl.set_window_size(window_width, screen_height)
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
        delete_start: np.ndarray | None = None
        delete_end: np.ndarray | None = None
        previous_mouse_pos: np.ndarray | None = None
        while not rl.window_should_close():
            particles.screen_width = rl.get_screen_width()
            particles.screen_height = rl.get_screen_height()
            dt: float = rl.get_frame_time() * speedup
            mouse_scale = rl.get_window_scale_dpi()
            mouse_pos = np.array(
                [
                    rl.get_mouse_x() * mouse_scale.x,
                    rl.get_mouse_y() * mouse_scale.y,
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
            previous_mouse_pos = mouse_pos

            if (
                rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT)
                and mouse_pos[0] < screen_width
                ):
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
            particles.update(dt, rho_initial=rest_density, particle_mass=particle_mass)

            rl.begin_drawing()
            rl.clear_background(rl.WHITE)
            rl.draw_text("Fluid Controls", 515, 20, 20, rl.BLACK) #rl draw_text to set fluid controls UI panel title, font size, coordinates and text color
            rl.draw_text("Viscosity", 515, 75, 16, rl.BLACK) #rl draw_text for viscosity slider title
            rl.draw_rectangle(515,100,220,8,rl.GRAY) #drawing out rectangle slider size
            rl.draw_circle(viscosity_slider_x, 104, 8, rl.BLUE) #viscosity slider handle
            mouse_position = rl.get_mouse_position() #mouse current position

            rl.draw_text("Density", 515, 165, 16, rl.BLACK) #density slider title
            rl.draw_rectangle(515, 190, 220, 8, rl.GRAY) #viscosity slider gray track
            rl.draw_circle(density_slider_x, 194, 8, rl.GREEN) # green slider circle

            density_handle_hovered = ( #hovering sensor to check if the mouse is close enough to the slider track
                abs(mouse_position.x - density_slider_x) < 12
                and abs(mouse_position.y - 194) < 12
            )

            viscosity_handle_hovered = ( #hovering sensor to check if the mouse is close enough to the slider track
                abs(mouse_position.x - viscosity_slider_x) < 12
                and abs(mouse_position.y - 104) < 12
            )
            # Start dragging
            if rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT):
              if viscosity_handle_hovered:
                dragging_viscosity = True
            elif density_handle_hovered:
                 dragging_density = True

        # Update viscosity slider while dragging
            if dragging_viscosity and rl.is_mouse_button_down(rl.MOUSE_BUTTON_LEFT):
                viscosity_slider_x = max(523, min(727, int(mouse_position.x)))
                viscosity = (viscosity_slider_x - 523) / (727 - 523) * 2.0
                particles.viscosity = viscosity

        # Update density slider while dragging
            if dragging_density and rl.is_mouse_button_down(rl.MOUSE_BUTTON_LEFT):
                density_slider_x = max(523, min(727, int(mouse_position.x)))
                particle_mass = 0.25 + (density_slider_x - 523) / (727 - 523) * 1.75
# Stop dragging when mouse is released
            if rl.is_mouse_button_released(rl.MOUSE_BUTTON_LEFT):
                dragging_viscosity = False
                dragging_density = False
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
