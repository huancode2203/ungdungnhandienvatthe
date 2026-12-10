import argparse
import json
import base64
import io
from pathlib import Path
from threading import Lock
import cv2
from flask import Flask, abort, jsonify, render_template, request, send_file
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
import torch
from ultralytics import YOLO
from settings import ROOT, WEIGHTS, WORDS

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024
lock = Lock()
loaded = {}
torch.set_num_threads(4)

def checkpoints():
    options = {"base": WEIGHTS}
    for path in sorted((ROOT/"runs").glob("*/weights/best.pt")):
        options[path.parent.parent.name] = path
    return options

def samples():
    return json.loads((ROOT / "static" / "gallery.json").read_text(encoding="utf8"))

@app.get("/")
def home():
    return render_template("index.html", models=checkpoints(), scenes=samples())

@app.post("/api/detect")
def detect():
    upload = request.files.get("image")
    key = request.form.get("model","base")
    weights = checkpoints().get(key)
    if upload is None or weights is None or not weights.is_file():
        return jsonify(error="Thiếu ảnh hoặc mô hình không tồn tại."),400
    try:
        with Image.open(upload.stream) as raw:
            if raw.width * raw.height > 32_000_000:
                return jsonify(error="Ảnh quá lớn. Hãy dùng ảnh dưới 32 megapixel."),400
            rgb = ImageOps.exif_transpose(raw).convert("RGB")
            rgb.thumbnail((1000,1000))
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError):
        return jsonify(error="Hãy chọn một ảnh JPG, PNG hoặc WebP đọc được."),400
    with lock:
        if key not in loaded:
            loaded[key] = YOLO(str(weights))
        result = loaded[key].predict(rgb,imgsz=640,conf=0.25,retina_masks=True,
                                     device=0 if torch.cuda.is_available() else "cpu",verbose=False)[0]
    items=[]
    if result.masks is not None:
        for cls,conf,mask in zip(result.boxes.cls.tolist(),result.boxes.conf.tolist(),result.masks.data.cpu().numpy()):
            name = result.names[int(cls)]
            if name not in WORDS:
                continue
            binary = (mask>0.5).astype("uint8")
            x,y,w,h = cv2.boundingRect(binary)
            if w*h==0 or binary.sum()<binary.size*0.004:
                continue
            ok,encoded = cv2.imencode(".png",binary[y:y+h,x:x+w]*255)
            if ok:
                items.append(dict(name=name,word=WORDS[name],score=round(conf,3),x=x,y=y,
                                  mask=base64.b64encode(encoded).decode("ascii")))
    buf=io.BytesIO()
    rgb.save(buf,format="JPEG",quality=88)
    return jsonify(image=base64.b64encode(buf.getvalue()).decode("ascii"),width=rgb.width,
                   height=rgb.height,items=items)

@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Ảnh vượt giới hạn 12 MB."),413

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8765)
    app.run(host="127.0.0.1",port=parser.parse_args().port,debug=False)

