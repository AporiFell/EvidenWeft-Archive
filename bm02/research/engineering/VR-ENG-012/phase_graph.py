"""Engineering-only experiments for bounded reuse in directed phase correlation.

The per-edge spectral operations mirror OpenCV 5.0.0 phasecorr.cpp. The tested
packed CCS path accepts two-dimensional even, already DFT-optimal gray rasters.
"""
from math import hypot

import cv2
import numpy as np


class Scope:
    def __init__(self, shape):
        height, width = shape
        if shape != (cv2.getOptimalDFTSize(height), cv2.getOptimalDFTSize(width)) or (height % 2 or width % 2):
            raise ValueError(f'Packed experiment does not implement this geometry: {shape}')
        self.taper = cv2.createHanningWindow((width, height), cv2.CV_32F)
        self.shape = shape

    def prepare(self, plane):
        converted = plane.astype(np.float32)
        cv2.multiply(self.taper, converted, converted)
        return converted

    def spectrum(self, plane):
        return cv2.dft(self.prepare(plane), flags=cv2.DFT_REAL_OUTPUT)

    def native_edge(self, first, second):
        return cv2.phaseCorrelate(first.astype(np.float32), second.astype(np.float32), self.taper)


def magnitude_packed(spectrum):
    result = np.zeros_like(spectrum)
    # Interior columns hold re/im by row. Both exterior columns are packed by row index.
    real = spectrum[:, 1:-1:2].astype(np.float64)
    imag = spectrum[:, 2:-1:2].astype(np.float64)
    np.square(real, out=real)
    np.square(imag, out=imag)
    real += imag
    np.sqrt(real, out=real)
    result[:, 1:-1:2] = real
    parts = spectrum[1:-1:2, ::spectrum.shape[1]-1].astype(np.float64)
    tail = spectrum[2:-1:2, ::spectrum.shape[1]-1].astype(np.float64)
    np.square(parts, out=parts)
    np.square(tail, out=tail)
    parts += tail
    result[1:-1:2, ::spectrum.shape[1]-1] = np.sqrt(parts)
    result[0, ::spectrum.shape[1]-1] = np.abs(spectrum[0, ::spectrum.shape[1]-1])
    result[-1, ::spectrum.shape[1]-1] = np.abs(spectrum[-1, ::spectrum.shape[1]-1])
    return result


def spectral_edge(first, second):
    product = cv2.mulSpectrums(first, second, 0, conjB=True)
    correl = cv2.divSpectrums(product, magnitude_packed(product), 0, conjB=False)
    cv2.idft(correl, correl)
    height, width = correl.shape
    shifted = np.roll(correl, (height // 2, width // 2), axis=(0, 1))
    _, _, _, (peak_x, peak_y) = cv2.minMaxLoc(shifted)
    x_sum = y_sum = response = 0.0
    for y in range(max(0, peak_y-2), min(height, peak_y+3)):
        for x in range(max(0, peak_x-2), min(width, peak_x+3)):
            value = float(shifted[y, x])
            x_sum += x * value
            y_sum += y * value
            response += value
    total = response + 2.220446049250313e-16  # DBL_EPSILON in the frozen implementation.
    return (width / 2 - x_sum / total, height / 2 - y_sum / total), response / (height * width)


def gate(offset, response, cfg):
    if not np.isfinite([*offset, response]).all() or response < cfg['min_phase'] or hypot(*offset) > cfg['max_registration_px']:
        return None
    return np.float32([[1, 0, offset[0]], [0, 1, offset[1]]])


def run_window(planes, edges, cfg, arm, observe):
    scope = Scope(planes.shape[1:])
    if arm == 'native':
        for ref, target in edges:
            offset, response = scope.native_edge(planes[ref], planes[target])
            observe(ref, target, offset, response, gate(offset, response, cfg))
        return {'misses': 2*len(edges), 'hits': 0, 'peak_nodes': 0}
    prepare, compare = ((scope.prepare, cv2.phaseCorrelate) if arm == 'prepared'
                        else (scope.spectrum, spectral_edge))
    radius = cfg['neighbor_offset']
    cache = {}
    after = misses = peak = 0
    for ref, target in edges:
        # Any node below this bound cannot occur on a future edge in this scope.
        earliest = max(0, target - radius)
        for index in range(after, earliest):
            cache.pop(index, None)
        after = earliest
        if ref not in cache:
            cache[ref] = prepare(planes[ref])
            misses += 1
        if target not in cache:
            cache[target] = prepare(planes[target])
            misses += 1
        peak = max(peak, len(cache))
        offset, response = compare(cache[ref], cache[target])
        observe(ref, target, offset, response, gate(offset, response, cfg))
    return {'misses': misses, 'hits': 2*len(edges)-misses, 'peak_nodes': peak}
