"""The painter: the only file that knows which image model is used. Replace it to paint with something else.

Model: FLUX.2 [klein] 4B, Apache 2.0, runs on the local video card, nothing leaves the computer.
Run it with the Python of the model environment, not with the one the other tools use:

    E:/AI/repaint/venv/Scripts/python.exe Tools/Repaint/paint.py            serve jobs until idle for 15 minutes

A job is a json file in E:/AI/repaint/jobs:
    {"image": "in.png", "refs": ["style.png"], "prompt": "...", "seed": 1, "strength": 1.0, "steps": 4, "out": "out.png"}
"image" is the picture to repaint (the result has its size, both sides divisible by 16), "refs" show the look.
strength 1 paints from pure noise and only looks at "image"; lower values start from "image" itself and keep more of it.
The job file is renamed to *.done or *.failed (with the error inside). Other scripts use submit() and wait().
"""
import gc
import glob
import hashlib
import json
import os
import sys
import time
import traceback

WORK = os.environ.get("REPAINT_WORK", "E:/AI/repaint")
JOBS = os.path.join(WORK, "jobs")
MODEL = os.path.join(WORK, "klein4b")
PROMPTS = os.path.join(WORK, "raw", "prompts")
IDLE_SECONDS = 15 * 60


# ------------------------------------------------------------------ client ---
def submit(job, name):
    os.makedirs(JOBS, exist_ok=True)
    path = os.path.join(JOBS, f"{name}.{time.time_ns()}.json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(job, f)
    os.replace(path + ".tmp", path)
    return path


def wait(paths, timeout=55):
    """True when every job is painted; raises on a failed one; False when the time is over (call again)."""
    end = time.time() + timeout
    while True:
        for p in paths:
            if os.path.exists(p + ".failed"):
                raise RuntimeError(open(p + ".failed", encoding="utf-8").read())
        if all(os.path.exists(p + ".done") for p in paths):
            return True
        if time.time() > end:
            return False
        time.sleep(0.3)


# ------------------------------------------------------------------ server ---
class Painter:
    def __init__(self):
        import torch
        from diffusers import AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler, Flux2KleinPipeline
        from diffusers import Flux2Transformer2DModel
        from transformers import AutoTokenizer

        self.torch = torch
        dtype = torch.bfloat16
        self.pipe = Flux2KleinPipeline(
            scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(MODEL, subfolder="scheduler"),
            vae=AutoencoderKLFlux2.from_pretrained(MODEL, subfolder="vae", torch_dtype=dtype),
            text_encoder=None,
            tokenizer=AutoTokenizer.from_pretrained(MODEL, subfolder="tokenizer"),
            transformer=Flux2Transformer2DModel.from_pretrained(MODEL, subfolder="transformer", torch_dtype=dtype),
            is_distilled=True)
        # Weights are stored in 8 bits and computed in 16: half the memory, so the model fits beside the open editor.
        # When the card is full Windows starts to swap video memory and one picture takes minutes instead of seconds.
        if os.environ.get("REPAINT_FULL_PRECISION") != "1":
            self.pipe.transformer.enable_layerwise_casting(storage_dtype=torch.float8_e4m3fn, compute_dtype=dtype)
        self.pipe.transformer.to("cuda")
        self.pipe.vae.to("cuda")
        torch.cuda.empty_cache()
        self.pipe.set_progress_bar_config(disable=True)

    @staticmethod
    def embeds_path(prompt):
        return os.path.join(PROMPTS, hashlib.sha1(prompt.encode("utf-8")).hexdigest() + ".pt")

    def encode(self, prompts):
        """Prompt embeddings, cached on disk. The text model runs in main memory (the card has no room for both) and
        is dropped at once: it takes 8 GB the editor needs."""
        prompts = [p for p in dict.fromkeys(prompts) if not os.path.exists(self.embeds_path(p))]
        if not prompts:
            return
        from transformers import Qwen3ForCausalLM
        torch = self.torch
        self.pipe.text_encoder = Qwen3ForCausalLM.from_pretrained(MODEL, subfolder="text_encoder", dtype=torch.bfloat16)
        os.makedirs(PROMPTS, exist_ok=True)
        with torch.no_grad():
            for prompt in prompts:
                value, _ = self.pipe.encode_prompt(prompt=prompt, device="cpu")
                torch.save(value, self.embeds_path(prompt))
        self.pipe.text_encoder = None
        gc.collect()

    def embeds(self, prompt):
        self.encode([prompt])
        return self.torch.load(self.embeds_path(prompt), weights_only=True).to("cuda", self.torch.bfloat16)

    def paint(self, job):
        import numpy as np
        from PIL import Image
        torch, pipe = self.torch, self.pipe

        image = Image.open(job["image"]).convert("RGB")
        width, height = image.size
        assert width % 16 == 0 and height % 16 == 0, f"{job['image']}: {image.size} is not divisible by 16"
        refs = [Image.open(p).convert("RGB") for p in job.get("refs", [])]
        steps, strength = job.get("steps", 4), job.get("strength", 1.0)
        generator = torch.Generator("cuda").manual_seed(job.get("seed", 1))
        extra = {}

        with torch.no_grad():
            if strength < 1.0:
                # Start from the picture mixed with noise. The scheduler bends the noise levels, so ask it for the first.
                sigmas = np.linspace(strength, strength / steps, steps)
                from diffusers.pipelines.flux2.pipeline_flux2_klein import compute_empirical_mu
                mu = compute_empirical_mu(image_seq_len=(width // 16) * (height // 16), num_steps=steps)
                pipe.scheduler.set_timesteps(sigmas=sigmas, device="cuda", mu=mu)
                first = float(pipe.scheduler.sigmas[0])
                pixels = pipe.image_processor.preprocess(image, height=height, width=width).to("cuda", pipe.vae.dtype)
                clean = pipe._encode_vae_image(pixels, generator).float()
                noise = torch.randn(clean.shape, generator=generator, device="cuda", dtype=torch.float32)
                extra = {"sigmas": list(sigmas), "latents": ((1 - first) * clean + first * noise).to(torch.bfloat16)}

            embeds = self.embeds(job["prompt"])
            result = pipe(image=([image] if job.get("look", True) else []) + refs or None,
                          prompt_embeds=embeds, width=width, height=height,
                          num_inference_steps=steps, guidance_scale=1.0, generator=generator, **extra).images[0]

        os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
        result.save(job["out"])


def serve():
    os.makedirs(JOBS, exist_ok=True)
    start = time.time()
    painter = Painter()
    torch = painter.torch
    print(f"ready in {time.time() - start:.0f} s, {torch.cuda.memory_allocated() / 1e9:.1f} GB on the card", flush=True)
    last = time.time()
    while time.time() - last < IDLE_SECONDS and not os.path.exists(os.path.join(JOBS, "stop")):
        jobs = sorted(glob.glob(os.path.join(JOBS, "*.json")), key=os.path.getmtime)
        if not jobs:
            time.sleep(0.2)
            continue
        prompts = []
        for path in jobs:
            with open(path, encoding="utf-8") as f:
                prompts.append(json.load(f)["prompt"])
        painter.encode(prompts)
        path, start = jobs[0], time.time()
        try:
            with open(path, encoding="utf-8") as f:
                job = json.load(f)
            painter.paint(job)
            os.replace(path, path + ".done")
            note = "ok"
        except Exception:
            with open(path + ".failed", "w", encoding="utf-8") as f:
                f.write(traceback.format_exc())
            os.remove(path)
            note = "FAILED"
        torch.cuda.empty_cache()                                                         # torch keeps 3 GB more than it needs, other programs want them
        print(f"{os.path.basename(path)} {note} {time.time() - start:.1f} s, "
              f"peak {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)
        last = time.time()
    if os.path.exists(os.path.join(JOBS, "stop")):
        os.remove(os.path.join(JOBS, "stop"))
    print("stopped", flush=True)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    serve()
