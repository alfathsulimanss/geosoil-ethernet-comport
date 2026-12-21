from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d
from scipy.optimize import brentq


@dataclass
class TaylorResult:
    slope_initial: float
    intercept_initial: float
    slope_115: float
    sqrt_t90: float
    t90_min: float
    d90: float
    cv_mm2_per_min: float
    initial_slice: Tuple[int, int]


@dataclass
class CasagrandeResult:
    d0: float
    slope_primary: float
    intercept_primary: float
    slope_secondary: float
    intercept_secondary: float
    log_t100: float
    t100_min: float
    d100: float
    d50: float
    t50_min: float
    cv_mm2_per_min: float
    primary_slice: Tuple[int, int]
    secondary_slice: Tuple[int, int]


@dataclass
class ConsolidationResult:
    taylor: TaylorResult
    casagrande: CasagrandeResult


class ConsolidationAnalyzer:
    """
    Compute Cv from consolidation data using:
    1) Taylor square-root-of-time method (t90)
    2) Casagrande log-time method (t100, t50)

    Inputs are assumed to be:
    - time in minutes
    - deformation/settlement (or pore pressure proxy) in mm-like units
    - drainage path d in mm

    Output Cv unit: mm^2/min
    """

    def __init__(
        self,
        time_array: Sequence[float],
        deformation_array: Sequence[float],
        d_drainage_mm: float,
    ) -> None:
        t, y = self._prepare_data(time_array, deformation_array)
        if d_drainage_mm <= 0:
            raise ValueError("d_drainage_mm must be > 0")

        self.time_min = t
        self.deformation = y
        self.d_drainage_mm = float(d_drainage_mm)

        self.sqrt_time = np.sqrt(self.time_min)
        self.log_time = np.log10(self.time_min)

    @staticmethod
    def _prepare_data(
        time_array: Sequence[float],
        deformation_array: Sequence[float],
    ) -> Tuple[np.ndarray, np.ndarray]:
        t = np.asarray(time_array, dtype=float)
        y = np.asarray(deformation_array, dtype=float)

        if t.size != y.size:
            raise ValueError("time_array and deformation_array must have same length")
        if t.size < 8:
            raise ValueError("Need at least 8 points for robust consolidation analysis")

        mask = np.isfinite(t) & np.isfinite(y) & (t > 0)
        t = t[mask]
        y = y[mask]

        if t.size < 8:
            raise ValueError("Insufficient valid points after cleaning")

        order = np.argsort(t)
        t = t[order]
        y = y[order]

        t_unique, idx = np.unique(t, return_index=True)
        y_unique = y[idx]

        if t_unique.size < 8:
            raise ValueError("Need at least 8 unique time points")

        return t_unique, y_unique

    @staticmethod
    def _fit_line(x: np.ndarray, y: np.ndarray) -> Tuple[float, float, float]:
        slope, intercept = np.polyfit(x, y, 1)
        yhat = slope * x + intercept
        ss_res = np.sum((y - yhat) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r2 = 1.0 if ss_tot == 0 else 1.0 - (ss_res / ss_tot)
        return float(slope), float(intercept), float(r2)

    @staticmethod
    def _choose_linear_slice(
        x: np.ndarray,
        y: np.ndarray,
        start_idx: int,
        end_idx: int,
        min_window: int = 5,
    ) -> Tuple[int, int]:
        best_score = -np.inf
        best = (start_idx, min(start_idx + min_window, end_idx))

        for i in range(start_idx, max(start_idx + 1, end_idx - min_window + 1)):
            max_j = min(end_idx, i + 12)
            for j in range(i + min_window, max_j + 1):
                xs = x[i:j]
                ys = y[i:j]
                slope, _, r2 = ConsolidationAnalyzer._fit_line(xs, ys)
                score = abs(slope) * max(r2, 0.0)
                if score > best_score:
                    best_score = score
                    best = (i, j)
        return best

    @staticmethod
    def _find_curve_line_intersection(
        x_curve: np.ndarray,
        y_curve: np.ndarray,
        slope: float,
        intercept: float,
        from_x: Optional[float] = None,
    ) -> Tuple[float, float]:
        curve = interp1d(x_curve, y_curve, kind="linear", bounds_error=False, fill_value="extrapolate")

        def f(xx: float) -> float:
            return float(curve(xx) - (slope * xx + intercept))

        x = x_curve
        if from_x is not None:
            x = x[x >= from_x]
            if x.size < 2:
                raise ValueError("Not enough points beyond requested intersection start")

        for i in range(len(x) - 1):
            a = float(x[i])
            b = float(x[i + 1])
            fa = f(a)
            fb = f(b)
            if fa == 0:
                xi = a
                yi = float(curve(xi))
                return xi, yi
            if fa * fb <= 0:
                xi = brentq(f, a, b)
                yi = float(curve(xi))
                return float(xi), yi

        raise ValueError("No intersection found between line and data curve")

    @staticmethod
    def _find_time_at_deformation(
        t: np.ndarray,
        y: np.ndarray,
        y_target: float,
    ) -> float:
        data = interp1d(t, y, kind="linear", bounds_error=False, fill_value="extrapolate")

        def f(tt: float) -> float:
            return float(data(tt) - y_target)

        for i in range(len(t) - 1):
            a = float(t[i])
            b = float(t[i + 1])
            fa = f(a)
            fb = f(b)
            if fa == 0:
                return a
            if fa * fb <= 0:
                return float(brentq(f, a, b))

        raise ValueError("No crossing found for target deformation")

    def taylor_method(
        self,
        initial_slice: Optional[Tuple[int, int]] = None,
        auto_start_fraction: float = 0.0,
        auto_end_fraction: float = 0.4,
    ) -> TaylorResult:
        x = self.sqrt_time
        y = self.deformation

        n = len(x)
        if initial_slice is None:
            i0 = max(0, int(auto_start_fraction * n))
            i1 = min(n, max(i0 + 6, int(auto_end_fraction * n)))
            initial_slice = self._choose_linear_slice(x, y, i0, i1, min_window=5)

        a, b = initial_slice
        slope, intercept, _ = self._fit_line(x[a:b], y[a:b])

        slope_115 = slope / 1.15
        from_x = float(x[min(b, n - 2)])
        sqrt_t90, d90 = self._find_curve_line_intersection(x, y, slope_115, intercept, from_x=from_x)
        t90 = sqrt_t90 ** 2

        if t90 <= 0:
            raise ValueError("Computed t90 <= 0; verify selected initial range")

        cv = (0.848 * (self.d_drainage_mm ** 2)) / t90

        return TaylorResult(
            slope_initial=slope,
            intercept_initial=intercept,
            slope_115=slope_115,
            sqrt_t90=float(sqrt_t90),
            t90_min=float(t90),
            d90=float(d90),
            cv_mm2_per_min=float(cv),
            initial_slice=(a, b),
        )

    def casagrande_method(
        self,
        t1_index: int = 0,
        primary_slice: Optional[Tuple[int, int]] = None,
        secondary_slice: Optional[Tuple[int, int]] = None,
    ) -> CasagrandeResult:
        t = self.time_min
        y = self.deformation
        xlog = self.log_time
        n = len(t)

        if t1_index < 0 or t1_index >= n:
            raise ValueError("t1_index out of range")

        t1 = float(t[t1_index])
        t4 = 4.0 * t1

        y_interp_t = interp1d(t, y, kind="linear", bounds_error=False, fill_value="extrapolate")
        d_t1 = float(y_interp_t(t1))
        d_4t1 = float(y_interp_t(t4))
        d0 = 2.0 * d_t1 - d_4t1

        if primary_slice is None:
            p0 = int(0.2 * n)
            p1 = int(0.65 * n)
            primary_slice = self._choose_linear_slice(xlog, y, p0, p1, min_window=5)

        if secondary_slice is None:
            s0 = int(0.65 * n)
            s1 = n
            secondary_slice = self._choose_linear_slice(xlog, y, s0, s1, min_window=5)

        pa, pb = primary_slice
        sa, sb = secondary_slice

        m1, c1, _ = self._fit_line(xlog[pa:pb], y[pa:pb])
        m2, c2, _ = self._fit_line(xlog[sa:sb], y[sa:sb])

        if abs(m1 - m2) < 1e-12:
            raise ValueError("Primary and secondary lines are nearly parallel; cannot find t100")

        log_t100 = (c2 - c1) / (m1 - m2)
        t100 = 10.0 ** log_t100
        d100 = m1 * log_t100 + c1

        d50 = 0.5 * (d0 + d100)
        t50 = self._find_time_at_deformation(t, y, d50)

        if t50 <= 0:
            raise ValueError("Computed t50 <= 0; verify Casagrande slices")

        cv = (0.197 * (self.d_drainage_mm ** 2)) / t50

        return CasagrandeResult(
            d0=float(d0),
            slope_primary=float(m1),
            intercept_primary=float(c1),
            slope_secondary=float(m2),
            intercept_secondary=float(c2),
            log_t100=float(log_t100),
            t100_min=float(t100),
            d100=float(d100),
            d50=float(d50),
            t50_min=float(t50),
            cv_mm2_per_min=float(cv),
            primary_slice=(pa, pb),
            secondary_slice=(sa, sb),
        )

    def analyze(
        self,
        taylor_initial_slice: Optional[Tuple[int, int]] = None,
        cas_t1_index: int = 0,
        cas_primary_slice: Optional[Tuple[int, int]] = None,
        cas_secondary_slice: Optional[Tuple[int, int]] = None,
    ) -> ConsolidationResult:
        taylor = self.taylor_method(initial_slice=taylor_initial_slice)
        cas = self.casagrande_method(
            t1_index=cas_t1_index,
            primary_slice=cas_primary_slice,
            secondary_slice=cas_secondary_slice,
        )
        return ConsolidationResult(taylor=taylor, casagrande=cas)

    def plot_methods(
        self,
        taylor: Optional[TaylorResult] = None,
        casagrande: Optional[CasagrandeResult] = None,
        figsize: Tuple[float, float] = (13, 5),
    ) -> Tuple[plt.Figure, Tuple[plt.Axes, plt.Axes]]:
        if taylor is None:
            taylor = self.taylor_method()
        if casagrande is None:
            casagrande = self.casagrande_method()

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)

        # Taylor plot
        x = self.sqrt_time
        y = self.deformation
        ax1.plot(x, y, "bo-", ms=4, lw=1.2, label="Measured data")

        xa = np.array([x.min(), x.max()])
        y_init = taylor.slope_initial * xa + taylor.intercept_initial
        y_115 = taylor.slope_115 * xa + taylor.intercept_initial

        ax1.plot(xa, y_init, "r--", lw=1.5, label="Initial straight line")
        ax1.plot(xa, y_115, "g--", lw=1.5, label="1.15-factor line")

        ax1.plot(taylor.sqrt_t90, taylor.d90, "ro", ms=7, label="t90 intersection")
        ax1.axvline(taylor.sqrt_t90, color="k", ls=":", lw=1)
        ax1.axhline(taylor.d90, color="k", ls=":", lw=1)

        ax1.set_title("Taylor: Square Root of Time")
        ax1.set_xlabel("sqrt(time) [sqrt(min)]")
        ax1.set_ylabel("Deformation")
        ax1.grid(True, ls=":", alpha=0.5)
        ax1.legend(loc="best", fontsize=9)
        ax1.text(
            0.02,
            0.02,
            f"t90 = {taylor.t90_min:.4f} min\nCv = {taylor.cv_mm2_per_min:.6f} mm^2/min",
            transform=ax1.transAxes,
            va="bottom",
            bbox=dict(facecolor="white", alpha=0.8, edgecolor="0.7"),
        )

        # Casagrande plot
        xlog = self.log_time
        ax2.plot(xlog, y, "bo-", ms=4, lw=1.2, label="Measured data")

        xb = np.array([xlog.min(), xlog.max()])
        y_p = casagrande.slope_primary * xb + casagrande.intercept_primary
        y_s = casagrande.slope_secondary * xb + casagrande.intercept_secondary

        ax2.plot(xb, y_p, "m--", lw=1.5, label="Primary line")
        ax2.plot(xb, y_s, "c--", lw=1.5, label="Secondary line")

        ax2.plot(casagrande.log_t100, casagrande.d100, "ro", ms=7, label="d100 / t100")
        ax2.axhline(casagrande.d0, color="gray", ls="--", lw=1.2, label="d0 (t1,4t1)")
        ax2.axhline(casagrande.d50, color="orange", ls="--", lw=1.2, label="d50")
        ax2.axvline(np.log10(casagrande.t50_min), color="orange", ls=":", lw=1.2, label="t50")
        ax2.axvline(casagrande.log_t100, color="red", ls=":", lw=1.2, label="t100")

        ax2.set_title("Casagrande: Log Time")
        ax2.set_xlabel("log10(time [min])")
        ax2.set_ylabel("Deformation")
        ax2.grid(True, ls=":", alpha=0.5)
        ax2.legend(loc="best", fontsize=8)
        ax2.text(
            0.02,
            0.02,
            f"t50 = {casagrande.t50_min:.4f} min\n"
            f"t100 = {casagrande.t100_min:.4f} min\n"
            f"Cv = {casagrande.cv_mm2_per_min:.6f} mm^2/min",
            transform=ax2.transAxes,
            va="bottom",
            bbox=dict(facecolor="white", alpha=0.8, edgecolor="0.7"),
        )

        fig.tight_layout()
        return fig, (ax1, ax2)


def analyze_consolidation(
    time_array: Sequence[float],
    deformation_array: Sequence[float],
    d_drainage_mm: float,
    taylor_initial_slice: Optional[Tuple[int, int]] = None,
    cas_t1_index: int = 0,
    cas_primary_slice: Optional[Tuple[int, int]] = None,
    cas_secondary_slice: Optional[Tuple[int, int]] = None,
) -> ConsolidationResult:
    analyzer = ConsolidationAnalyzer(time_array, deformation_array, d_drainage_mm)
    return analyzer.analyze(
        taylor_initial_slice=taylor_initial_slice,
        cas_t1_index=cas_t1_index,
        cas_primary_slice=cas_primary_slice,
        cas_secondary_slice=cas_secondary_slice,
    )
