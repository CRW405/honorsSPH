import numpy as np
import pyray as rl


class ParticleRenderer:
    def __init__(self, particle_size: int, color: rl.Color) -> None:
        self.particle_size = particle_size
        self.color = color
        image = rl.gen_image_color(particle_size, particle_size, rl.WHITE)
        try:
            self._texture = rl.load_texture_from_image(image)
        finally:
            rl.unload_image(image)

    def render(self, positions: np.ndarray) -> None:
        half_size = self.particle_size / 2
        for x, y in positions:
            rl.draw_texture(
                self._texture,
                int(x - half_size),
                int(y - half_size),
                self.color,
            )

    def close(self) -> None:
        rl.unload_texture(self._texture)
