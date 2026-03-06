"""
Export a trained PyTorch image-classification model (e.g., from a repo like
https://github.com/shukur-alom/leaf-diseases-detect.git) to TorchScript
so Farm Sage can load it directly.

Outputs:
- TorchScript model file (e.g., plant-disease-model-complete.pth)
- classes.txt (one class label per line, same order as model outputs)

Usage (examples):
  python export_torchscript.py \
    --checkpoint path/to/checkpoint.pth \
    --classes path/to/classes.txt \
    --arch resnet18 \
    --out plant-disease-model-complete.pth

If you don't have a classes.txt but have a dataset folder structure like:
  dataset/
    classA/...
    classB/...
Use --dataset dataset/ to auto-derive classes from subfolder names.

Note: This script does NOT train. Train using your preferred repo & save a
checkpoint .pth/.pt first. Then export here.
"""

import argparse
import os
import sys
from typing import List, Optional

import torch
import torch.nn as nn

try:
    import torchvision.models as models
except Exception as e:
    print("torchvision is required for common architectures (resnet, mobilenet, etc.)")
    raise


def read_classes(classes_path: Optional[str], dataset_dir: Optional[str]) -> List[str]:
    if classes_path and os.path.exists(classes_path):
        with open(classes_path, 'r', encoding='utf-8') as fh:
            return [ln.strip() for ln in fh if ln.strip()]
    if dataset_dir and os.path.isdir(dataset_dir):
        # infer from subfolders
        names = [d for d in os.listdir(dataset_dir) if os.path.isdir(os.path.join(dataset_dir, d))]
        names.sort()
        return names
    raise ValueError("Provide --classes or a dataset folder via --dataset to determine class names.")


def build_model(arch: str, num_classes: int) -> nn.Module:
    arch = arch.lower()
    if arch == 'resnet18':
        m = models.resnet18(weights=None)
        m.fc = nn.Linear(m.fc.in_features, num_classes)
        return m
    if arch == 'resnet50':
        m = models.resnet50(weights=None)
        m.fc = nn.Linear(m.fc.in_features, num_classes)
        return m
    if arch == 'mobilenet_v2':
        m = models.mobilenet_v2(weights=None)
        m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, num_classes)
        return m
    raise ValueError(f"Unsupported arch: {arch}. Try: resnet18, resnet50, mobilenet_v2")


def load_checkpoint_into_model(model: nn.Module, ckpt_path: str) -> nn.Module:
    ckpt = torch.load(ckpt_path, map_location='cpu')
    state_dict = None
    if isinstance(ckpt, dict):
        # common keys
        for key in ['state_dict', 'model_state_dict', 'model', 'net']:
            if key in ckpt and isinstance(ckpt[key], dict):
                state_dict = ckpt[key]
                break
        if state_dict is None:
            # maybe whole state_dict dumped directly
            # ensure all tensor-valued keys are present
            tensor_keys = [k for k, v in ckpt.items() if torch.is_tensor(v)]
            if len(tensor_keys) > 0:
                state_dict = ckpt
    else:
        # Entire model? try strict eval
        if hasattr(ckpt, 'state_dict'):
            state_dict = ckpt.state_dict()

    if state_dict is None:
        print("Warning: could not find a state_dict in checkpoint; attempting to load directly...")
        try:
            model = ckpt
            model.eval()
            return model
        except Exception as e:
            raise RuntimeError("Unsupported checkpoint format. Provide a state_dict or a full model.")

    # remove possible prefixes like 'module.' from DDP
    from collections import OrderedDict
    new_sd = OrderedDict()
    for k, v in state_dict.items():
        if k.startswith('module.'):
            new_sd[k[7:]] = v
        else:
            new_sd[k] = v
    model.load_state_dict(new_sd, strict=False)
    model.eval()
    return model


def export_torchscript(model: nn.Module, out_path: str, img_size: int = 224):
    model.eval()
    dummy = torch.randn(1, 3, img_size, img_size)
    try:
        scripted = torch.jit.script(model)
    except Exception:
        scripted = torch.jit.trace(model, dummy)
    torch.jit.save(scripted, out_path)
    print(f"Saved TorchScript to {out_path}")


def write_classes_txt(classes: List[str], out_dir: str):
    path = os.path.join(out_dir, 'classes.txt')
    with open(path, 'w', encoding='utf-8') as fh:
        for c in classes:
            fh.write(c + '\n')
    print(f"Wrote classes.txt ({len(classes)} classes) to {path}")


def main():
    ap = argparse.ArgumentParser(description='Export trained PyTorch model to TorchScript for Farm Sage.')
    ap.add_argument('--checkpoint', required=True, help='Path to trained checkpoint (.pth/.pt)')
    ap.add_argument('--classes', default=None, help='Path to classes.txt (one label per line)')
    ap.add_argument('--dataset', default=None, help='Folder with class subdirectories to infer class order')
    ap.add_argument('--arch', default='resnet18', help='Base architecture: resnet18|resnet50|mobilenet_v2')
    ap.add_argument('--img-size', type=int, default=224, help='Image size used during export')
    ap.add_argument('--out', default='plant-disease-model-complete.pth', help='Output TorchScript path')
    args = ap.parse_args()

    classes = read_classes(args.classes, args.dataset)
    model = build_model(args.arch, num_classes=len(classes))
    model = load_checkpoint_into_model(model, args.checkpoint)
    export_torchscript(model, args.out, args.img_size)
    out_dir = os.path.dirname(os.path.abspath(args.out)) or os.getcwd()
    # Write classes.txt next to output if not provided or to keep alignment
    write_classes_txt(classes, out_dir)


if __name__ == '__main__':
    main()
