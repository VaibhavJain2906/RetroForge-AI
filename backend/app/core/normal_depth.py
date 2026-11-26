import numpy as np
from PIL import Image, ImageFilter
from typing import Tuple

class NormalDepthEngine:
    """
    Deterministic CPU engine for synthesizing depth and normal maps
    from 2D pixel-art textures using Sobel gradients and luminance analysis.
    """
    def __init__(self, strength: float = 1.0, blur_radius: float = 0.5):
        self.strength = strength
        self.blur_radius = blur_radius

    def generate_depth(self, image: Image.Image) -> Image.Image:
        """
        Derives normalized depth relief from luminance and alpha transparency.
        """
        rgba = image.convert("RGBA")
        r, g, b, a = rgba.split()
        
        # Calculate grayscale luminance: Y = 0.299 R + 0.587 G + 0.114 B
        gray = image.convert("L")
        
        # Apply subtle edge-preserving smoothing
        if self.blur_radius > 0:
            smoothed = gray.filter(ImageFilter.GaussianBlur(radius=self.blur_radius))
        else:
            smoothed = gray
            
        depth_arr = np.array(smoothed, dtype=np.float32)
        alpha_arr = np.array(a, dtype=np.float32) / 255.0
        
        # Mask out transparent pixels
        depth_arr = depth_arr * alpha_arr
        depth_norm = np.clip(depth_arr, 0, 255).astype(np.uint8)
        
        return Image.fromarray(depth_norm, mode="L")

    def generate_normals(self, image: Image.Image) -> Image.Image:
        """
        Computes tangent-space normal map using Sobel gradient filters.
        Normal vector N = (-k * dx, -k * dy, 1.0) / |N|
        Mapped to RGB: [ (Nx+1)/2, (Ny+1)/2, Nz ] * 255
        """
        depth_img = self.generate_depth(image)
        height = np.array(depth_img, dtype=np.float32) / 255.0
        
        # Sobel kernels
        sobel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float32) / 8.0
        sobel_y = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float32) / 8.0
        
        # Pad height map for boundary gradients
        padded = np.pad(height, pad_width=1, mode='edge')
        
        # Convolution for dx and dy
        h, w = height.shape
        dx = np.zeros_like(height)
        dy = np.zeros_like(height)
        
        for i in range(h):
            for j in range(w):
                region = padded[i:i+3, j:j+3]
                dx[i, j] = np.sum(region * sobel_x)
                dy[i, j] = np.sum(region * sobel_y)
                
        # Scale gradients by user strength
        dx = -dx * self.strength
        dy = -dy * self.strength
        dz = np.ones_like(dx)
        
        # Normalize normal vector
        norm = np.sqrt(dx**2 + dy**2 + dz**2)
        norm = np.maximum(norm, 1e-6)
        
        nx = dx / norm
        ny = dy / norm
        nz = dz / norm
        
        # Convert [-1, 1] to [0, 255]
        r = ((nx + 1.0) * 0.5 * 255.0).astype(np.uint8)
        g = ((ny + 1.0) * 0.5 * 255.0).astype(np.uint8)
        b = (nz * 255.0).astype(np.uint8)
        
        normal_rgb = np.stack([r, g, b], axis=2)
        return Image.fromarray(normal_rgb, mode="RGB")
