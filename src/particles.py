import numpy as np
import scipy as sp


class Particles:
    def __init__(
        self,
        smoothing_radius: float,
        screen_width: int,
        screen_height: int,
        gravity: float,
        particle_radius: float,
        viscosity: float,
        rho_initial: float = 8.0,
        max_speed: float = 400.0,
    ) -> None:
        """
        Initialize particle storage buffers and simulation parameters.
        h  - smoothing_radius, neighborhood influence distance
        g  - gravity, downward external acceleration
        mu - viscosity, fluid resistance to velocity differences
        """
        self._capacity = 0
        self._positions = np.empty((0, 2))
        self._velocities = np.empty((0, 2))
        self._densities = np.empty(0)
        self._pressures = np.empty(0)
        self._pressure_forces = np.empty((0, 2))
        self._viscosity_forces = np.empty((0, 2))
        self._set_count(0)

        self.smoothing_radius = smoothing_radius
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.gravity = gravity
        self.particle_radius = particle_radius
        self.viscosity = viscosity
        self.max_speed = max_speed
        self.rho_initial = rho_initial

    def _set_count(self, count: int) -> None:
        """
        Update the active particle count and refresh public array views.
        """
        if not 0 <= count <= self._capacity:
            raise ValueError(
                f"Particle count {count} exceeds capacity {self._capacity}"
            )

        self.count = count
        self.positions = self._positions[:count]
        self.velocities = self._velocities[:count]
        self.densities = self._densities[:count]
        self.pressures = self._pressures[:count]
        self.pressure_forces = self._pressure_forces[:count]
        self.viscosity_forces = self._viscosity_forces[:count]

    def _ensure_capacity(self, required: int) -> None:
        """
        Grow backing arrays when needed, preserving all active particle data.
        """
        if required < 0:
            raise ValueError("Particle capacity cannot be negative")
        if required <= self._capacity:
            return

        new_capacity = max(required, 16, self._capacity * 2)
        positions = np.empty((new_capacity, 2))
        velocities = np.empty((new_capacity, 2))
        densities = np.empty(new_capacity)
        pressures = np.empty(new_capacity)
        pressure_forces = np.empty((new_capacity, 2))
        viscosity_forces = np.empty((new_capacity, 2))
        positions[: self.count] = self.positions
        velocities[: self.count] = self.velocities
        densities[: self.count] = self.densities
        pressures[: self.count] = self.pressures
        pressure_forces[: self.count] = self.pressure_forces
        viscosity_forces[: self.count] = self.viscosity_forces

        self._positions = positions
        self._velocities = velocities
        self._densities = densities
        self._pressures = pressures
        self._pressure_forces = pressure_forces
        self._viscosity_forces = viscosity_forces
        self._capacity = new_capacity
        self._set_count(self.count)

    def _initialize_particles(
        self,
        positions: np.ndarray,
        velocities: np.ndarray,
        densities: np.ndarray,
        pressures: np.ndarray,
    ) -> None:
        """
        Validate and copy a complete particle state into the backing arrays.
        r   - position
        v   - velocity
        rho - density
        p   - pressure
        """
        count = len(positions)
        if (
            positions.shape != (count, 2)
            or velocities.shape != (count, 2)
            or densities.shape != (count,)
            or pressures.shape != (count,)
        ):
            raise ValueError("Particle state arrays must have matching shapes")

        self._ensure_capacity(count)
        self._positions[:count] = positions
        self._velocities[:count] = velocities
        self._densities[:count] = densities
        self._pressures[:count] = pressures
        self._pressure_forces[:count] = 0.0
        self._viscosity_forces[:count] = 0.0
        self._set_count(count)

    def add(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
    ) -> None:
        """
        Add a new particle to the system.
        r - position
        v - velocity
        """
        self._ensure_capacity(self.count + 1)

        self._positions[self.count] = position
        self._velocities[self.count] = velocity
        self._densities[self.count] = 1.0
        self._pressures[self.count] = 0.0
        self._pressure_forces[self.count] = 0.0
        self._viscosity_forces[self.count] = 0.0
        self._set_count(self.count + 1)

    def add_volume(self, start: np.ndarray, end: np.ndarray) -> None:
        """
        Fill the rectangular area between two points with stationary particles.
        """
        spacing = self.particle_radius * 3
        if spacing <= 0.0:
            raise ValueError("Particle diameter must be positive")

        lower = np.minimum(start, end)
        upper = np.maximum(start, end)
        size = upper - lower
        columns, rows = np.maximum(1, np.floor(size / spacing).astype(int))
        x_positions = lower[0] + (np.arange(columns) + 0.5) * size[0] / columns
        y_positions = lower[1] + (np.arange(rows) + 0.5) * size[1] / rows
        positions = np.stack(np.meshgrid(x_positions, y_positions), axis=-1).reshape(
            -1, 2
        )
        cell_size = size / np.array([columns, rows])
        positions += np.random.uniform(-0.15, 0.15, positions.shape) * cell_size

        count = len(positions)
        start_index = self.count
        end_index = start_index + count
        self._ensure_capacity(end_index)
        self._positions[start_index:end_index] = positions
        self._velocities[start_index:end_index] = 0.0
        self._densities[start_index:end_index] = 1.0
        self._pressures[start_index:end_index] = 0.0
        self._pressure_forces[start_index:end_index] = 0.0
        self._viscosity_forces[start_index:end_index] = 0.0
        self._set_count(end_index)

    def remove(self, index: int) -> None:
        """
        Remove a particle from the system.
        """
        if index < 0:
            index += self.count
        if not 0 <= index < self.count:
            raise IndexError("Particle index out of range")

        end = self.count - 1
        self._positions[index:end] = self._positions[index + 1 : self.count]
        self._velocities[index:end] = self._velocities[index + 1 : self.count]
        self._densities[index:end] = self._densities[index + 1 : self.count]
        self._pressures[index:end] = self._pressures[index + 1 : self.count]
        self._pressure_forces[index:end] = self._pressure_forces[index + 1 : self.count]
        self._viscosity_forces[index:end] = self._viscosity_forces[
            index + 1 : self.count
        ]
        self._set_count(end)

    def remove_volume(self, start: np.ndarray, end: np.ndarray) -> int:
        """
        Remove particles whose centers fall inside a rectangular area.
        """
        count = len(self.positions)
        if count == 0:
            return 0

        lower = np.minimum(start, end)
        upper = np.maximum(start, end)
        inside = np.all(
            (self.positions >= lower) & (self.positions <= upper), axis=1
        )
        keep = ~inside
        removed = count - np.count_nonzero(keep)
        if removed == 0:
            return 0

        remaining = count - removed
        self._positions[:remaining] = self.positions[keep]
        self._velocities[:remaining] = self.velocities[keep]
        self._densities[:remaining] = self.densities[keep]
        self._pressures[:remaining] = self.pressures[keep]
        self._pressure_forces[:remaining] = self.pressure_forces[keep]
        self._viscosity_forces[:remaining] = self.viscosity_forces[keep]
        self._set_count(remaining)
        return removed

    def push_from_cursor(
        self, position: np.ndarray, movement: np.ndarray, radius: float | None = None
    ) -> None:
        """
        Apply an outward velocity impulse around a moving cursor.
        """
        if len(self.positions) == 0:
            return
        if radius is None:
            radius = self.smoothing_radius * 2.0
        if radius <= 0.0:
            return

        movement_length = np.linalg.norm(movement)
        if movement_length == 0.0:
            return

        offsets = self.positions - position
        distances = np.linalg.norm(offsets, axis=1)
        affected = distances < radius
        if not np.any(affected):
            return

        directions = offsets[affected]
        affected_distances = distances[affected]
        nonzero = affected_distances > 0.0
        directions[nonzero] /= affected_distances[nonzero, np.newaxis]
        directions[~nonzero] = -movement / movement_length

        impulse = min(movement_length * 10.0, 100.0)
        falloff = 1.0 - affected_distances / radius
        self.velocities[affected] += (
            directions * (impulse * falloff)[:, np.newaxis]
        )

    def create_random_particles(self, n: int) -> None:
        """
        Create n particles at randomized positions.
        """
        if n < 0:
            raise ValueError("Particle amount cannot be negative")

        positions = np.random.rand(n, 2) * np.array(
            [self.screen_width, self.screen_height]
        )
        velocities = np.random.rand(n, 2) * 50 - 25
        self._initialize_particles(
            positions,
            velocities,
            np.zeros(n),
            np.zeros(n),
        )

    def _neighbor_pairs(
        self, radius: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Return pairs closer than radius, with their indices, offsets, and distances.
        r_ij - deltas, vector offset r_i - r_j between interacting particles
        d_ij - distances, separation between particle i and j
        h    - radius, maximum interaction distance
        """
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

        keep = distances < radius
        return first[keep], second[keep], deltas[keep], distances[keep]

    def density(
        self,
        mass: float = 1.0,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        """
        Compute the density of a particle from its neighbors.
        rho_i = m + sum_{j != i, r_ij < h} m * (1 - r_ij / h)
        i, j - particle
        r_ij - distance between particles i and j
        h    - smoothing radius
        m    - mass
        """
        count = len(self.positions)
        if count == 0:
            return

        if neighbors is None:
            neighbors = self._neighbor_pairs(self.smoothing_radius)

        first, second, _, distances = neighbors
        weights = mass * (1.0 - (distances / self.smoothing_radius))

        densities = np.full(count, mass, dtype=float)
        if len(first) > 0:
            densities += np.bincount(first, weights=weights, minlength=count)
            densities += np.bincount(second, weights=weights, minlength=count)

        self._densities[:count] = densities

    def pressure(self, rho_initial: float = 8.0, k: float = 12.0) -> None:
        """
        Compute pressure from density.
        p_i = max(k * (rho_i - rho_0), 0)
        p     - pressure, outward push from density excess
        rho   - density, current particle density
        rho_0 - rho_initial, rest density baseline
        k     - stiffness/gas constant scaling pressure response
        """
        count = len(self.positions)
        np.subtract(self.densities, rho_initial, out=self._pressures[:count])
        self._pressures[:count] *= k
        np.maximum(self._pressures[:count], 0.0, out=self._pressures[:count])

    def pressure_force(
        self,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        """
        Compute symmetric pairwise pressure forces using a normalized 2D spiky gradient.
        For each pair with 0 < r_ij < h, r_hat_ij = (r_i - r_j) / r_ij:
        g_ij = 30 / (pi * h^5) * (h - r_ij)^2
        q_ij = 0.5 * (p_i / max(rho_i, 1) + p_j / max(rho_j, 1))
               * g_ij * r_hat_ij
        F_i += q_ij; F_j -= q_ij
        r_ij       - distance between particles i and j
        F_i, F_j   - accumulated pressure forces
        p_i, p_j   - pressures of interacting particles
        rho_i, rho_j - densities of interacting particles
        h          - smoothing radius
        """
        count = len(self.positions)
        if count == 0:
            return

        if neighbors is None:
            neighbors = self._neighbor_pairs(self.smoothing_radius)

        forces = self._pressure_forces[:count]
        forces.fill(0.0)
        first, second, deltas, distances = neighbors

        moving = distances > 0.0
        first = first[moving]
        second = second[moving]
        deltas = deltas[moving]
        distances = distances[moving]

        if len(first) > 0:
            spiky_grad_mag = (
                30.0
                / (np.pi * self.smoothing_radius**5)
                * (self.smoothing_radius - distances) ** 2
            )
            direction = deltas / distances[:, np.newaxis]
            safe_rho_first = np.maximum(self.densities[first], 1.0)
            safe_rho_second = np.maximum(self.densities[second], 1.0)

            avg_pressure_term = 0.5 * (
                self.pressures[first] / safe_rho_first
                + self.pressures[second] / safe_rho_second
            )
            contributions = (avg_pressure_term * spiky_grad_mag)[
                :, np.newaxis
            ] * direction

            np.add.at(forces, first, contributions)
            np.add.at(forces, second, -contributions)

    def viscosity_force(
        self,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        """
        Smooth relative velocities between neighboring particles to model internal friction.
        For each pair (i, j):
        q_ij = mu * (h - r_ij) * 0.5
               * (1 / max(rho_i, 1) + 1 / max(rho_j, 1)) * (v_j - v_i)
        F_i += q_ij; F_j -= q_ij
        r_ij       - distance between particles i and j
        F_i, F_j   - accumulated viscosity forces
        mu         - viscosity coefficient
        v_i, v_j   - velocities of interacting particles
        rho_i, rho_j - densities of interacting particles
        h          - smoothing radius
        """
        count = len(self.positions)
        if count == 0:
            return

        forces = self._viscosity_forces[:count]
        forces.fill(0.0)
        if self.viscosity <= 0.0:
            return

        if neighbors is None:
            neighbors = self._neighbor_pairs(self.smoothing_radius)

        first, second, _, distances = neighbors
        if len(first) == 0:
            return

        laplacian_weight = self.smoothing_radius - distances
        vel_diff_first_to_second = self.velocities[second] - self.velocities[first]

        safe_rho_first = np.maximum(self.densities[first], 1.0)
        safe_rho_second = np.maximum(self.densities[second], 1.0)
        inverse_density = 0.5 * (
            1.0 / safe_rho_first + 1.0 / safe_rho_second
        )

        force_on_first = (
            self.viscosity
            * (laplacian_weight * inverse_density)[:, np.newaxis]
            * vel_diff_first_to_second
        )
        force_on_second = -force_on_first

        np.add.at(forces, first, force_on_first)
        np.add.at(forces, second, force_on_second)

    def _clamp_speeds(self) -> None:
        """
        Clamp particle velocity magnitudes to prevent runaway numerical blowups.
        """
        if self.max_speed <= 0.0 or len(self.velocities) == 0:
            return

        speeds = np.linalg.norm(self.velocities, axis=1)
        over = speeds > self.max_speed
        if np.any(over):
            scale = (self.max_speed / speeds[over])[:, np.newaxis]
            self.velocities[over] *= scale

    def separate_particles(
        self,
        min_dist: float | None = None,
        stiffness: float = 0.25,
        impulse_damping: float = 0.25,
    ) -> None:
        """
        Push overlapping particles apart and damp approaching relative velocity.
        n_ij  - unit normal vector along separation axis
        v_rel - relative velocity v_i - v_j between colliding particles
        """
        count = len(self.positions)
        if count < 2:
            return

        if min_dist is None:
            min_dist = self.particle_radius * 2

        neighbors = self._neighbor_pairs(min_dist)
        first, second, deltas, distances = neighbors

        if len(first) == 0:
            return

        max_step = self.particle_radius * 0.5
        overlap = np.minimum((min_dist - distances) * 0.5 * stiffness, max_step)
        normal = np.empty_like(deltas)
        noncoincident = distances > 0.0
        normal[noncoincident] = (
            deltas[noncoincident] / distances[noncoincident, np.newaxis]
        )
        coincident = ~noncoincident
        if np.any(coincident):
            pair_ids = first[coincident] * count + second[coincident]
            angles = np.remainder(
                pair_ids * np.pi * (3.0 - np.sqrt(5.0)), 2.0 * np.pi
            )
            normal[coincident] = np.column_stack((np.cos(angles), np.sin(angles)))
        displacement = normal * overlap[:, np.newaxis]

        np.add.at(self.positions, first, displacement)
        np.add.at(self.positions, second, -displacement)

        relative_velocity = self.velocities[first] - self.velocities[second]
        approaching_speed = np.sum(relative_velocity * normal, axis=1)
        approaching = approaching_speed < 0.0
        if np.any(approaching):
            # Cap per-pair impulse so dense clusters cannot stack violent kicks.
            clamped_closing = np.maximum(approaching_speed[approaching], -120.0)
            impulse = (
                -impulse_damping * clamped_closing[:, np.newaxis] * normal[approaching]
            )
            np.add.at(self.velocities, first[approaching], impulse)
            np.add.at(self.velocities, second[approaching], -impulse)

    def container_collide(self) -> None:
        """
        Collide with the walls of the sim and apply an approximate normal force.
        """
        half_size = self.particle_radius

        floor = self.positions[:, 1] > self.screen_height - half_size
        self.positions[floor, 1] = self.screen_height - half_size
        floor_outward = floor & (self.velocities[:, 1] > 0.0)
        self.velocities[floor_outward, 1] *= -0.5

        ceiling = self.positions[:, 1] < half_size
        self.positions[ceiling, 1] = half_size
        ceiling_outward = ceiling & (self.velocities[:, 1] < 0.0)
        self.velocities[ceiling_outward, 1] *= -0.5

        right = self.positions[:, 0] > self.screen_width - half_size
        self.positions[right, 0] = self.screen_width - half_size
        right_outward = right & (self.velocities[:, 0] > 0.0)
        self.velocities[right_outward, 0] *= -0.5

        left = self.positions[:, 0] < half_size
        self.positions[left, 0] = half_size
        left_outward = left & (self.velocities[:, 0] < 0.0)
        self.velocities[left_outward, 0] *= -0.5

    def update(self, dt: float) -> None:
        """
        Advance density, pressure, forces, velocities, and positions by one step.
        a_i = (0, g) + (F_i^pressure + F_i^viscosity) / max(rho_i, 1)
        v_i <- v_i + a_i * dt
        r_i <- r_i + v_i * dt
        The speed limit, wall collisions, and particle separation are then applied.
        g     - downward gravitational acceleration
        rho_i - density of particle i
        dt    - time step size
        """
        if len(self.positions) == 0 or dt <= 0.0:
            return
        dt = min(dt, 1.0 / 60.0)

        neighbors = self._neighbor_pairs(self.smoothing_radius)
        self.density(neighbors = neighbors)
        self.pressure(rho_initial = self.rho_initial)
        self.pressure_force(neighbors = neighbors)
        self.viscosity_force(neighbors = neighbors)

        accelerations = np.zeros_like(self.velocities)
        accelerations[:, 1] = self.gravity
        safe_densities = np.maximum(self.densities, 1.0)
        accelerations += (
            self.pressure_forces + self.viscosity_forces
        ) / safe_densities[:, np.newaxis]

        self.velocities += accelerations * dt
        self._clamp_speeds()
        self.positions += self.velocities * dt

        self.container_collide()
        self.separate_particles()
        self._clamp_speeds()
        self.container_collide()