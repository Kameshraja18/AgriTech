import os
from collections import Counter

import torch
from PIL import Image
import numpy as np


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, 'Plant Disease Detection')
TEST_DIR = os.path.join(MODEL_DIR, 'test')


def ensure_resnet9_registered():
    """Register a ResNet9 class under __main__.ResNet9 to support legacy checkpoints."""
    import torch.nn as nn
    try:
        import __main__ as _main
        if getattr(_main, 'ResNet9', None) is not None:
            return getattr(_main, 'ResNet9')
    except Exception:
        pass

    def conv_block(in_channels: int, out_channels: int, pool: bool = False):
        layers = [
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        ]
        if pool:
            layers.append(nn.MaxPool2d(2))
        return nn.Sequential(*layers)

    class ResNet9(nn.Module):
        def __init__(self, in_channels: int = 3, num_classes: int = 38):
            super().__init__()
            self.conv1 = conv_block(in_channels, 64)
            self.conv2 = conv_block(64, 128, pool=True)
            self.res1 = nn.Sequential(conv_block(128, 128), conv_block(128, 128))
            self.conv3 = conv_block(128, 256, pool=True)
            self.conv4 = conv_block(256, 512, pool=True)
            self.res2 = nn.Sequential(conv_block(512, 512), conv_block(512, 512))
            self.classifier = nn.Sequential(
                nn.MaxPool2d(4),
                nn.Flatten(),
                nn.Linear(512, num_classes),
            )

        def forward(self, xb):
            out = self.conv1(xb)
            out = self.conv2(out)
            out = self.res1(out) + out
            out = self.conv3(out)
            out = self.conv4(out)
            out = self.res2(out) + out
            out = self.classifier(out)
            return out

    try:
        import __main__ as _main
        setattr(_main, 'ResNet9', ResNet9)
    except Exception:
        pass

    return ResNet9


def find_model_path() -> str:
    for name in ['plant-disease-model-complete.pth', 'plant-disease-model.pth']:
        p = os.path.join(MODEL_DIR, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError('No .pth model found under Plant Disease Detection/')


def read_classes() -> list[str] | None:
    cls = os.path.join(MODEL_DIR, 'classes.txt')
    if os.path.exists(cls):
        with open(cls, 'r', encoding='utf-8') as fh:
            names = [ln.strip() for ln in fh if ln.strip()]
        return names or None

    try:
        from utils.plant_disease_labels import CLASS_NAMES
        return list(CLASS_NAMES)
    except Exception:
        return None


def infer_input_size(model) -> int:
    # mirrors app.py heuristic
    with torch.no_grad():
        for size in (256, 224, 128, 64):
            try:
                x = torch.zeros(1, 3, size, size)
                y = model(x)
                if hasattr(y, 'logits'):
                    y = y.logits
                _ = y.shape
                return size
            except Exception:
                continue
    return 256


def preprocess(img: Image.Image, size: int, variant: str) -> torch.Tensor:
    img = img.convert('RGB').resize((size, size))
    arr = np.asarray(img).astype('float32')

    if variant == 'imagenet':
        arr = arr / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype='float32')
        std = np.array([0.229, 0.224, 0.225], dtype='float32')
        arr = (arr - mean) / std
    elif variant == '0_1':
        arr = arr / 255.0
    elif variant == '0_255':
        # raw uint8 scale as float
        pass
    else:
        raise ValueError(f'Unknown variant: {variant}')

    arr = np.transpose(arr, (2, 0, 1))
    return torch.from_numpy(arr).unsqueeze(0)


def predict(model, x: torch.Tensor) -> tuple[int, float, list[tuple[int, float]]]:
    with torch.no_grad():
        out = model(x)
        if hasattr(out, 'logits'):
            out = out.logits
        probs = torch.softmax(out, dim=1)
        idx = int(torch.argmax(probs, dim=1).item())
        top1 = float(probs[0, idx].item())
        k = min(3, probs.shape[1])
        vals, inds = torch.topk(probs[0], k=k)
        topk = list(zip([int(i) for i in inds.tolist()], [float(v) for v in vals.tolist()]))
        return idx, top1, topk


def main() -> None:
    model_path = find_model_path()
    print(f'Model: {model_path}')

    model = None
    try:
        model = torch.jit.load(model_path, map_location='cpu')
        model.eval()
        print('Loaded via torch.jit.load (TorchScript).')
    except Exception as e:
        print(f'torch.jit.load failed: {e}')
        # Mirror app.py safety behavior for PyTorch 2.6+.
        import inspect
        load_kwargs = {}
        try:
            if 'weights_only' in inspect.signature(torch.load).parameters:
                load_kwargs['weights_only'] = False
        except Exception:
            pass

        resnet9 = ensure_resnet9_registered()
        obj = None
        try:
            from torch.serialization import safe_globals  # type: ignore
            with safe_globals([resnet9]):
                obj = torch.load(model_path, map_location='cpu', **load_kwargs)
        except Exception:
            # Last resort: try load without safe_globals (may still fail)
            obj = torch.load(model_path, map_location='cpu', **load_kwargs)
        if hasattr(obj, 'eval'):
            model = obj
            model.eval()
            print('Loaded via torch.load (eager module).')
        else:
            raise RuntimeError('Model file is not TorchScript and not a full module; export TorchScript first.')

    size = infer_input_size(model)
    print(f'Inferred input size: {size}')

    # Determine output dimension
    with torch.no_grad():
        y = model(torch.zeros(1, 3, size, size))
        if hasattr(y, 'logits'):
            y = y.logits
        out_dim = int(y.shape[1])
    print(f'Output classes: {out_dim}')

    classes = read_classes()
    if classes:
        print(f'Label source: {"classes.txt" if os.path.exists(os.path.join(MODEL_DIR, "classes.txt")) else "utils.plant_disease_labels"} ({len(classes)} labels)')
    else:
        print('Label source: NONE')

    images = [
        os.path.join(TEST_DIR, f)
        for f in os.listdir(TEST_DIR)
        if f.lower().endswith(('.jpg', '.jpeg', '.png'))
    ]
    images.sort()

    sample = images[:12] if len(images) > 12 else images
    print(f'Testing {len(sample)} images from: {TEST_DIR}')

    for variant in ['imagenet', '0_1', '0_255']:
        preds = []
        top1s = []
        print(f'\n== Preprocess variant: {variant} ==')
        for p in sample:
            img = Image.open(p)
            x = preprocess(img, size=size, variant=variant)
            idx, top1, topk = predict(model, x)
            preds.append(idx)
            top1s.append(top1)
            label = classes[idx] if classes and idx < len(classes) else f'class_{idx}'
            print(f'{os.path.basename(p):>24s} -> {label:>35s}  conf={top1:.3f}  top3={topk}')

        counts = Counter(preds)
        uniq = len(counts)
        avg_conf = sum(top1s) / max(1, len(top1s))
        most = counts.most_common(1)[0]
        print(f'Unique predicted indices: {uniq} | most_common={most} | avg_conf={avg_conf:.3f}')


if __name__ == '__main__':
    main()
