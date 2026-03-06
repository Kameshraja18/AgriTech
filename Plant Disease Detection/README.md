# Plant Disease Detection – Model Integration

Farm Assist loads a TorchScript PyTorch model from this folder:
- `plant-disease-model-complete.pth`
- `classes.txt` (one label per line, **same order as the model outputs**)

If `classes.txt` is missing, the app falls back to built-in canonical labels, but best accuracy/compatibility comes from shipping the exact `classes.txt` used in training.

## Option A (recommended): Train locally (transfer learning)

If you have a dataset in ImageFolder format:

```
dataset/
   ClassA/...
   ClassB/...
```

Run:

```powershell
python .\train_plantvillage_transfer.py --data-dir .\dataset --output-dir .\out --epochs 10 --image-size 256 --model resnet18
```

This produces:
- `.\out\best_state_dict.pth`
- `.\out\classes.txt`

## Option B: Use an existing checkpoint (your own)

If you already trained a checkpoint elsewhere, make sure you have a matching `classes.txt`.

## Export to TorchScript
From this folder in PowerShell:

```powershell
# If you trained with torchvision models like resnet18
python .\export_torchscript.py `
   --checkpoint .\out\best_state_dict.pth `
   --classes .\out\classes.txt `
   --arch resnet18 `
   --img-size 256 `
   --out .\plant-disease-model-complete.pth
```

If you don’t have a classes.txt but have a dataset structured as subfolders, use `--dataset` instead of `--classes` to infer labels.

## 3) Place files
- Put `plant-disease-model-complete.pth` and `classes.txt` directly under:
   - `Plant Disease Detection/`

## 4) Restart Flask and verify
- Restart your Flask server.
- Check health:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-RestMethod -Uri http://127.0.0.1:5000/api/tools/health -UseBasicParsing | ConvertTo-Json -Depth 4"
```

You should see: `"disease_detector_loaded": true`.

## 5) Test disease detection
- Using base64 JSON (Windows PowerShell):

```powershell
$img = [Convert]::ToBase64String([IO.File]::ReadAllBytes('C:\\path\\to\\leaf.jpg'))
$body = @{ image_base64 = $img } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/tools/disease-detect -Method Post -ContentType 'application/json' -Body $body | ConvertTo-Json -Depth 5
```

- Or multipart form:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/tools/disease-detect -Method Post -Form @{ file = Get-Item 'C:\\path\\to\\leaf.jpg' } | ConvertTo-Json -Depth 5
```

If successful, response includes:
- `prediction`
- `model_type: "pytorch"`
- Optional `top_k` with scores.

## Notes
- TorchScript is preferred for speed and portability.
- The app will also try Keras `Disease prediction/model.h5` if TorchScript isn’t present.
- Make sure you have rights to use any dataset/weights you train with or import.