# VISION-X 3D-Printing Instructions

All starting print settings are defined per component in `robot/config/3d_printing.yaml`.

- **Calibration First**: Run a tolerance test print on your specific printer/filament and adjust `tolerances_mm` in `robot/config/3d_printing.yaml` and `robot/cad/config/print_dimensions.scad`.
- **Orientation**: Print `upper_arm` and `forearm` flat on their side so continuous perimeter filaments resist bending loads rather than relying on Z-layer adhesion.
- **Shells & Infill**: Prefer 4–5 perimeter walls with 25–40% gyroid/cubic infill over excessive 100% infill.
- **Slicer Estimates**: `estimated_print_time_min` and `estimated_filament_g` are marked `TBD` until sliced with your target printer profile.
