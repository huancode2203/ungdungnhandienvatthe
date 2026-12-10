import argparse
from pathlib import Path
import yaml
import tempfile
import torch
from ultralytics import YOLO
from settings import ROOT, WEIGHTS

def main():
    p=argparse.ArgumentParser(description="Fine-tune YOLO26 instance segmentation on the prepared COCO subset.")
    p.add_argument("--data",type=Path,default=ROOT/"prepared/coco18-72-36-42/data.yaml")
    p.add_argument("--epochs",type=int,default=2)
    p.add_argument("--imgsz",type=int,default=320)
    p.add_argument("--batch",type=int,default=4)
    p.add_argument("--device",default="0" if torch.cuda.is_available() else "cpu")
    a=p.parse_args()
    if not a.data.is_file():
        p.error("Run prepare.py first, or specify --data")
    torch.set_num_threads(4)
    model=YOLO(str(WEIGHTS))
    with tempfile.TemporaryDirectory() as tmp:
        config_file = a.data.resolve()
        if (config_file.parent / "images" / "train").is_dir():
            config = yaml.safe_load(config_file.read_text(encoding="utf-8-sig"))
            config["path"] = config_file.parent.as_posix()
            config_file = Path(tmp) / "data.yaml"
            config_file.write_text(yaml.safe_dump(config,sort_keys=False),encoding="utf8")
        model.train(data=str(config_file),epochs=a.epochs,imgsz=a.imgsz,batch=a.batch,device=a.device,
                    project=str(ROOT/"runs"),name="coco18",workers=0,amp=a.device!="cpu",plots=False,
                    seed=42,save=True,optimizer="AdamW",lr0=0.0005,mosaic=0.0)
    print("Checkpoint:",model.trainer.best)
if __name__=="__main__":
    main()

