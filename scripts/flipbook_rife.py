"""Run RIFE motion estimation on transparent sprite frames."""

import importlib
import sys
import types

import cv2
import numpy as np


def premultiply(frame):
    pixels = frame.astype(np.float32) / 255
    pixels[..., :3] *= pixels[..., 3:4]
    return pixels


def unpremultiply(pixels):
    alpha = pixels[..., 3:4].clip(0, 1)
    rgb = np.divide(pixels[..., :3], alpha, out=np.zeros_like(pixels[..., :3]), where=alpha > 1 / 255)
    frame = np.round(np.concatenate((rgb.clip(0, 1), alpha), axis=2) * 255).astype(np.uint8)
    frame[frame[..., 3] <= 1] = 0
    return frame


def remap_rgba(frame, x, y):
    return unpremultiply(cv2.remap(premultiply(frame), x, y, cv2.INTER_LINEAR))


class Rife:
    """Apply the RIFE 4.25 Lite motion fields to premultiplied RGBA."""

    def __init__(self, model_dir, device):
        import torch

        self.torch = torch
        self.device = torch.device(device)
        if self.device.type == "cpu":
            torch.set_num_threads(4)
        module = types.ModuleType("_sprite_rife")
        module.__path__ = [str(model_dir.resolve())]
        sys.modules[module.__name__] = module
        architecture = importlib.import_module(module.__name__ + ".IFNet_HDv3_v4_25_lite")
        self.warp = architecture.warp
        self.net = architecture.IFNet()
        weights = torch.load(model_dir / "flownet_v4.25.lite.pkl", map_location="cpu", weights_only=True)
        weights = {name.removeprefix("module."): value for name, value in weights.items()}
        self.net.load_state_dict({name: value for name, value in weights.items() if name.startswith(("block", "encode."))})
        self.net.eval().to(self.device)
        self.blocks = [self.net.block0, self.net.block1, self.net.block2, self.net.block3, self.net.block4]

    def pair(self, first, second):
        torch = self.torch
        ys, xs = np.where((first[..., 3] > 1) | (second[..., 3] > 1))
        height, width = first.shape[:2]
        left, top = max(0, int(xs.min()) - 16), max(0, int(ys.min()) - 16)
        right, bottom = min(width, int(xs.max()) + 17), min(height, int(ys.max()) + 17)
        h, w = bottom - top, right - left
        pad_h, pad_w = (-h) % 128, (-w) % 128
        pw, ph = w + pad_w, h + pad_h
        rgba = []
        for frame in (first, second):
            pixels = premultiply(frame[top:bottom, left:right])
            tensor = torch.from_numpy(pixels).permute(2, 0, 1).unsqueeze(0)
            rgba.append(torch.nn.functional.pad(tensor, (0, pad_w, 0, pad_h)).to(self.device))
        rgba0, rgba1 = rgba
        matte = torch.tensor([0.12, 0.16, 0.20], device=self.device).view(1, 3, 1, 1)
        img0, img1 = [pixels[:, :3] + matte * (1 - pixels[:, 3:4]) for pixels in rgba]
        grid_x = torch.linspace(-1, 1, pw, device=self.device).view(1, 1, 1, pw).expand(1, 1, ph, pw)
        grid_y = torch.linspace(-1, 1, ph, device=self.device).view(1, 1, ph, 1).expand(1, 1, ph, pw)
        grid = torch.cat((grid_x, grid_y), 1)
        divisor = ((pw - 1) / 2, (ph - 1) / 2)
        with torch.inference_mode():
            f0, f1 = [self.net.encode(img) for img in (img0, img1)]

        def warp(tensor, flow):
            return self.warp(tensor, flow, divisor, grid)

        @torch.inference_mode()
        def sample(t):
            step = torch.full((1, 1, ph, pw), t, device=self.device)
            flow, mask, feature = self.blocks[0](
                torch.cat((img0, img1, f0, f1, step), 1), scale=self.net.scale_list[0]
            )
            for block, scale in zip(self.blocks[1:], self.net.scale_list[1:]):
                flow0, flow1 = flow[:, :2], flow[:, 2:4]
                layer = torch.cat((
                    warp(img0, flow0), warp(img1, flow1), warp(f0, flow0), warp(f1, flow1),
                    step, mask, feature,
                ), 1)
                delta, mask, feature = block(layer, flow, scale=scale)
                flow = flow + delta
            blend = mask.sigmoid()
            output = warp(rgba0, flow[:, :2]) * blend + warp(rgba1, flow[:, 2:4]) * (1 - blend)
            swatch = output[0, :, :h, :w].permute(1, 2, 0).cpu().numpy()
            frame = np.zeros_like(first)
            frame[top:bottom, left:right] = unpremultiply(swatch)
            return frame

        return sample
