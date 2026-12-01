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
        spacing = self.particle_radius * 2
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

        # The kernel is zero at the smoothing radius, so drop boundary pairs.
        keep = distances < radius
        return first[keep], second[keep], deltas[keep], distances[keep]

    def density(
        self,
        mass: float = 1.0,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        """
        Compute the density of a particle from its neighbors.
        w_ij = m(1 - r_ij / h)
        Derived from SPH density sum: rho_s(r_i) = sum{m_j * W(r_i - r_j, h)}
        i, j - particle
        r    - position
        h    - smoothing radius
        m    - mass
        W    - kernel that weighs particles by distance within radius h
        """
        count = len(self.positions)
        if count == 0:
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

        self._densities[:count] = densities

    def pressure(self, rho_initial: float = 30.0, k: float = 200.0) -> None:
        """
        Compute pressure from density.
        Ideal gas state equation: p = k * (rho - rho_0)
        p     - pressure, outward push from density excess
        rho   - density, current particle density
        rho_0 - rho_initial, rest density baseline
        k     - stiffness/gas constant scaling pressure response
        """
        count = len(self.positions)
        np.subtract(self.densities, rho_initial, out=self._pressures[:count])
        self._pressures[:count] *= k
        # Clamp negative pressure to 0 since fluids don't pull.
        np.maximum(self._pressures[:count], 0.0, out=self._pressures[:count])

    def pressure_force(
        self,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        """
        Compute symmetric pairwise pressure forces using a normalized 2D spiky gradient.
        grad_W = -(30 / (pi * h^5)) * (h - r)^2 * r_hat
        Derived from symmetric SPH pressure gradient: f_i^pressure = -sum{m_j * ((p_i + p_j) / (2 * rho_j)) * grad_W(r_i - r_j, h)}
        f_i      - pressure force on particle i
        p_i, p_j - pressures of interacting particles
        rho_i, rho_j - densities of interacting particles
        r_i, r_j - positions of interacting particles
        h        - smoothing radius
        """
        count = len(self.positions)
        if count == 0:
            return

        if neighbors is None:
            neighbors = self._neighbor_pairs(self.smoothing_radius)

        forces = self._pressure_forces[:count]
        forces.fill(0.0)
        first, second, deltas, distances = neighbors

        # Skip coincident particles, matching the old r > 0 check.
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

            # Equal and opposite force on each particle in the pair.
            np.add.at(forces, first, contributions)
            np.add.at(forces, second, -contributions)

    def viscosity_force(
        self,
        neighbors: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
    ) -> None:
        """
        Smooth relative velocities between neighboring particles to model internal friction.
        f_i^viscosity ~ mu * sum{((v_j - v_i) / rho_j) * (h - r_ij)}
        Derived from symmetric SPH viscosity Laplacian: f_i^viscosity = mu * sum{m_j * ((v_j - v_i) / rho_j) * laplacian_W(r_i - r_j, h)}
        f_i      - viscosity force on particle i
        mu       - viscosity, fluid viscosity coefficient
        v_i, v_j - velocities of interacting particles
        rho_j    - density of neighbor particle j
        h        - smoothing radius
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

        # Linear (h - r) weighting keeps the smoothing term non-negative near r = 0.
        laplacian_weight = self.smoothing_radius - distances
        vel_diff_first_to_second = self.velocities[second] - self.velocities[first]

        safe_rho_first = np.maximum(self.densities[first], 1.0)
        safe_rho_second = np.maximum(self.densities[second], 1.0)

        # Equal and opposite smoothing forces using each neighbor's density.
        force_on_first = (
            self.viscosity
            * (laplacian_weight / safe_rho_second)[:, np.newaxis]
            * vel_diff_first_to_second
        )
        force_on_second = (
            self.viscosity
            * (laplacian_weight / safe_rho_first)[:, np.newaxis]
            * (-vel_diff_first_to_second)
        )

        np.add.at(forces, first, force_on_first)
        np.add.at(forces, second, force_on_second)

    def separate_particles(
        self, min_dist: float | None = None, stiffness: float = 0.5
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

        relative_velocity = self.velocities[first] - self.velocities[second]
        approaching_speed = np.sum(relative_velocity * normal, axis=1)
        approaching = approaching_speed < 0.0
        if np.any(approaching):
            impulse = (
                -0.5 * approaching_speed[approaching, np.newaxis] * normal[approaching]
            )
            np.add.at(self.velocities, first[approaching], impulse)
            np.add.at(self.velocities, second[approaching], -impulse)

    def container_collide(self) -> None:
        """
        Collide with the walls of the sim and apply an approximate normal force.
        """
        half_size = self.particle_radius

        # floor collision
        floor = self.positions[:, 1] > self.screen_height - half_size
        self.positions[floor, 1] = self.screen_height - half_size
        self.velocities[floor, 1] *= -0.5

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
        """
        Advance density, pressure, forces, velocities, and positions by one step.
        Derived from momentum / acceleration update: a_i = dv_i / dt = f_i / rho_i
        a_i   - accelerations, total acceleration of particle i
        g     - gravity, downward external acceleration
        mu    - viscosity, fluid viscosity coefficient
        rho_i - densities, particle density
        dt    - time step size
        """
        if len(self.positions) == 0 or dt <= 0.0:
            return

        # Reuse neighbor pairs across density and force calculations.
        neighbors = self._neighbor_pairs(self.smoothing_radius)
        self.density(neighbors=neighbors)
        self.pressure()
        self.pressure_force(neighbors=neighbors)
        self.viscosity_force(neighbors=neighbors)

        # Single acceleration pass: gravity + pressure + viscosity accelerations.
        accelerations = np.zeros_like(self.velocities)
        accelerations[:, 1] = self.gravity
        safe_densities = np.maximum(self.densities, 1.0)
        accelerations += (
            self.pressure_forces + self.viscosity_forces
        ) / safe_densities[:, np.newaxis]

        # Single semi-implicit Euler step.
        self.velocities += accelerations * dt
        self.positions += self.velocities * dt

        self.separate_particles()
        self.container_collide()
