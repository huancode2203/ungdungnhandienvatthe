"""Build the COCO + Oxford-IIIT Pet experiment without changing original images."""
import csv
import hashlib
import io
import json
import os
import random
import shutil
import tarfile
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image
from prepare import choose
from settings import ROOT, DATA, WORDS

SEED = 741
BASE = ROOT/"prepared"/"coco18-720-252-74"
DEST = ROOT/"prepared"/"mixed18-v1"
ARCHIVE = DATA/"pets-source"/"oxford-iiit-pet.tgz"

def link(src, dest):
    try:
        os.link(src, dest)
    except OSError:
        shutil.copy2(src, dest)

def write_coco(staging, log):
    for phase in ("train", "val", "test"):
        for kind in ("images", "labels"):
            (staging/kind/phase).mkdir(parents=True)
    available = {}
    for f in sorted((BASE/"labels/val").glob("*.txt")):
        available[f.stem] = [(list(WORDS)[int(line.split()[0])],None) for line in f.read_text().splitlines()]
    exposed = {p.stem for p in (ROOT/"static/scenes").glob("*.jpg")}
    exposed.update(p.stem for p in (ROOT/"prepared/coco18-72-36-42/images/val").glob("*.jpg"))
    test = set(choose({k:v for k,v in available.items() if k not in exposed},126,SEED))
    for origin in ("train","val"):
        for im in sorted((BASE/"images"/origin).glob("*.jpg")):
            phase = "test" if origin=="val" and im.stem in test else origin
            label = BASE/"labels"/origin/(im.stem+".txt")
            link(im,staging/"images"/phase/im.name)
            link(label,staging/"labels"/phase/label.name)
            log.append((phase,"COCO",im.name,im.stem))

def select_pets(lines, n, rng, exclude):
    groups=defaultdict(list)
    for line in lines.splitlines():
        if line.startswith("#") or not line.strip():continue
        name, breed, species, *_=line.split()
        if name not in exclude: groups[breed].append((name,species))
    for group in groups.values():rng.shuffle(group)
    chosen=[]
    while len(chosen)<n and any(groups.values()):
        for breed in sorted(groups,key=int):
            if groups[breed]:chosen.append(groups[breed].pop())
            if len(chosen)>=n:break
    return chosen

def write_pets(staging, log):
    # Two streaming passes avoid ever extracting untrusted archive paths.
    lists={}
    with tarfile.open(ARCHIVE,"r|gz") as tar:
        for m in tar:
            for stem in ("trainval","test"):
                if m.isfile() and m.name.endswith("/annotations/"+stem+".txt"):
                    lists[stem]=tar.extractfile(m).read().decode()
            if len(lists)==2:break
    rng=random.Random(SEED)
    val=select_pets(lists["trainval"],36,rng,set())
    train=select_pets(lists["trainval"],144,rng,{n for n,_ in val})
    test=select_pets(lists["test"],54,rng,set())
    wanted={n:(phase,s) for phase,records in (("train",train),("val",val),("test",test)) for n,s in records}
    imgs={};masks={}
    with tarfile.open(ARCHIVE,"r|gz") as tar:
        for member in tar:
            path=Path(member.name)
            if not member.isfile() or path.stem not in wanted:continue
            if path.suffix==".jpg" and path.parent.name=="images":imgs[path.stem]=tar.extractfile(member).read()
            elif path.suffix==".png" and path.parent.name=="trimaps":masks[path.stem]=tar.extractfile(member).read()
    assert set(imgs)==set(masks)==set(wanted)
    (staging/"pet_test_masks").mkdir()
    for name,(phase,species) in wanted.items():
        # Use the annotated pet crop; other objects in Oxford backgrounds lack annotations.
        rgb=Image.open(io.BytesIO(imgs[name])).convert("RGB")
        trimap=np.asarray(Image.open(io.BytesIO(masks[name])))
        fg=(trimap==1).astype(np.uint8)
        x,y,w,h=cv2.boundingRect(fg)
        if not w or not h or rgb.size!=fg.shape[::-1]:
            print("Excluded invalid pet mask:",name,flush=True)
            continue
        pad=max(4,round(.1*max(w,h)))
        box=(max(0,x-pad),max(0,y-pad),min(rgb.width,x+w+pad),min(rgb.height,y+h+pad))
        rgb=rgb.crop(box); fg=fg[box[1]:box[3],box[0]:box[2]]
        contours,_=cv2.findContours(fg,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        contour=max(contours,key=cv2.contourArea)
        poly=cv2.approxPolyDP(contour,0.7,True).reshape(-1,2)
        assert len(poly)>=3,name
        pts=poly / np.array(rgb.size)
        cls=list(WORDS).index("cat" if species=="1" else "dog")
        stem="pet_"+name
        rgb.save(staging/"images"/phase/(stem+".jpg"),quality=93)
        row=str(cls)+" "+" ".join(f"{p:.6f}" for p in pts.flatten())
        (staging/"labels"/phase/(stem+".txt")).write_text(row+"\n")
        if phase=="test":
            Image.fromarray(fg*255).save(staging/"pet_test_masks"/(stem+".png"))
        log.append((phase,"Oxford-IIIT Pet",stem+".jpg",name))

def main():
    if (DEST/"data.yaml").exists():
        print(DEST);return
    if not (BASE/"data.yaml").exists() or not ARCHIVE.exists():
        raise SystemExit("Run prepare.py --train 720 --val 252 --seed 74 and download the Oxford archive first.")
    rows=[]
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        d=Path(tmp)/"dataset"
        write_coco(d,rows);write_pets(d,rows)
        seen={}
        for phase,source,filename,_ in rows:
            digest=hashlib.sha256((d/"images"/phase/filename).read_bytes()).hexdigest()
            if digest in seen and seen[digest]!=phase: raise ValueError("Duplicate image across splits: "+filename)
            seen[digest]=phase
        with (d/"manifest.csv").open("w",newline="",encoding="utf8") as f:
            writer=csv.writer(f);writer.writerow(("split","source","filename","source_id"));writer.writerows(rows)
        cfg=dict(path=DEST.as_posix(),train="images/train",val="images/val",test="images/test",names=list(WORDS))
        (d/"data.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False))
        d.rename(DEST)
    print(Counter((r[0],r[1]) for r in rows))
if __name__=="__main__":main()


