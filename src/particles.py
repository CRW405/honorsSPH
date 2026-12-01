import numpy as np
import pyray as rl
import scipy as sp

PARTICLE_SIZE: int = 10
DEFAULT_GRAVITY: float = 9.81 * 10

_particle_texture: rl.Texture2D


def create_particle_texture() -> None:
    global _particle_texture
    image: rl.Image = rl.gen_image_color(PARTICLE_SIZE, PARTICLE_SIZE, rl.WHITE)
    _particle_texture = rl.load_texture_from_image(image)
    rl.unload_image(image)


class Particles:
    positions: np.ndarray
    velocities: np.ndarray
    densities: np.ndarray
    pressures: np.ndarray
    pressure_forces: np.ndarray
    color: rl.Color  # We can turn this into some sort of index -> color map later on if we want per particle colors
    count: int
    smoothing_radius: float

    def __init__(
        self,
        color: rl.Color = rl.BLUE,
        smoothing_radius: float = 20.0,
        screen_width: int = 500,
        screen_height: int = 500,
        gravity: float = DEFAULT_GRAVITY,
    ) -> None:
        self._capacity = 0
        self._positions = np.empty((0, 2))
        self._velocities = np.empty((0, 2))

        self.positions = self._positions
        self.velocities = self._velocities
        self.densities = np.empty(0)
        self.pressures = np.empty(0)
        self.pressure_forces = np.empty((0, 2))
        self.color = color
        self.count = 0
        self.smoothing_radius = smoothing_radius
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.gravity = gravity

    def _ensure_capacity(self, required: int) -> None:
        if required <= self._capacity:
            return

        new_capacity = max(required, 16, self._capacity * 2)
        positions = np.empty((new_capacity, 2))
        velocities = np.empty((new_capacity, 2))
        positions[: self.count] = self.positions
        velocities[: self.count] = self.velocities

        self._positions = positions
        self._velocities = velocities
        self.positions = positions[: self.count]
        self.velocities = velocities[: self.count]
        self._capacity = new_capacity

    def add(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
        density: float,
        pressure: float,
    ) -> None:
        self._ensure_capacity(self.count + 1)

        self._positions[self.count] = position
        self._velocities[self.count] = velocity
        self.count += 1

        # Keep the public arrays as views of only the active particles.
        self.positions = self._positions[: self.count]
        self.velocities = self._velocities[: self.count]
        self.densities = np.append(self.densities, density)
        self.pressures = np.append(self.pressures, pressure)
        # Forces are recomputed from scratch on the next update.
        self.pressure_forces = np.empty((0, 2))

    def remove(self, index: int) -> None:
        self.positions = np.delete(self.positions, index, axis=0)
        self.velocities = np.delete(self.velocities, index, axis=0)
        self.densities = np.delete(self.densities, index)
        self.pressures = np.delete(self.pressures, index)
        self.pressure_forces = np.empty((0, 2))
        self.count -= 1

        self._positions = self.positions
        self._velocities = self.velocities
        self._capacity = self.count

    def create_random_particles(self, amount: int) -> None:
        self.positions = np.random.rand(amount, 2) * np.array(
            [self.screen_width, self.screen_height]
        )
        self.velocities = np.random.rand(amount, 2) * 50 - 25
        self.densities = np.zeros(amount)
        self.pressures = np.zeros(amount)
        self.pressure_forces = np.empty((0, 2))
        self.count = amount

        self._positions = self.positions
        self._velocities = self.velocities
        self._capacity = amount

    def render_textures(self) -> None:
        draw_texture = rl.draw_texture
        texture = _particle_texture
        color = self.color
        half_size = PARTICLE_SIZE / 2

        for x, y in self.positions:
            draw_texture(texture, int(x - half_size), int(y - half_size), color)

    def _neighbor_pairs(
        self, radius: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        if len(self.positions) < 2:
            empty_indices = np.empty(0, dtype=np.intp)
            return (
                empty_indices,
                empty_indices,
                np.empty((0, 2)),
                np.empty(0),
            )

        tree = sp.spatial.cKDTree(self.positions)
        pairs = tree.query_pairs(radius, output_type="ndarray")

        if len(pairs) == 0:
            empty_indices = np.empty(0, dtype=np.intp)
            return (
                empty_indices,
                empty_indices,
                np.empty((0, 2)),
                np.empty(0),
            )

        first = pairs[:, 0]
        second = pairs[:, 1]
        deltas = self.positions[first] - self.positions[second]
        distances = np.linalg.norm(deltas, axis=1)

        # The kernel is zero at the smoothing radius, so drop boundary pairs.
        keep = distances < radius
        return first[keep], second[keep], deltas[keep], distances[keep]

    def density(
        self,
        mass: float = 1.0,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        count = len(self.positions)
        if count == 0:
            self.densities = np.empty(0)
            return

        if neighbors is None:
            neighbors = self._neighbor_pairs(self.smoothing_radius)

        first, second, _, distances = neighbors
        weights = mass * (1.0 - (distances / self.smoothing_radius))

        # Every particle contributes its own weight (r = 0).
        densities = np.full(count, mass, dtype=float)
        if len(first) > 0:
            densities += np.bincount(first, weights=weights, minlength=count)
            densities += np.bincount(second, weights=weights, minlength=count)

        self.densities = densities

    """
    p = k * (rho_{i} - rho{0}) 
    where k is the stiffness constant / imcompressable the fluid is 
    rho_{i} = self.densities
    rho_{0} = inital density
    """

    def pressure(self, rho_initial: float = 30.0, k: float = 200.0) -> None:
        self.pressures = k * (self.densities - rho_initial)
        # clamp negative pressure to 0 since fluids don't pull
        np.maximum(self.pressures, 0.0, out=self.pressures)

    def pressure_force(
        self,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        count = len(self.positions)
        if count == 0:
            self.pressure_forces = np.empty((0, 2))
            return

        if neighbors is None:
            neighbors = self._neighbor_pairs(self.smoothing_radius)

        forces = np.zeros((count, 2))
        first, second, deltas, distances = neighbors

        # Skip coincident particles, matching the old r > 0 check.
        moving = distances > 0.0
        first = first[moving]
        second = second[moving]
        deltas = deltas[moving]
        distances = distances[moving]

        if len(first) > 0:
            weights = 1.0 - (distances / self.smoothing_radius)
            direction = deltas / distances[:, np.newaxis]
            scale = (self.pressures[first] + self.pressures[second]) * weights
            contributions = scale[:, np.newaxis] * direction

            # Equal and opposite force on each particle in the pair.
            np.add.at(forces, first, contributions)
            np.add.at(forces, second, -contributions)

        self.pressure_forces = forces

    """
    change in x positions' 
    distance formula \\sqrt{(x_i - x_j)^2 - (y_i - y_j)^2} 
    to get the unit normal vector (change of x / distance) to update the positons of the particles so that they stick together
    """

    def separate_particles(
        self, min_dist: float = float(PARTICLE_SIZE), stiffness: float = 0.5
    ) -> None:
        count = len(self.positions)
        if count < 2:
            return

        neighbors = self._neighbor_pairs(min_dist)
        first, second, deltas, distances = neighbors

        # Coincident particles have no direction to separate along.
        moving = distances > 0.0
        first = first[moving]
        second = second[moving]
        deltas = deltas[moving]
        distances = distances[moving]

        if len(first) == 0:
            return

        overlap = (min_dist - distances) * 0.5 * stiffness
        normal = deltas / distances[:, np.newaxis]
        displacement = normal * overlap[:, np.newaxis]

        np.add.at(self.positions, first, displacement)
        np.add.at(self.positions, second, -displacement)

    def container_collide(self) -> None:
        half_size = PARTICLE_SIZE / 2

        # floor collision
        floor = self.positions[:, 1] > self.screen_height - half_size
        self.positions[floor, 1] = self.screen_height - half_size
        self.velocities[floor, 1] *= -0.5  # bounce

        # ceiling collision
        ceiling = self.positions[:, 1] < half_size
        self.positions[ceiling, 1] = half_size
        self.velocities[ceiling, 1] *= -0.5

        # right wall collision
        right = self.positions[:, 0] > self.screen_width - half_size
        self.positions[right, 0] = self.screen_width - half_size
        self.velocities[right, 0] *= -0.5

        # left wall collision
        left = self.positions[:, 0] < half_size
        self.positions[left, 0] = half_size
        self.velocities[left, 0] *= -0.5

    def update(self, dt: float) -> None:
        if len(self.positions) == 0:
            return

        # Both density and pressure forces use the same neighbor list.
        neighbors = self._neighbor_pairs(self.smoothing_radius)
        self.density(neighbors=neighbors)
        self.pressure()
        self.pressure_force(neighbors=neighbors)

        self.velocities[:, 1] += self.gravity * dt
        self.positions += self.velocities * dt

        accelerations = np.zeros_like(self.velocities)
        accelerations[:, 1] = self.gravity
        safe_densities = np.maximum(self.densities, 1.0)
        accelerations += self.pressure_forces / safe_densities[:, np.newaxis]

        self.velocities += accelerations * dt
        self.positions += self.velocities * dt

        self.separate_particles(min_dist=float(PARTICLE_SIZE))

        self.container_collide()
