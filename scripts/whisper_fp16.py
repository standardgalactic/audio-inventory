import torch
import whisper

original_load_model = whisper.load_model

def load_model_fp16(name, device=None, **kwargs):
    if str(device).startswith("cuda"):
        print("Loading model into CPU memory...")
        model = original_load_model(
            name, device="cpu", **kwargs
        )

        print("Converting model to FP16...")
        model.half()

        print("Restoring normalization layers to FP32...")
        for module in model.modules():
            if isinstance(module, torch.nn.LayerNorm):
                module.float()

        print("Transferring model to GPU...")
        return model.to(device)

    return original_load_model(
        name, device=device, **kwargs
    )

whisper.load_model = load_model_fp16

from whisper.transcribe import cli

if __name__ == "__main__":
    cli()
