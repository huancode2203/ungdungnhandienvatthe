"""Train the 18-class segmentation model with online train-only augmentation."""
import argparse
import torch
from ultralytics import YOLO
from settings import ROOT, WEIGHTS
from prepare_mixed import DEST

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--epochs",type=int,default=16)
    p.add_argument("--batch",type=int,default=8)
    p.add_argument("--imgsz",type=int,default=448)
    p.add_argument("--device",default="0" if torch.cuda.is_available() else "cpu")
    args=p.parse_args()
    torch.set_num_threads(4)
    import yaml
    config_file=DEST/"data.yaml"
    config=yaml.safe_load(config_file.read_text(encoding="utf8"))
    if config["path"]!=DEST.as_posix():
        config["path"]=DEST.as_posix()
        config_file.write_text(yaml.safe_dump(config,sort_keys=False),encoding="utf8")
    model=YOLO(str(WEIGHTS))
    model.train(data=str(DEST/"data.yaml"),epochs=args.epochs,batch=args.batch,imgsz=args.imgsz,
                device=args.device,amp=False,workers=0,optimizer="AdamW",lr0=.0015,lrf=.08,
                warmup_epochs=1,cos_lr=True,freeze=8,seed=741,deterministic=True,
                degrees=6,translate=.08,scale=.22,fliplr=.5,flipud=0,hsv_h=.01,hsv_s=.35,hsv_v=.28,
                mosaic=.25,close_mosaic=4,mixup=0,copy_paste=0,plots=False,
                project=str(ROOT/"runs"),name="mixed18",save=True,patience=6)
    print("CHECKPOINT",model.trainer.best)
if __name__=="__main__":main()

