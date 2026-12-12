[README.md](https://github.com/user-attachments/files/36259546/README.md)
# Tumor Boundary Analysis on axial T2-weighted MRI

Tumor Boundary Analysis (TBA) is a Python desktop tool for measuring the signal transition at the interface between an oral tongue tumor and adjacent tissue. A reader places a reference line on one axial image and sets two radii. The software samples 180 intensity profiles through the boundary and locates two threshold crossings on each usable profile. Together, these crossings delineate the transition band shown in Figure 1 of the accompanying manuscript.

The application exports the sampled profiles, per-ray measurements, plots, and a color overlay. The accompanying manuscript, *Toward robust preoperative prediction of worst pattern of invasion in tongue cancer using radiomics based on semiautomated tumor boundary analysis*, describes how these image measurements relate to the downstream radiomics and prediction analyses.

## Geometry and settings for Figure 1

The manuscript defines the sampling center **O as the midpoint of the reference segment P1–P2**. The reference line is a reader-defined landmark on MRI. The visible contour of the uninvolved contralateral tongue guides placement of its endpoints on the selected slice.

| Setting | Midpoint protocol described in the manuscript | Behavior of the public script at `a90695c` |
| --- | --- | --- |
| Circle center | `O = (P1 + P2) / 2` in image coordinates. | The reader clicks P1, P2, and a third point A. The script projects A onto the line through P1 and P2 and uses that projection as O. |
| Sampling side | The half-plane on the tumor-facing side of P1–P2. | The side containing A determines the direction of the scan. |
| Search radii | Choose an inner radius that stops before the near edge of the visible transition and an outer radius that extends beyond its far edge, measured outward from O. | Two editable values in native image pixels. The initial values are 50 and 100 pixels. |
| Angular sampling | 180 rays at 1° increments across the tumor-facing half-annulus. | 180 directions from −90° through +89° relative to the tumor-facing normal. |
| Transition thresholds | 10% and 90% of each ray’s local signal change. | The two editable fields initially contain 30 and 70. Enter `10` and `90` to select the manuscript thresholds. |
| Final region of interest (ROI) | The band enclosed by the two threshold contours. | The program constructs one cumulative mask per threshold in memory. The export button saves their color overlay. |

**Reproducing a midpoint analysis.** In this public revision, the projected center coincides with the midpoint when A lies on the perpendicular bisector of P1–P2. The numerical example below uses exactly this geometry. For a study scan, use the implementation and settings recorded for that scan and compare the recorded center with the midpoint before interpreting the result. The source link identifies the revision documented here. [View the pinned source](https://github.com/liuyuebo12/tumor-boundary-analysis-TBA-algorithm-1/blob/a90695c78218691fcdf243fa5cd4a8cca855a8f8/mri_analyzer.py)

## Install and launch

Use Python 3.10 or later with Tk support and a desktop display. Clone the repository and open its directory.

```sh
git clone https://github.com/liuyuebo12/tumor-boundary-analysis-TBA-algorithm-1.git
cd tumor-boundary-analysis-TBA-algorithm-1
```

To run the exact revision documented here, use `git switch --detach a90695c78218691fcdf243fa5cd4a8cca855a8f8` after cloning.

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy pandas matplotlib opencv-python pillow pydicom openpyxl
.\.venv\Scripts\python.exe mri_analyzer.py
```

**macOS or Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy pandas matplotlib opencv-python pillow pydicom openpyxl
.venv/bin/python mri_analyzer.py
```

The window title is **MRI图像分析软件**. If Tk is unavailable, run `python -m tkinter` with the same interpreter to check the installation. On Linux, Tk may be provided by a separate system package such as `python3-tk`.

## Analyze one slice

| Step | Interface control | Action |
| --- | --- | --- |
| 1. Open the image | **导入图像** — Import image | Select the axial T2-weighted slice showing the largest tumor dimension. Open a single two-dimensional grayscale DICOM file (`.dcm` or `.dicom`) or a grayscale-compatible raster image such as PNG or TIFF. Slice selection is performed by the reader. |
| 2. Define the reference | **设置参考线和点** — Set reference line and point | Click P1 and P2 to draw the yellow reference segment. In the public script, click A on the tumor-facing side. Check the center against the midpoint criterion above. The interface requires the endpoints to be at least five image pixels apart. |
| 3. Set the search region | **小半径** / **大半径** — Inner / outer radius | Enter positive radii in pixels with the outer radius greater than the inner radius. The red and blue circles indicate the inner and outer limits of the sampling region. Use the radii to bracket the visible boundary while limiting inclusion of unrelated structures. |
| 4. Sample the profiles | **执行灰度分析** — Run grayscale analysis | Run the scan to apply the current radii, sample the 180 rays, and write the two Excel workbooks and profile plot. Inspect the displayed circles. If you adjust a radius, rerun this step. |
| 5. Locate the boundaries | **阈值1(%)** / **阈值2(%)**, then **执行区域划选** — Run region selection | Enter the two percentages explicitly. For the 10–90% protocol enter `10` and `90`. Examine the two sets of crossing points on the image. |
| 6. Export the overlay | **导出区域图像** — Export region image | Save the annotated PNG for visual review. The output files are written to the working directory from which the program was launched. |

## How a threshold crossing is calculated

**Intensity scale.** For DICOM, the quantitative image is the pixel array after application of `RescaleSlope` and `RescaleIntercept`, when present. The display uses the DICOM window center and width if available and valid, or the image’s 1st and 99th percentiles as fallback display limits. Clipping and conversion to an 8-bit display image affect the on-screen view only. For raster input, the analysis starts with intensities read by OpenCV in grayscale mode. Windowing or other changes already embedded in a raster export carry through to its measurements.

**Radial sampling.** On each ray, the program samples outward from the inner circle to the outer circle with bilinear interpolation, at approximately one-pixel intervals. Sampling on a ray ends if it reaches the image boundary. Distances reported by this revision are measured in image pixels.

**Per-ray thresholds.** Let $I_{\min}$ and $I_{\max}$ be the lowest and highest sampled intensities on the ray, and let $\Delta H=I_{\max}-I_{\min}$. For a threshold fraction $q$ (e.g., 0.10), the search starts at whichever of these extrema is encountered first from O and proceeds toward the other.

| Order of the extrema from O | Target intensity | Sample selected |
| --- | --- | --- |
| Minimum followed by maximum | $I_{\min}+q\Delta H$ | First sample at or above the target between the two extrema |
| Maximum followed by minimum | $I_{\max}-q\Delta H$ | First sample at or below the target between the two extrema |

The threshold percentages are relative to the **individual ray**. The code skips empty and constant profiles when locating crossings. For the 10–90% pair, the two target intensities are separated by $0.8\Delta H$. Transition **width** measures the radial distance between their crossing positions.

**From contours to a band.** For each threshold, the public implementation fills the area between the inner circle and that threshold’s crossing points on neighboring valid rays. A gap with a missing crossing is skipped. If both cumulative masks are available on the same pixel grid, the Boolean expression `mask_90 & ~mask_10` gives the intervening band. The GUI writes a rendered overlay. A downstream radiomics workflow needs the actual binary band mask and a record of how it was exported or reconstructed.

## Worked example with a synthetic image

This example checks the midpoint, orientation, intensity scale, and thresholds without patient data. Save the following as `make_demo.py` and run it with the same Python environment. It generates a 201 × 201 grayscale image whose signal increases by one unit per horizontal pixel. The three white crosses are outside the sampling annulus.

```python
import numpy as np
from PIL import Image, ImageDraw

size = 201
row = np.arange(size, dtype=np.uint8)
image = Image.fromarray(np.tile(row, (size, 1)))
draw = ImageDraw.Draw(image)

for x, y in [(100, 20), (100, 180), (185, 100)]:
    draw.line([(x - 3, y), (x + 3, y)], fill=255)
    draw.line([(x, y - 3), (x, y + 3)], fill=255)

image.save("tba_demo.png")
```

Run `.\.venv\Scripts\python.exe make_demo.py` on Windows or `.venv/bin/python make_demo.py` on macOS or Linux.

1. Open `tba_demo.png`. Click the centers of the **top**, **bottom**, and **right** crosses in that order. P1 = (100, 20), P2 = (100, 180), and A = (185, 100). The midpoint is O = (100, 100). A is directly to its right, so the public script also places its center at (100, 100).
2. Set the radii to **20 and 60 pixels** and run grayscale analysis. Enter **10 and 90** in the threshold fields and run region selection.
3. In the first workbook, inspect `Scan_091`, the ray pointing horizontally right. With the exact coordinates above, it contains 41 samples, increasing from **120 to 160**. In the second workbook its $\Delta H$ and $\Delta D$ are both **40**, in intensity units and pixels, respectively.

| On `Scan_091` | Target intensity | Radial distance from O |
| --- | ---: | ---: |
| 10% crossing | 124 | 24 pixels |
| 90% crossing | 156 | 56 pixels |
| Transition width | — | **32 pixels** |

Small differences after manual clicking can arise from selecting an adjacent pixel. Here the 10–90% width is 32 pixels. The 40-pixel $\Delta D$ in the workbook spans the two extrema.

**Check which center rule is running.** Keeping P1 and P2 fixed, consider moving A to (185, 120). The manuscript midpoint stays at (100, 100). In the pinned revision the displayed center moves to (100, 120). Inspect the center marker for this check, since the horizontal gradient has the same values at both heights.

## Output files

The suffix `<timestamp>` has the form `YYYYMMDD_HHMMSS`.

| File | Contents |
| --- | --- |
| `excel1_grayscale_<timestamp>.xlsx` | One column per ray (`Scan_001` through `Scan_180`). Rows contain intensities sampled outward from the inner radius. Shorter columns have empty trailing cells. |
| `excel2_stats_<timestamp>.xlsx` | One row per ray, with $\Delta H$, $\Delta D$, the radial distance to the maximum (`最大灰度距离`), and the radial distance to the minimum (`最小灰度距离`). $\Delta D$ is the absolute distance between those extrema. |
| `grayscale_plots_<timestamp>.png` | The 180 profiles plotted against radial distance. |
| `region_selection_<timestamp>.png` | The displayed image with the threshold regions, crossing points, and reference geometry overlaid. |

For repeated readings, retain the slice identifier, reader and session, endpoint coordinates, center coordinates and calculation rule, sampling side, actual radii and thresholds, and code revision alongside the exported files. If a binary band is used downstream, retain that mask on the native image grid. These records allow a second reader to reconstruct the ROI and distinguish a change in geometry from a change in signal.

## Where to find each operation in the code

| Operation | Function in the documented revision |
| --- | --- |
| Image input, DICOM rescaling, and display windowing | [`load_image`, `load_dicom`, `normalize_for_display`](https://github.com/liuyuebo12/tumor-boundary-analysis-TBA-algorithm-1/blob/a90695c78218691fcdf243fa5cd4a8cca855a8f8/mri_analyzer.py#L149) |
| Reference-line geometry and center | [`update_reference_geometry`](https://github.com/liuyuebo12/tumor-boundary-analysis-TBA-algorithm-1/blob/a90695c78218691fcdf243fa5cd4a8cca855a8f8/mri_analyzer.py#L384) |
| Radius validation, angular sampling, and interpolation | [`update_radii`, `run_scans`, `sample_ray`, `interpolate_pixel`](https://github.com/liuyuebo12/tumor-boundary-analysis-TBA-algorithm-1/blob/a90695c78218691fcdf243fa5cd4a8cca855a8f8/mri_analyzer.py#L435) |
| Per-ray crossings and cumulative masks | [`perform_region_selection`, `build_region_mask`](https://github.com/liuyuebo12/tumor-boundary-analysis-TBA-algorithm-1/blob/a90695c78218691fcdf243fa5cd4a8cca855a8f8/mri_analyzer.py#L598) |
| Overlay export | [`export_region`](https://github.com/liuyuebo12/tumor-boundary-analysis-TBA-algorithm-1/blob/a90695c78218691fcdf243fa5cd4a8cca855a8f8/mri_analyzer.py#L715) |
