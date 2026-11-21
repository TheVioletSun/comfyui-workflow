# comfyui-workflow

## Installation

1. Python 3 (the latter, the better), PIP
2. NVidia drivers + CUDA (check with `nvidia-smi`
3. Create virtual environment for comfy with `python3 -m venv comfyui`, activate it with `source /path/to/venv/comfyui/bin/activate`.
4. Install comfy-cli `pip install comfy-cli`, then `comfy install`.
5. Install pytorch (pick the one, compatible with your CUDA), like `pip install --pre torch torchvision torchaudio --index-url https://download.pytorch.org/whl/nightly/cu135` (check official pythorch site for currently available versions/urls). You can check if it works with python statements 
```
import torch
print(torch.cuda.is_available())
```
6. Installed GGUF models go under `unet` folder of the comfyui directory, clip/prompting under `text_encoders`, vae encoders under `vae`.


## Tips

For better performance under low VRAM (4-8 GB), launch comfy as `python main.py --force-fp16 --enable-manager --lowvram --preview-method auto --use-split-cross-attention`.

