
# Honors SPH Fluid Sim

## Description

A 2D SPH fluid sim for a physics honors contract.

## Tech

- Python
- Numpy
- Scipy
- Raylib

## Goals

- Real time 2D SPH fluid sim using particles for presentation.
- Model: Density, Fluidity, Pressure.
- Spawn liquid with a click.
- Ability to adjust: Density, Fluidity, Pressure

## Organization

- Git issues as a tasklist.
- Every person must complete one task per round.

## Contributors

* Bryan    - Project Lead
* Caleb    - Technical Lead
* Symphony - Physics Lead

## Resources

- [Numpy](https://numpy.org/])
- [Scipy](https://scipy.org/)
- [Raylib](https://www.raylib.com/)
- [Raylib Python Bindings](https://electronstudio.github.io/raylib-python-cffi/)
- [Ch. 14.1 - Fluids, Density, and Pressure](https://openstax.org/books/university-physics-volume-1/pages/14-1-fluids-density-and-pressure)
- [Ch. 14.5 - Fluid Dynamics](https://openstax.org/books/university-physics-volume-1/pages/14-5-fluid-dynamics)
- [Ch. 14.7 - Viscosity and Turbulence](https://openstax.org/books/university-physics-volume-1/pages/14-7-viscosity-and-turbulence)
- [Navier-Stokes Wikipedia](https://en.wikipedia.org/wiki/Navier%E2%80%93Stokes_equations)
- [SPH Paper](https://matthias-research.github.io/pages/publications/sca03.pdf)

## Setup

1 - set up venv with `python -m venv venv` at the project root
2 - activate venv with `source venv/bin/activate` (Linux) or `venv\Scripts\activate` (Windows)
3 - install dependencies with `pip install -r requirements.txt`
4 - run the program with `python ./src/main.py`

## Notes

### TODO

- Implement Viscosity / Fluidity
- Implement Controls

### Stretch

- Implement some args for easier testing
- Draw a volume instead of spawning one particle at a time
- Props, perhaps throogh box2D?

