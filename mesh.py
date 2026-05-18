import numpy as np
import rasterio
from stl import mesh
import math

def geotiff_to_stl(input_tif, output_stl, downsample_factor=None, max_points=100000, z_exaggeration=1.0, max_size=None, max_height=None):
    """
    Converts a GeoTIFF elevation model to an STL 3D mesh, with optional size constraints.
    
    Parameters:
    - input_tif: Path to the input GeoTIFF file.
    - output_stl: Path to save the output STL file.
    - downsample_factor: Skip pixels to reduce file size. If None, it's calculated based on max_points.
    - max_points: Maximum target points if downsample_factor is None.
    - z_exaggeration: Multiplier for elevation.
    - max_size: The maximum length or width of the final STL (usually in millimeters).
    - max_height: The maximum height (Z-axis range) of the final STL in millimeters. 
                  If provided, this overrides z_exaggeration.
    """
    print(f"Reading {input_tif}...")
    
    with rasterio.open(input_tif) as src:
        elevation_data = src.read(1)
        nodata_value = src.nodata

    orig_rows, orig_cols = elevation_data.shape
    
    if downsample_factor is None:
        total_points = orig_rows * orig_cols
        if max_points and total_points > max_points:
            downsample_factor = math.ceil(math.sqrt(total_points / max_points))
            print(f"Data points ({total_points}) exceed limit ({max_points}). Auto-calculated downsample factor: {downsample_factor}")
        else:
            downsample_factor = 1

    # Downsample
    z = elevation_data[::downsample_factor, ::downsample_factor].astype(float)

    if nodata_value is not None:
        valid_min = np.nanmin(z[z != nodata_value])
        z[z == nodata_value] = valid_min

    rows, cols = z.shape
    print(f"Processing mesh grid of size: {rows} x {cols}...")

    # Create X and Y coordinate grids
    x, y = np.meshgrid(np.arange(cols) * downsample_factor, 
                       np.arange(rows) * downsample_factor)

    # --- NEW SCALING LOGIC ---
    if max_size is not None:
        # Find the current maximum dimension (length or width)
        current_width = np.max(x) - np.min(x)
        current_length = np.max(y) - np.min(y)
        current_max_dim = max(current_width, current_length)
        
        # Calculate the multiplier needed to hit the target max_size
        scale_factor = max_size / current_max_dim
        print(f"Scaling mesh by a factor of {scale_factor:.4f} to fit {max_size} units.")
        
        # Apply scaling to X, Y, and Z to maintain accurate real-world proportions
        x = x * scale_factor
        y = y * scale_factor
        z = z * scale_factor
    # -------------------------

    # Apply Z-exaggeration AFTER scaling so the exaggeration behaves predictably
    if max_height is not None:
        current_height = np.max(z) - np.min(z)
        if current_height > 0:
            z_exaggeration = max_height / current_height
            print(f"Calculated Z-exaggeration to achieve max height of {max_height}mm: {z_exaggeration:.4f}")

    z = z * z_exaggeration

    num_triangles = (rows - 1) * (cols - 1) * 2
    terrain_mesh = mesh.Mesh(np.zeros(num_triangles, dtype=mesh.Mesh.dtype))

    idx = 0
    for i in range(rows - 1):
        for j in range(cols - 1):
            v0 = [x[i, j], y[i, j], z[i, j]]
            v1 = [x[i+1, j], y[i+1, j], z[i+1, j]]
            v2 = [x[i, j+1], y[i, j+1], z[i, j+1]]
            v3 = [x[i+1, j+1], y[i+1, j+1], z[i+1, j+1]]

            terrain_mesh.vectors[idx] = np.array([v0, v1, v2])
            terrain_mesh.vectors[idx+1] = np.array([v1, v3, v2])
            idx += 2

    print(f"Saving to {output_stl}...")
    terrain_mesh.save(output_stl)
    print("Conversion complete!")

# --- Usage Example ---
if __name__ == "__main__":
    geotiff_to_stl(
        input_tif="input.tif", 
        output_stl="output_terrain.stl", 
        downsample_factor=None,  # Set to None to use max_points limit
        max_points=100000,       # Targets roughly 100k data points
        z_exaggeration=1,
        max_size=200.0  # Guarantees the longest edge will be exactly 200 units (mm)
    )