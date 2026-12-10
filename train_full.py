"""One-command preparation, GPU training, and evaluation for Tim quanh em."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from settings import DATA, ROOT, WORDS

MIXED = ROOT / "prepared/mixed18-v1"
SEED = 741
DEFAULT_CUDA = ROOT / ".venv/Scripts/python.exe"
APP_PY = ROOT / ".venv/Scripts/python.exe"

def folder(phase, smoke):
    base = DATA / (phase + "2017")
    choices = [base / base.name, base]
    if smoke:
        choices.append(DATA / "cache" / base.name)
    for p in choices:
        if p.is_dir() and next(p.glob("*.jpg"), None):
            return p
    raise SystemExit(f"Khong thay anh JPG. Giai nen vao {base} roi chay lai.")

def prepare(args, dest):
    from prepare import candidates, choose, segmentation_lines
    from prepare_mixed import link
    import yaml
    source = {s:folder(s,args.smoke) for s in ("train","val")}
    if (dest/"data.yaml").is_file():
        return
    original = list(csv.DictReader((MIXED/"manifest.csv").open(encoding="utf8")))
    excluded = {r["filename"] for r in original if r["split"]=="test"}
    names = list(WORDS)
    known = {}
    dest.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root=Path(tmp)/"build"
        manifest=[]
        for split in ("test","val","train"):
            imgs=root/"images"/split
            labs=root/"labels"/split
            imgs.mkdir(parents=True);labs.mkdir(parents=True)
            def add(path, label, origin, ident, digest):
                if digest in known:
                    return False
                known[digest]=split
                link(path,imgs/path.name)
                (labs/(path.stem+".txt")).write_text(label,encoding="ascii")
                manifest.append((split,origin,path.name,ident))
                return True
            for r in original:
                if r["split"]!=split or (split!="test" and r["source"]=="COCO"):
                    continue
                img=MIXED/"images"/split/r["filename"]
                label=(MIXED/"labels"/split/(img.stem+".txt")).read_text()
                add(img,label,r["source"],r["source_id"],hashlib.sha256(img.read_bytes()).digest())
            if split=="test":continue
            meta,groups=candidates(split)
            available={p.name for p in source[split].glob("*.jpg")}
            allowed=available-excluded
            eligible={k:g for k,g in groups.items() if meta[k]["file_name"] in allowed}
            use_all = args.all_targets and split == "train"
            if use_all and len(eligible) != len(groups):
                raise SystemExit(f"Missing {len(groups)-len(eligible)} COCO target images; check extraction in {source[split]}")
            count = len(eligible) if use_all else (args.train_images if split=="train" else args.val_images)
            if len(eligible)<count:
                raise SystemExit(f"{split}: chi co {len(eligible)} anh hop le, can {count}. Kiem tra thu muc {source[split]}.")
            keys = sorted(eligible) if use_all else choose(eligible,min(len(eligible),count+min(100,count)),SEED)
            def read(key):
                im=meta[key];img=source[split]/im["file_name"]
                lines=segmentation_lines(im,eligible[key],names)
                return img,"\n".join(lines),hashlib.sha256(img.read_bytes()).digest()
            added=0
            with ThreadPoolExecutor(max_workers=4) as executor:
                for img,label,digest in executor.map(read,keys):
                    if label and add(img,label,"COCO",int(img.stem),digest):
                        added+=1
                    if added==count:break
            if use_all:
                print(f"Used {added}/{count} eligible COCO training images after deduplication",flush=True)
            elif added!=count:
                raise ValueError("Too few unique images")
            del eligible,groups,meta
        with (root/"manifest.csv").open("w",newline="",encoding="utf8") as f:
            w=csv.writer(f);w.writerow(["split","source","filename","source_id"]);w.writerows(manifest)
        config=dict(path=dest.as_posix(),train="images/train",val="images/val",test="images/test",names=names)
        (root/"data.yaml").write_text(yaml.safe_dump(config,sort_keys=False))
        root.rename(dest)
        print("Images:",dict(Counter(r[0] for r in manifest)),flush=True)

def train(args,dest):
    import psutil
    import torch
    from ultralytics import YOLO
    if not torch.cuda.is_available():raise SystemExit("PyTorch CUDA unavailable")
    torch.set_num_threads(3)
    torch.backends.cudnn.benchmark=True
    if args.resume:
        model=YOLO(str(args.resume.resolve()))
        model.train(resume=True,device=0)
    else:
        workers=args.workers if args.workers is not None else min(4,max(0,int(psutil.virtual_memory().available/1024**3-3)//2))
        workers=0 if args.smoke else workers
        print("GPU:",torch.cuda.get_device_name(0),"workers:",workers,"batch:",args.batch,flush=True)
        model=YOLO(str(ROOT/"runs/mixed18/weights/best.pt"))
        model.train(data=str(dest/"data.yaml"),project=str(ROOT/("checks" if args.smoke else "runs")),
                    name="full-smoke" if args.smoke else "full18",device=0,
                    epochs=1 if args.smoke else args.epochs,imgsz=320 if args.smoke else 512,
                    batch=args.batch,workers=workers,amp=True,cache=False,
                    optimizer="AdamW",lr0=.0007,lrf=.04,cos_lr=True,warmup_epochs=2,
                    weight_decay=.0005,freeze=0,patience=10,
                    hsv_h=.01,hsv_s=.3,hsv_v=.25,degrees=5,translate=.06,scale=.2,
                    fliplr=.5,flipud=0,mosaic=.25,close_mosaic=8,
                    mixup=0,copy_paste=0,seed=SEED,deterministic=False,save=True,plots=True)
    weight=model.trainer.best.resolve()
    if not weight.is_file():raise FileNotFoundError(weight)
    print("Checkpoint:",weight,flush=True)
    if not args.smoke:
        subprocess.run([str(APP_PY),str(ROOT/"evaluate_mixed.py"),"--weights",str(weight),
                        "--out",str(weight.parent.parent/"test")],check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage",choices=["all","prepare","train"],default="all")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--train-images",type=int,default=10000)
    mode.add_argument("--all-targets",action="store_true",help="Use every eligible COCO train image for the 18 target classes")
    p.add_argument("--val-images",type=int,default=600)
    p.add_argument("--epochs",type=int,default=50)
    p.add_argument("--batch",type=int,default=8)
    p.add_argument("--workers",type=int)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--resume",type=Path)
    a=p.parse_args()
    if a.all_targets and a.smoke:p.error("--smoke and --all-targets are exclusive")
    if a.smoke:a.train_images,a.val_images=36,18
    if min(a.train_images,a.val_images,a.epochs,a.batch)<1 or (a.workers is not None and a.workers<0):p.error("Invalid counts")
    amount = "all-targets" if a.all_targets else a.train_images
    dest=ROOT/"prepared"/f"full18-{amount}-{a.val_images}-v1"
    if a.stage=="prepare":prepare(a,dest);return
    if a.stage=="train":train(a,dest);return
    forwarded=sys.argv[1:]
    cuda=Path(os.environ.get("TIMQUANHEM_CUDA_PYTHON",str(DEFAULT_CUDA)))
    if not cuda.is_file():p.error("Set TIMQUANHEM_CUDA_PYTHON to your CUDA python.exe")
    if not a.resume:
        subprocess.run([str(APP_PY),__file__,*forwarded,"--stage","prepare"],check=True)
    subprocess.run([str(cuda),__file__,*forwarded,"--stage","train"],check=True)

if __name__=="__main__":main()
