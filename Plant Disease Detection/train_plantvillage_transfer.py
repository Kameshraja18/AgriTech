import argparse
import json
import os
import random
from dataclasses import asdict, dataclass
from datetime import datetime

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, models, transforms


@dataclass
class TrainConfig:
    data_dir: str
    output_dir: str
    image_size: int = 256
    batch_size: int = 32
    epochs: int = 10
    lr: float = 3e-4
    weight_decay: float = 1e-4
    val_split: float = 0.15
    seed: int = 42
    num_workers: int = 2
    model: str = 'resnet18'


def set_seed(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def build_model(model_name: str, num_classes: int) -> nn.Module:
    model_name = model_name.lower().strip()

    if model_name == 'resnet18':
        m = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        m.fc = nn.Linear(m.fc.in_features, num_classes)
        return m

    if model_name == 'mobilenet_v3_small':
        m = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
        m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, num_classes)
        return m

    if model_name == 'efficientnet_b0':
        m = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
        m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, num_classes)
        return m

    raise ValueError(f'Unsupported model: {model_name}')


def accuracy(logits: torch.Tensor, y: torch.Tensor) -> float:
    preds = logits.argmax(dim=1)
    return float((preds == y).float().mean().item())


def main() -> None:
    p = argparse.ArgumentParser(description='Train a PlantVillage-style leaf disease model (transfer learning).')
    p.add_argument('--data-dir', required=True, help='Folder with class subfolders (ImageFolder layout).')
    p.add_argument('--output-dir', default='.', help='Where to write checkpoints and metadata.')
    p.add_argument('--image-size', type=int, default=256)
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--epochs', type=int, default=10)
    p.add_argument('--lr', type=float, default=3e-4)
    p.add_argument('--weight-decay', type=float, default=1e-4)
    p.add_argument('--val-split', type=float, default=0.15)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--num-workers', type=int, default=2)
    p.add_argument('--model', default='resnet18', choices=['resnet18', 'mobilenet_v3_small', 'efficientnet_b0'])

    args = p.parse_args()
    cfg = TrainConfig(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        image_size=args.image_size,
        batch_size=args.batch_size,
        epochs=args.epochs,
        lr=args.lr,
        weight_decay=args.weight_decay,
        val_split=args.val_split,
        seed=args.seed,
        num_workers=args.num_workers,
        model=args.model,
    )

    set_seed(cfg.seed)
    os.makedirs(cfg.output_dir, exist_ok=True)

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    train_tfms = transforms.Compose(
        [
            transforms.Resize((cfg.image_size, cfg.image_size)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(10),
            transforms.ColorJitter(brightness=0.1, contrast=0.1, saturation=0.1, hue=0.02),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )

    val_tfms = transforms.Compose(
        [
            transforms.Resize((cfg.image_size, cfg.image_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )

    full_ds = datasets.ImageFolder(cfg.data_dir, transform=train_tfms)
    class_names = list(full_ds.classes)

    # Ensure stable label order persisted for inference.
    classes_path = os.path.join(cfg.output_dir, 'classes.txt')
    with open(classes_path, 'w', encoding='utf-8') as fh:
        for name in class_names:
            fh.write(f'{name}\n')

    n_total = len(full_ds)
    n_val = int(n_total * cfg.val_split)
    n_train = n_total - n_val
    train_ds, val_ds = random_split(full_ds, [n_train, n_val], generator=torch.Generator().manual_seed(cfg.seed))

    # Swap transforms for val subset
    val_ds.dataset = datasets.ImageFolder(cfg.data_dir, transform=val_tfms)

    train_loader = DataLoader(
        train_ds,
        batch_size=cfg.batch_size,
        shuffle=True,
        num_workers=cfg.num_workers,
        pin_memory=torch.cuda.is_available(),
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=cfg.batch_size,
        shuffle=False,
        num_workers=cfg.num_workers,
        pin_memory=torch.cuda.is_available(),
    )

    model = build_model(cfg.model, num_classes=len(class_names)).to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)

    best_val_acc = -1.0
    best_path = os.path.join(cfg.output_dir, 'best_state_dict.pth')

    for epoch in range(1, cfg.epochs + 1):
        model.train()
        running_loss = 0.0
        running_acc = 0.0
        for xb, yb in train_loader:
            xb = xb.to(device)
            yb = yb.to(device)

            optimizer.zero_grad(set_to_none=True)
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()

            running_loss += float(loss.item())
            running_acc += accuracy(logits.detach(), yb)

        train_loss = running_loss / max(1, len(train_loader))
        train_acc = running_acc / max(1, len(train_loader))

        model.eval()
        val_loss = 0.0
        val_acc = 0.0
        with torch.no_grad():
            for xb, yb in val_loader:
                xb = xb.to(device)
                yb = yb.to(device)
                logits = model(xb)
                val_loss += float(criterion(logits, yb).item())
                val_acc += accuracy(logits, yb)
        val_loss = val_loss / max(1, len(val_loader))
        val_acc = val_acc / max(1, len(val_loader))

        print(
            f'Epoch {epoch:02d}/{cfg.epochs} | '
            f'train loss {train_loss:.4f} acc {train_acc:.4f} | '
            f'val loss {val_loss:.4f} acc {val_acc:.4f}'
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save(model.state_dict(), best_path)

    meta = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'device': str(device),
        'best_val_acc': best_val_acc,
        'num_classes': len(class_names),
        'classes_file': os.path.basename(classes_path),
        'best_state_dict': os.path.basename(best_path),
        'config': asdict(cfg),
    }

    with open(os.path.join(cfg.output_dir, 'train_meta.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, indent=2)

    print('Saved:')
    print(f'  - {best_path}')
    print(f'  - {classes_path}')
    print(f'  - {os.path.join(cfg.output_dir, "train_meta.json")}')
    print('Next: export to TorchScript using `Plant Disease Detection/export_torchscript.py`.')


if __name__ == '__main__':
    main()
