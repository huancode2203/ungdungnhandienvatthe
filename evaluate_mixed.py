"""Evaluate semantic label-aligned models on the frozen test split at app resolution."""
import argparse
from collections import defaultdict
import contextlib
import copy
import csv
import io
import json
from pathlib import Path
import time
import cv2
import numpy as np
from PIL import Image
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval
from pycocotools import mask as mapi
import torch
from ultralytics import YOLO
from settings import ROOT, DATA, WORDS, WEIGHTS
from prepare_mixed import DEST

def encode(a):
    r=mapi.encode(np.asfortranarray(a.astype("uint8")))
    r["counts"]=r["counts"].decode("ascii")
    return r

def ground_truth():
    paths=sorted((DEST/"images/test").glob("*.jpg"))
    if (DEST/"test-ground-truth.json").exists():
        return COCO(str(DEST/"test-ground-truth.json")),paths
    source=json.loads(next(DATA.rglob("instances_val2017.json")).read_bytes())
    cats={x["id"]:x["name"] for x in source["categories"] if x["name"] in WORDS}
    catnum={n:i+1 for i,n in enumerate(WORDS)}
    paths=sorted((DEST/"images/test").glob("*.jpg"))
    idmap={int(p.stem):i for i,p in enumerate(paths,1) if p.stem.isdigit()}
    ims=[];anns=[]
    for im in source["images"]:
        if im["id"] in idmap:ims.append(dict(im,id=idmap[im["id"]],source="COCO"))
    for a in source["annotations"]:
        if a["image_id"] in idmap and a["category_id"] in cats:
            anns.append(dict(a,id=len(anns)+1,image_id=idmap[a["image_id"]],category_id=catnum[cats[a["category_id"]]]))
    for i,p in enumerate(paths,1):
        if p.stem.isdigit():continue
        mask=np.asarray(Image.open(DEST/"pet_test_masks"/(p.stem+".png")))>0
        h,w=mask.shape
        cls=int((DEST/"labels/test"/(p.stem+".txt")).read_text().split()[0])
        r=encode(mask)
        anns.append(dict(id=len(anns)+1,image_id=i,category_id=cls+1,iscrowd=0,area=int(mask.sum()),
                         bbox=mapi.toBbox(r).tolist(),segmentation=r))
        ims.append(dict(id=i,file_name=p.name,width=w,height=h,source="Oxford"))
    coco=COCO()
    coco.dataset=dict(images=ims,annotations=anns,categories=[dict(id=i,name=n) for n,i in catnum.items()],info={})
    coco.createIndex()
    return coco,paths

def score(coco,pred,ids,category_ids,kind):
    with contextlib.redirect_stdout(io.StringIO()):
        dt=coco.loadRes(copy.deepcopy(pred))
        ev=COCOeval(coco,dt,kind)
        ev.params.imgIds=ids;ev.params.catIds=category_ids
        ev.evaluate();ev.accumulate();ev.summarize()
    precision=ev.eval["precision"][:,:,:,0,-1]
    per={}
    curves={}
    for j,idx in enumerate(ev.params.catIds):
        a=precision[:,:,j]
        v=a[a>=0]
        per[coco.cats[idx]["name"]]=float(v.mean()) if v.size else None
    for k,row in enumerate(precision[0]):
        valid=row[row>=0]
        curves[str(k/100)]=float(valid.mean()) if valid.size else None
    return dict(AP=float(ev.stats[0]),AP50=float(ev.stats[1]),classes=per,pr50=curves)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--weights",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    coco,paths=ground_truth()
    model=YOLO(str(a.weights))
    words=list(WORDS);cls_ids=[i for i,n in model.names.items() if n in WORDS]
    pred=[];tap=defaultdict(int);coverage=defaultdict(int);quality=defaultdict(int)
    torch.set_num_threads(4)
    for i,pth in enumerate(paths,1):
        im=coco.imgs[i];source=im["source"];is_pet=source=="Oxford"
        r=model.predict(str(pth),imgsz=640,conf=.001,iou=.7,max_det=100,classes=cls_ids,
                        retina_masks=True,device=0 if torch.cuda.is_available() else "cpu",verbose=False)[0]
        observed=[]
        if r.masks is not None:
            for cid,s,m,box in zip(r.boxes.cls.tolist(),r.boxes.conf.tolist(),r.masks.data.cpu().numpy(),
                                     r.boxes.xyxy.tolist()):
                name=r.names[int(cid)]
                if is_pet and name not in ("cat","dog"):continue
                mask=m.astype(bool)
                if not mask.any():continue
                pred.append(dict(image_id=i,category_id=words.index(name)+1,score=s,segmentation=encode(mask),
                                 bbox=[box[0],box[1],box[2]-box[0],box[3]-box[1]]))
                if s>=.25 and mask.mean()>=.004:observed.append((name,mask))
        gt=[(coco.cats[o["category_id"]]["name"],coco.annToMask(o).astype(bool)) for o in coco.imgToAnns[i] if not o["iscrowd"]]
        suggested={name for name,_ in observed}
        truth={name for name,_ in gt}
        quality["suggested"]+=len(suggested); quality["present"]+=len(suggested & truth)
        coverage["images"]+=1;coverage["playable"]+=int(bool(suggested))
        for name,mask in gt:
            if mask.mean()<.004:continue
            nonoverlap=mask.copy()
            for n,other in gt:
                if n!=name:nonoverlap &= ~other
            if not nonoverlap.any():continue
            yy,xx=np.unravel_index(np.argmax(cv2.distanceTransform(nonoverlap.astype("uint8"),cv2.DIST_L2,3)),mask.shape)
            guesses={n for n,m in observed if m[yy,xx]}
            tap["total"]+=1;tap["correct"]+=int(guesses=={name})
    allids=list(coco.imgs);catids=list(coco.cats)
    groups={"overall":(allids,catids),"COCO":([i for i in allids if coco.imgs[i]["source"]=="COCO"],catids),
            "Oxford":([i for i in allids if coco.imgs[i]["source"]=="Oxford"],[words.index(n)+1 for n in ("cat","dog")])}
    report={}
    for source,(ids,cats) in groups.items():
        report[source]={}
        for kind in ("segm","bbox"):
            # Segmentation area in COCOeval should be computed from masks, not boxes.
            dets=[{k:v for k,v in d.items() if k!=("bbox" if kind=="segm" else "segmentation")} for d in pred]
            report[source][kind]=score(coco,dets,ids,cats,kind)
    report["app_proxy"]=dict(tap=tap,coverage=coverage,quality=quality)
    report["weights"]=str(a.weights)
    (a.out/"evaluation.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(a.weights.name,report["overall"]["segm"]["AP"],dict(tap))
if __name__=="__main__":main()

