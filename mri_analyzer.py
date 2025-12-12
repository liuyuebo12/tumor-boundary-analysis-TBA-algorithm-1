import math
import os
from datetime import datetime

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tkinter as tk
from PIL import Image, ImageTk
from tkinter import filedialog, messagebox, ttk


class MRIAnalyzer:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("MRI图像分析软件")
        self.root.geometry("1200x800")

        self.small_radius = 50
        self.large_radius = 100
        self.grayscale_threshold_low = 30
        self.grayscale_threshold_high = 70

        self.reset_state()
        self.setup_ui()

    # ------------------------------------------------------------------
    # UI SETUP
    # ------------------------------------------------------------------
    def setup_ui(self) -> None:
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        control_frame = ttk.LabelFrame(main_frame, text="控制面板", width=320)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        func1_frame = ttk.LabelFrame(control_frame, text="功能一：图像导入并显示")
        func1_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(func1_frame, text="导入图像", command=self.import_image).pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(func1_frame, text="清除图像", command=self.clear_image).pack(fill=tk.X, padx=5, pady=5)

        func2_frame = ttk.LabelFrame(control_frame, text="功能二：基本肿瘤边缘灰度测量")
        func2_frame.pack(fill=tk.X, padx=5, pady=5)

        radius_frame = ttk.Frame(func2_frame)
        radius_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(radius_frame, text="小半径:").grid(row=0, column=0, sticky=tk.W)
        self.small_radius_var = tk.StringVar(value=str(self.small_radius))
        ttk.Entry(radius_frame, textvariable=self.small_radius_var, width=12).grid(row=0, column=1, padx=5)
        ttk.Label(radius_frame, text="大半径:").grid(row=1, column=0, sticky=tk.W)
        self.large_radius_var = tk.StringVar(value=str(self.large_radius))
        ttk.Entry(radius_frame, textvariable=self.large_radius_var, width=12).grid(row=1, column=1, padx=5)

        ttk.Button(func2_frame, text="设置参考线和点", command=self.setup_reference).pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(func2_frame, text="执行灰度分析", command=self.perform_grayscale_analysis).pack(fill=tk.X, padx=5, pady=5)

        func3_frame = ttk.LabelFrame(control_frame, text="功能三：区域划选")
        func3_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(func3_frame, text="灰度变化阈值(%):").pack(anchor=tk.W, padx=5)
        threshold_inputs = ttk.Frame(func3_frame)
        threshold_inputs.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(threshold_inputs, text="阈值1(%):").grid(row=0, column=0, sticky=tk.W)
        self.threshold_low_var = tk.StringVar(value=str(self.grayscale_threshold_low))
        ttk.Entry(threshold_inputs, textvariable=self.threshold_low_var, width=10).grid(row=0, column=1, padx=5)
        ttk.Label(threshold_inputs, text="阈值2(%):").grid(row=1, column=0, sticky=tk.W)
        self.threshold_high_var = tk.StringVar(value=str(self.grayscale_threshold_high))
        ttk.Entry(threshold_inputs, textvariable=self.threshold_high_var, width=10).grid(row=1, column=1, padx=5, pady=(2, 0))
        ttk.Button(func3_frame, text="执行区域划选", command=self.perform_region_selection).pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(func3_frame, text="导出区域图像", command=self.export_region).pack(fill=tk.X, padx=5, pady=5)

        image_frame = ttk.LabelFrame(main_frame, text="图像显示")
        image_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(image_frame, bg="black")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self.on_canvas_resize)

        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    # ------------------------------------------------------------------
    # STATE MANAGEMENT
    # ------------------------------------------------------------------
    def reset_state(self) -> None:
        self.image_array: np.ndarray | None = None
        self.display_base_image: np.ndarray | None = None
        self.current_overlay_image: np.ndarray | None = None

        self.photo: ImageTk.PhotoImage | None = None
        self.display_origin: tuple[int, int] | None = None
        self.display_scale: float = 1.0

        self.line_points: list[np.ndarray] = []
        self.line_unit: np.ndarray | None = None
        self.point_a: np.ndarray | None = None
        self.point_o: np.ndarray | None = None
        self.perp_angle: float | None = None

        self.reference_selection_active = False
        self.reference_click_stage = 0

        self.scan_data: list[dict] = []
        self.region_selections: list[dict] = []

    def reset_analysis_state(self) -> None:
        self.scan_data = []
        self.region_selections = []

    # ------------------------------------------------------------------
    # IMAGE LOADING & DISPLAY
    # ------------------------------------------------------------------
    def import_image(self) -> None:
        file_path = filedialog.askopenfilename(
            title="选择图像文件",
            filetypes=[
                ("DICOM 文件", "*.dcm *.dicom"),
                ("常见图像", "*.jpg *.jpeg *.png *.bmp *.tiff"),
                ("所有文件", "*.*"),
            ],
        )
        if not file_path:
            return

        try:
            image_data, display_image = self.load_image(file_path)
        except RuntimeError as exc:
            messagebox.showerror("错误", str(exc))
            return
        except Exception as exc:  # pragma: no cover - defensive
            messagebox.showerror("错误", f"导入图像失败: {exc}")
            return

        self.image_array = image_data
        self.display_base_image = display_image
        self.reset_analysis_state()
        self.line_points = []
        self.line_unit = None
        self.point_a = None
        self.point_o = None
        self.perp_angle = None
        self.reference_selection_active = False
        self.reference_click_stage = 0

        self.refresh_display()
        self.status_var.set(f"已导入图像: {os.path.basename(file_path)}")

    def load_image(self, file_path: str) -> tuple[np.ndarray, np.ndarray]:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in {".dcm", ".dicom"}:
            return self.load_dicom(file_path)

        image = cv2.imread(file_path, cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise RuntimeError("无法读取图像文件")
        image = image.astype(np.float32)
        display = self.normalize_for_display(image)
        return image, display

    def load_dicom(self, file_path: str) -> tuple[np.ndarray, np.ndarray]:
        try:
            import pydicom
        except ImportError as exc:  # pragma: no cover - environment dependent
            raise RuntimeError("导入DICOM文件需要安装pydicom库") from exc

        dataset = pydicom.dcmread(file_path)
        pixel_array = dataset.pixel_array.astype(np.float32)

        slope = float(getattr(dataset, "RescaleSlope", 1.0))
        intercept = float(getattr(dataset, "RescaleIntercept", 0.0))
        pixel_array = pixel_array * slope + intercept

        window = None
        if hasattr(dataset, "WindowCenter") and hasattr(dataset, "WindowWidth"):
            center = dataset.WindowCenter
            width = dataset.WindowWidth
            if isinstance(center, pydicom.multival.MultiValue):
                center = float(center[0])
            else:
                center = float(center)
            if isinstance(width, pydicom.multival.MultiValue):
                width = float(width[0])
            else:
                width = float(width)
            if width > 0:
                window = (center, width)

        display = self.normalize_for_display(pixel_array, window)
        return pixel_array, display

    def normalize_for_display(self, image: np.ndarray, window: tuple[float, float] | None = None) -> np.ndarray:
        image = image.astype(np.float32)
        if window is not None:
            center, width = window
            low = center - width / 2.0
            high = center + width / 2.0
        else:
            low = np.percentile(image, 1)
            high = np.percentile(image, 99)
            if math.isclose(high, low):
                low = float(np.min(image))
                high = float(np.max(image) + 1)
        clipped = np.clip(image, low, high)
        normalized = (clipped - low) / (high - low + 1e-8)
        return (normalized * 255).astype(np.uint8)

    def refresh_display(self) -> None:
        if self.display_base_image is None:
            self.canvas.delete("all")
            self.photo = None
            self.current_overlay_image = None
            return

        overlay = self.build_overlay_image()
        self.current_overlay_image = overlay
        self.render_on_canvas(overlay)

    def build_overlay_image(self) -> np.ndarray:
        assert self.display_base_image is not None
        overlay = cv2.cvtColor(self.display_base_image, cv2.COLOR_GRAY2BGR)

        if self.region_selections:
            color_layer = np.zeros_like(overlay)
            colors = [
                (0, 0, 255),
                (0, 200, 0),
                (255, 140, 0),
                (160, 32, 240),
            ]
            for idx, selection in enumerate(self.region_selections):
                mask = selection.get("mask")
                if mask is None:
                    continue
                color = colors[idx % len(colors)]
                mask_indices = mask.astype(bool)
                color_layer[mask_indices] = color
            overlay = cv2.addWeighted(overlay, 0.7, color_layer, 0.3, 0)

        if len(self.line_points) >= 1:
            p1 = tuple(int(round(v)) for v in self.line_points[0])
            cv2.circle(overlay, p1, 4, (0, 255, 255), -1)
        if len(self.line_points) == 2:
            p1 = tuple(int(round(v)) for v in self.line_points[0])
            p2 = tuple(int(round(v)) for v in self.line_points[1])
            cv2.line(overlay, p1, p2, (0, 255, 255), 2)

        if self.point_a is not None:
            pa = tuple(int(round(v)) for v in self.point_a)
            cv2.circle(overlay, pa, 5, (0, 0, 0), -1)
            cv2.circle(overlay, pa, 5, (255, 255, 255), 1)

        if self.point_o is not None:
            center = tuple(int(round(v)) for v in self.point_o)
            cv2.circle(overlay, center, 4, (255, 255, 255), -1)
            cv2.circle(overlay, center, 4, (0, 0, 0), 1)
            if self.small_radius > 0:
                cv2.circle(overlay, center, int(round(self.small_radius)), (0, 0, 255), 2)
            if self.large_radius > 0:
                cv2.circle(overlay, center, int(round(self.large_radius)), (255, 0, 0), 2)

        if self.point_a is not None and self.perp_angle is not None:
            length = max(self.large_radius * 1.2, 60)
            direction = np.array([math.cos(self.perp_angle), math.sin(self.perp_angle)])
            start = self.point_a - direction * length
            end = self.point_a + direction * length
            p_start = tuple(int(round(v)) for v in start)
            p_end = tuple(int(round(v)) for v in end)
            cv2.line(overlay, p_start, p_end, (255, 255, 255), 2)

        if self.region_selections:
            point_colors = [(0, 0, 255), (0, 200, 0), (255, 140, 0), (160, 32, 240)]
            for idx, selection in enumerate(self.region_selections):
                points = selection.get("points", [])
                color = point_colors[idx % len(point_colors)]
                for point in points:
                    if point is None:
                        continue
                    pt = tuple(int(round(v)) for v in point)
                    cv2.circle(overlay, pt, 3, color, -1)
                    cv2.circle(overlay, pt, 3, (255, 255, 255), 1)

        return overlay

    def render_on_canvas(self, image_bgr: np.ndarray) -> None:
        canvas_width = max(self.canvas.winfo_width(), 1)
        canvas_height = max(self.canvas.winfo_height(), 1)
        img_height, img_width = image_bgr.shape[:2]
        scale = min(canvas_width / img_width, canvas_height / img_height, 1.0)
        new_width = max(int(img_width * scale), 1)
        new_height = max(int(img_height * scale), 1)
        resized = cv2.resize(image_bgr, (new_width, new_height), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
        image_rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)
        self.photo = ImageTk.PhotoImage(pil_image)
        self.canvas.delete("all")
        offset_x = (canvas_width - new_width) // 2
        offset_y = (canvas_height - new_height) // 2
        self.canvas.create_image(offset_x, offset_y, image=self.photo, anchor=tk.NW)
        self.display_origin = (offset_x, offset_y)
        self.display_scale = scale

    def on_canvas_resize(self, _event: tk.Event) -> None:
        if self.current_overlay_image is not None:
            self.render_on_canvas(self.current_overlay_image)

    # ------------------------------------------------------------------
    # COORDINATE HELPERS
    # ------------------------------------------------------------------
    def canvas_to_image_coords(self, canvas_x: float, canvas_y: float) -> np.ndarray | None:
        if self.display_origin is None or self.display_base_image is None:
            return None
        origin_x, origin_y = self.display_origin
        x = (canvas_x - origin_x) / max(self.display_scale, 1e-6)
        y = (canvas_y - origin_y) / max(self.display_scale, 1e-6)
        if self.image_array is None:
            return None
        height, width = self.image_array.shape
        if 0 <= x < width and 0 <= y < height:
            return np.array([x, y], dtype=np.float32)
        return None

    def is_point_inside_image(self, point: np.ndarray) -> bool:
        if self.image_array is None:
            return False
        height, width = self.image_array.shape
        x, y = point
        return 0 <= x < width and 0 <= y < height

    # ------------------------------------------------------------------
    # REFERENCE SELECTION
    # ------------------------------------------------------------------
    def setup_reference(self) -> None:
        if self.image_array is None:
            messagebox.showwarning("警告", "请先导入图像")
            return

        self.reset_analysis_state()
        self.line_points = []
        self.line_unit = None
        self.point_a = None
        self.point_o = None
        self.perp_angle = None
        self.region_selections = []

        self.reference_selection_active = True
        self.reference_click_stage = 0
        self.canvas.bind("<Button-1>", self.on_canvas_click_reference)
        self.status_var.set("点击选择黄线起点")
        self.refresh_display()

    def on_canvas_click_reference(self, event: tk.Event) -> None:
        if not self.reference_selection_active:
            return

        image_point = self.canvas_to_image_coords(event.x, event.y)
        if image_point is None:
            return

        if self.reference_click_stage == 0:
            self.line_points = [image_point]
            self.reference_click_stage = 1
            self.status_var.set("点击选择黄线终点")
        elif self.reference_click_stage == 1:
            if np.linalg.norm(image_point - self.line_points[0]) < 5:
                messagebox.showwarning("警告", "黄线两点距离过短，请重新选择")
                return
            self.line_points.append(image_point)
            self.reference_click_stage = 2
            self.status_var.set("点击选择A点")
        elif self.reference_click_stage == 2:
            self.point_a = image_point
            self.reference_selection_active = False
            self.canvas.unbind("<Button-1>")
            try:
                self.update_reference_geometry()
            except ValueError as exc:
                messagebox.showerror("错误", str(exc))
                self.setup_reference()
                return
            self.status_var.set("参考线和点已设置")
        self.refresh_display()

    def update_reference_geometry(self) -> None:
        if len(self.line_points) != 2 or self.point_a is None:
            raise ValueError("请完整选择黄线和A点")

        p1, p2 = self.line_points
        line_vec = p2 - p1
        length = float(np.linalg.norm(line_vec))
        if length < 1e-3:
            raise ValueError("黄线两点距离过短，请重新选择")
        self.line_unit = line_vec / length

        vector_to_a = self.point_a - p1
        projection = np.dot(vector_to_a, self.line_unit)
        self.point_o = p1 + projection * self.line_unit

        if not self.is_point_inside_image(self.point_o):
            raise ValueError("点O不在图像范围内，请重新设置参考线")

        perpendicular = self.point_a - self.point_o
        if np.linalg.norm(perpendicular) < 1e-3:
            raise ValueError("点A不能位于黄线上，请重新选择")
        self.perp_angle = math.atan2(float(perpendicular[1]), float(perpendicular[0]))

    # ------------------------------------------------------------------
    # ANALYSIS WORKFLOW
    # ------------------------------------------------------------------
    def perform_grayscale_analysis(self) -> None:
        if self.image_array is None:
            messagebox.showwarning("警告", "请先导入图像")
            return
        if self.point_o is None or self.perp_angle is None:
            messagebox.showwarning("警告", "请先设置参考线和点")
            return
        if not self.update_radii():
            return

        try:
            self.run_scans()
            if not any(scan["values"] for scan in self.scan_data):
                messagebox.showwarning("警告", "扫描范围内未获取到有效灰度数据")
                return
            self.export_to_excel()
            self.generate_plots()
            self.status_var.set("灰度分析完成，结果已导出")
            messagebox.showinfo("完成", "灰度分析完成，已生成Excel和图像文件")
        except Exception as exc:  # pragma: no cover - defensive
            messagebox.showerror("错误", f"灰度分析失败: {exc}")
            return
        finally:
            self.refresh_display()

    def update_radii(self) -> bool:
        try:
            small = float(self.small_radius_var.get())
            large = float(self.large_radius_var.get())
        except ValueError:
            messagebox.showerror("错误", "请输入合法的半径数值")
            return False
        if small <= 0 or large <= 0:
            messagebox.showerror("错误", "半径必须为正值")
            return False
        if small >= large:
            messagebox.showerror("错误", "大半径必须大于小半径")
            return False
        self.small_radius = small
        self.large_radius = large
        return True

    def run_scans(self) -> None:
        assert self.image_array is not None
        assert self.point_o is not None
        assert self.perp_angle is not None

        center = self.point_o
        start_angle = self.perp_angle - math.pi / 2
        self.scan_data = []

        max_step = max(int(self.large_radius - self.small_radius), 1)
        for idx in range(180):
            angle = start_angle + math.radians(idx)
            distances, values, coords = self.sample_ray(center, angle, self.small_radius, self.large_radius, max_step)
            self.scan_data.append(
                {
                    "angle_index": idx,
                    "angle_rad": angle,
                    "distances": distances,
                    "values": values,
                    "coords": coords,
                }
            )
        self.region_selections = []

    def sample_ray(
        self,
        center: np.ndarray,
        angle: float,
        radius_start: float,
        radius_end: float,
        steps: int,
    ) -> tuple[list[float], list[float], list[np.ndarray]]:
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        distances: list[float] = []
        values: list[float] = []
        coords: list[np.ndarray] = []

        if steps <= 0:
            steps = 1
        for step in range(steps + 1):
            radius = radius_start + (radius_end - radius_start) * (step / steps)
            x = float(center[0] + radius * cos_a)
            y = float(center[1] + radius * sin_a)
            if not self.is_coordinate_inside_image(x, y):
                break
            value = self.interpolate_pixel(self.image_array, x, y)
            if value is None:
                break
            distances.append(radius)
            values.append(float(value))
            coords.append(np.array([x, y], dtype=np.float32))
        return distances, values, coords

    def is_coordinate_inside_image(self, x: float, y: float) -> bool:
        if self.image_array is None:
            return False
        height, width = self.image_array.shape
        return 0 <= x < width and 0 <= y < height

    def interpolate_pixel(self, image: np.ndarray, x: float, y: float) -> float | None:
        height, width = image.shape
        if x < 0 or y < 0 or x >= width or y >= height:
            return None
        x0 = int(math.floor(x))
        y0 = int(math.floor(y))
        x1 = min(x0 + 1, width - 1)
        y1 = min(y0 + 1, height - 1)
        dx = x - x0
        dy = y - y0
        top = image[y0, x0] * (1 - dx) + image[y0, x1] * dx
        bottom = image[y1, x0] * (1 - dx) + image[y1, x1] * dx
        return float(top * (1 - dy) + bottom * dy)

    def export_to_excel(self) -> None:
        if not self.scan_data:
            return
        max_length = max((len(scan["values"]) for scan in self.scan_data), default=0)
        if max_length == 0:
            return

        excel_matrix = np.full((max_length, len(self.scan_data)), np.nan, dtype=np.float32)
        stats_rows: list[list[float | float]] = []

        for idx, scan in enumerate(self.scan_data):
            values = scan["values"]
            distances = scan["distances"]
            if values:
                excel_matrix[: len(values), idx] = values

                values_array = np.array(values)
                distances_array = np.array(distances)
                max_idx = int(np.argmax(values_array))
                min_idx = int(np.argmin(values_array))
                max_val = float(values_array[max_idx])
                min_val = float(values_array[min_idx])
                delta_h = max_val - min_val
                delta_d = abs(float(distances_array[max_idx] - distances_array[min_idx]))
                dist_max = float(distances_array[max_idx])
                dist_min = float(distances_array[min_idx])
                stats_rows.append([delta_h, delta_d, dist_max, dist_min])
            else:
                stats_rows.append([np.nan, np.nan, np.nan, np.nan])

        df1 = pd.DataFrame(excel_matrix, columns=[f"Scan_{i+1:03d}" for i in range(len(self.scan_data))])
        df2 = pd.DataFrame(
            stats_rows,
            columns=["ΔH", "ΔD", "最大灰度距离", "最小灰度距离"],
        )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        df1.to_excel(f"excel1_grayscale_{timestamp}.xlsx", index=False)
        df2.to_excel(f"excel2_stats_{timestamp}.xlsx", index=False)

    def generate_plots(self) -> None:
        if not self.scan_data:
            return
        num_scans = len(self.scan_data)
        cols = 15
        rows = math.ceil(num_scans / cols)
        fig, axes = plt.subplots(rows, cols, figsize=(cols * 1.1, rows * 1.1))
        if rows == 1:
            axes = np.array([axes])
        fig.suptitle("灰度值变化曲线 (180 次扫描)", fontsize=16)

        flat_axes = axes.flatten()
        for idx, scan in enumerate(self.scan_data):
            ax = flat_axes[idx]
            values = scan["values"]
            distances = scan["distances"]
            if values:
                ax.plot(distances, values, color="navy", linewidth=1)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_title(f"{idx + 1}", fontsize=8)
        for idx in range(num_scans, len(flat_axes)):
            flat_axes[idx].axis("off")

        plt.tight_layout(rect=[0, 0, 1, 0.96])
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        plt.savefig(f"grayscale_plots_{timestamp}.png", dpi=200)
        plt.close(fig)

    # ------------------------------------------------------------------
    # REGION SELECTION
    # ------------------------------------------------------------------
    def perform_region_selection(self) -> None:
        if self.image_array is None:
            messagebox.showwarning("警告", "请先导入图像")
            return
        if not self.scan_data:
            messagebox.showwarning("警告", "请先执行灰度分析以获取扫描数据")
            return
        thresholds = self.parse_threshold_inputs()
        if thresholds is None:
            return

        selections: list[dict] = []
        failed_thresholds: list[float] = []
        for threshold in thresholds:
            mask, points = self.build_region_mask(threshold)
            if mask is None:
                failed_thresholds.append(threshold)
                continue
            selections.append({"threshold": threshold, "mask": mask, "points": points})

        if not selections:
            messagebox.showwarning("警告", "所选阈值未生成有效区域")
            return

        # Sort to make overlay colors deterministic from low to high threshold
        selections.sort(key=lambda item: item["threshold"])
        self.region_selections = selections

        if failed_thresholds:
            joined = ", ".join(f"{t:.1f}%" for t in failed_thresholds)
            messagebox.showwarning("警告", f"以下阈值未生成有效区域: {joined}")

        self.status_var.set("区域划选完成")
        self.refresh_display()

    def parse_threshold_inputs(self) -> list[float] | None:
        try:
            low = float(self.threshold_low_var.get())
            high = float(self.threshold_high_var.get())
        except ValueError:
            messagebox.showerror("错误", "阈值请输入数字")
            return None
        thresholds = [low, high]
        for value in thresholds:
            if not 1 <= value <= 100:
                messagebox.showerror("错误", "阈值必须在1-100之间")
                return None
        self.grayscale_threshold_low = low
        self.grayscale_threshold_high = high
        return thresholds

    def build_region_mask(self, threshold_percent: float) -> tuple[np.ndarray | None, list[np.ndarray | None]]:
        height, width = self.image_array.shape
        mask = np.zeros((height, width), dtype=np.uint8)
        ratio = threshold_percent / 100.0

        index_list: list[int | None] = []
        point_list: list[np.ndarray | None] = []

        for scan in self.scan_data:
            values = scan["values"]
            coords = scan["coords"]
            if not values:
                index_list.append(None)
                point_list.append(None)
                continue
            values_array = np.array(values, dtype=np.float32)
            coords_array = np.array(coords, dtype=np.float32)
            max_idx = int(np.argmax(values_array))
            min_idx = int(np.argmin(values_array))
            max_val = float(values_array[max_idx])
            min_val = float(values_array[min_idx])
            delta_h = max_val - min_val
            if delta_h <= 0:
                index_list.append(None)
                point_list.append(None)
                continue

            if max_idx > min_idx:
                target = min_val + ratio * delta_h
                idx = next((i for i in range(min_idx, max_idx + 1) if values_array[i] >= target), None)
            else:
                target = max_val - ratio * delta_h
                idx = next((i for i in range(max_idx, min_idx + 1) if values_array[i] <= target), None)
            if idx is None:
                index_list.append(None)
                point_list.append(None)
                continue
            index_list.append(idx)
            point_list.append(coords_array[idx])

        valid_pairs = 0
        for i in range(len(self.scan_data) - 1):
            idx_a = index_list[i]
            idx_b = index_list[i + 1]
            coords_a = self.scan_data[i]["coords"]
            coords_b = self.scan_data[i + 1]["coords"]
            if idx_a is None or idx_b is None or not coords_a or not coords_b:
                continue
            p_a_start = coords_a[0]
            p_a_end = coords_a[idx_a]
            p_b_end = coords_b[idx_b]
            p_b_start = coords_b[0]
            polygon = np.array([
                [p_a_start[0], p_a_start[1]],
                [p_a_end[0], p_a_end[1]],
                [p_b_end[0], p_b_end[1]],
                [p_b_start[0], p_b_start[1]],
            ])
            polygon = np.round(polygon).astype(np.int32)
            cv2.fillPoly(mask, [polygon], 255)
            valid_pairs += 1

        if valid_pairs == 0:
            return None, point_list
        return mask.astype(bool), point_list

    def export_region(self) -> None:
        if self.image_array is None:
            messagebox.showwarning("警告", "请先导入图像")
            return
        if not self.region_selections:
            messagebox.showwarning("警告", "请先执行区域划选")
            return

        overlay = self.build_overlay_image()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        cv2.imwrite(f"region_selection_{timestamp}.png", overlay)
        self.status_var.set("区域图像已导出")
        messagebox.showinfo("完成", "区域图像已导出")

    # ------------------------------------------------------------------
    # HOUSEKEEPING
    # ------------------------------------------------------------------
    def clear_image(self) -> None:
        self.reset_state()
        self.refresh_display()
        self.status_var.set("图像已清除")


def main() -> None:
    root = tk.Tk()
    app = MRIAnalyzer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
