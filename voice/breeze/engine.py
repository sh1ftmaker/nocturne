"""Breeze TTS 2 in batches, as its own server does it (src/breeze_infer/api.py _generate_batch_pcm), without the server."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
import torch
from transformers.generation.logits_process import LogitsProcessorList
from breeze_infer.api import _checkpoint_head_weights, _swapped_weights
from breeze_infer.batch import BatchDepthDecoder, eager_batch_modules
from breeze_infer.runtime import load_runtime, resolve_device, set_all_seeds, update_generation_config_for_breeze
from breeze_infer.templates import get_template, prepare_inputs, select_template_name
from models.logits_process import GeneratedTokenRepetitionPenaltyLogitsProcessor


class Engine:
    rate = 24000

    def __init__(self, model=HERE.parent / "models" / "breeze-tts-2", biggest=64):
        self.tok, self.model, self.codec = load_runtime(Path(model), device=resolve_device(), attn_implementation="eager")
        update_generation_config_for_breeze(self.model)
        self.heads = _checkpoint_head_weights(self.model)
        self.depth = BatchDepthDecoder(self.model, max_batch_size=biggest)

    def speak(self, texts, instruction=None, ref=None, ref_text="", cfg=4.0, seed=42, longest=400):
        """texts: words, or (words, instruction) each with its own. Returns float arrays at self.rate. longest: in tokens, 12.5 a second."""
        reqs = []
        for i, t in enumerate(texts):
            words, ins = t if isinstance(t, tuple) else (t, instruction)
            r = {"id": f"b{i}", "text": words, "speaker": "S0"}
            if ins: r["instruction"] = ins
            if ref: r["ref_audio_path"], r["ref_text"] = str(ref), ref_text
            reqs.append(r)
        kind = {select_template_name(r) for r in reqs}
        assert len(kind) == 1, kind
        set_all_seeds(seed)
        inputs = prepare_inputs(self.tok, self.codec, self.model, reqs, get_template(kind.pop()), guidance_scale=cfg, guidance_scale_ref=None, guidance_scale_ins=None)
        lp = LogitsProcessorList([GeneratedTokenRepetitionPenaltyLogitsProcessor(1.1)])
        with eager_batch_modules(self.model):
            if cfg != 1.0: self.depth.prepare(len(reqs))
            set_all_seeds(seed)
            with torch.inference_mode(), _swapped_weights(self.heads), self.depth.bound(self.model):
                out = self.model.generate(**inputs, output_audio=True, audio_tokenizer=self.codec, logits_processor=lp, max_new_tokens=longest)
        return [x.detach().float().cpu().numpy().reshape(-1) for x in out]
