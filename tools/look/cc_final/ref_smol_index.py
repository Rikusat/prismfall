# -*- coding: utf-8 -*-
"""SmolVLM2-256M-Video-Instruct で参照動画の目次を作る（Ric の指定の道具・docs/87 §4）。CPU。5 秒おきの静止画（sheets.py の f_*.jpg）を 2 枚ずつ（10 秒）渡す。
   🔴 目次づくりだけ。判断の根拠にしない（英語しか読めない・もっともらしい誤りを言う）。 py smol_index.py <名前…>"""
import os, sys, glob, time
os.environ.setdefault("HF_HOME", r"C:\xgear_tools\hf")
import torch
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText
MID = "HuggingFaceTB/SmolVLM2-256M-Video-Instruct"
proc = AutoProcessor.from_pretrained(MID)
model = AutoModelForImageTextToText.from_pretrained(MID, torch_dtype=torch.float32).eval()
def ask(imgs, q, n=70):
    msgs = [{"role": "user", "content": [{"type": "image"} for _ in imgs] + [{"type": "text", "text": q}]}]
    prompt = proc.apply_chat_template(msgs, add_generation_prompt=True)
    inp = proc(text=prompt, images=imgs, return_tensors="pt")
    with torch.no_grad():
        out = model.generate(**inp, do_sample=False, max_new_tokens=n)
    return proc.batch_decode(out[:, inp["input_ids"].shape[1]:], skip_special_tokens=True)[0].strip().replace("\n", " ")
ROOT = r"C:\xgear_tools\ref_frames"
out = open(os.path.join(ROOT, "smolvlm_index.txt"), "a", encoding="utf-8")
def w(s):
    print(s, flush=True); out.write(s + "\n"); out.flush()
# 対照: 答えの分かる枚（g01 の 0:00 = タイトルのロゴの札）
c = Image.open(os.path.join(ROOT, "g01", "f_00001.jpg")).convert("RGB")
w("[CONTROL g01 0:00] Q=What text is written in this image? -> " + ask([c], "What text is written in this image?", 30))
for name in sys.argv[1:]:
    fr = sorted(glob.glob(os.path.join(ROOT, name, "f_*.jpg")))
    step = 5.0 if name.startswith("g") else 0.5
    grp = 2 if name.startswith("g") else 4
    for i in range(0, len(fr), grp):
        t0 = time.time()
        imgs = [Image.open(f).convert("RGB").resize((960, 540)) for f in fr[i:i + grp]]
        a = ask(imgs, "These are consecutive frames of a video game. In one sentence, what is the player doing and what happens? Then list visible on-screen interface elements.")
        t = i * step
        w("[%s %d:%04.1f] (%.0fs) %s" % (name, int(t // 60), t % 60, time.time() - t0, a))
w("[DONE]")
