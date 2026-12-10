"""Build a repeatable, class-balanced COCO subset for instance segmentation."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import shutil
import tempfile
import time
from urllib.request import urlopen

from PIL import Image
import numpy as np
import yaml
from ultralytics.data.converter import merge_multi_segment
from settings import DATA, ROOT, WORDS

def candidates(split):
    anno = next(DATA.rglob(f"instances_{split}2017.json"))
    with anno.open(encoding="utf-8") as stream:
        data = json.load(stream)
    labels = {cat["id"]: cat["name"] for cat in data["categories"]}
    images = {im["id"]: im for im in data["images"]}
    groups = defaultdict(list)
    for a in data["annotations"]:
        name = labels[a["category_id"]]
        if name in WORDS and not a["iscrowd"] and isinstance(a["segmentation"], list) and a["area"] > 4:
            groups[a["image_id"]].append((name, a["segmentation"]))
    return images, groups

def choose(groups, count, seed):
    rng = random.Random(seed)
    pools = {name: [] for name in WORDS}
    for key, items in groups.items():
        for name in {row[0] for row in items}:
            pools[name].append(key)
    for pool in pools.values():
        rng.shuffle(pool)
    chosen = {}
    while len(chosen) < count:
        start = len(chosen)
        for pool in pools.values():
            while pool and pool[-1] in chosen:
                pool.pop()
            if pool:
                chosen[pool.pop()] = True
            if len(chosen) == count:
                break
        if len(chosen) == start:
            break
    return list(chosen)

def get_image(split, meta):
    filename = meta["file_name"]
    for folder in (DATA / (split+"2017") / (split+"2017"), DATA / (split+"2017"), DATA / "cache" / (split+"2017")):
        file = folder / filename
        if file.is_file():
            return file
    file.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://s3.amazonaws.com/images.cocodataset.org/{split}2017/{filename}"
    for attempt in range(3):
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=file.parent,delete=False) as tmp:
                temp = Path(tmp.name)
                with urlopen(url, timeout=45) as src:
                    shutil.copyfileobj(src, tmp)
            with Image.open(temp) as im:
                im.load()
                if im.size != (meta["width"],meta["height"]):
                    raise ValueError(f"Wrong image dimensions: {filename}")
            temp.replace(file)
            return file
        except Exception:
            if attempt == 2:
                raise
            time.sleep(attempt+1)
        finally:
            if temp:
                temp.unlink(missing_ok=True)

def segmentation_lines(im, items, names):
    lines = []
    for name, polys in items:
        pts = np.concatenate(merge_multi_segment(polys)) if len(polys)>1 else np.array(polys[0]).reshape(-1,2)
        coords = np.clip(pts / [im["width"],im["height"]], 0, 1).ravel()
        if len(coords)>=6:
            lines.append(str(names.index(name))+" "+" ".join(f"{v:.6f}" for v in coords))
    return lines

def build_split(split, count, seed, stage):
    images, groups = candidates(split)
    ids = choose(groups, count, seed)
    target = stage / "images" / split
    labels = stage / "labels" / split
    target.mkdir(parents=True)
    labels.mkdir(parents=True)
    names = list(WORDS)
    def save(key):
        im = images[key]
        src = get_image(split, im)
        dst = target / src.name
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
        lines = segmentation_lines(im, groups[key], names)
        (labels / (src.stem+".txt")).write_text("\n".join(lines),encoding="ascii")
        return len(lines)
    with ThreadPoolExecutor(max_workers=8) as pool:
        objects = sum(pool.map(save, ids))
    print(f"{split}: {len(ids)} images, {objects} masks", flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--train",type=int,default=72)
    ap.add_argument("--val",type=int,default=36)
    ap.add_argument("--seed",type=int,default=42)
    args=ap.parse_args()
    if min(args.train,args.val)<1:
        ap.error("Counts must be positive")
    dest=ROOT/"prepared"/f"coco18-{args.train}-{args.val}-{args.seed}"
    if (dest/"data.yaml").exists():
        print(dest/"data.yaml");return
    dest.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage=Path(tmp)/"subset"
        for split,num in (("train",args.train),("val",args.val)):
            build_split(split,num,args.seed,stage)
        config=dict(path=dest.as_posix(),train="images/train",val="images/val",names=list(WORDS))
        (stage/"data.yaml").write_text(yaml.safe_dump(config,sort_keys=False),encoding="utf8")
        stage.rename(dest)
    print(dest/"data.yaml")

if __name__=="__main__":
    main()

