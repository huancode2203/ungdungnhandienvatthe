"""Build figures, a portable Vietnamese HTML report and evaluation tables."""
import base64
from collections import Counter
import csv
import html
import json
from pathlib import Path
import shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from ultralytics import YOLO
from prepare_mixed import DEST
from settings import ROOT,WORDS,WEIGHTS

OUT=ROOT/"analysis"/"mixed18"
FIG=OUT/"figures"
LABEL={"base":"COCO gốc","pilot":"Bản thử 2 epoch","tuned":"Mixed18"}
COLORS={"base":"#176d75","pilot":"#84909e","tuned":"#d27724"}
plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,
                     "axes.titleweight":"bold","figure.facecolor":"white","axes.facecolor":"white"})

def save(fig,name):
    fig.tight_layout();fig.savefig(FIG/(name+".png"),dpi=150,bbox_inches="tight");plt.close(fig)

def pipeline():
    fig,ax=plt.subplots(figsize=(11,3.3));ax.axis("off")
    stages=[("01","COCO + Oxford","Lọc 18 lớp\nKiểm tra mặt nạ"),("02","Tách dữ liệu","Train · validation · test\nKiểm tra ảnh trùng"),
            ("03","Huấn luyện","Augmentation khi train\nYOLO26n-seg"),("04","Chọn trọng số","Dùng validation\nLưu best.pt"),
            ("05","Đánh giá","COCOeval trên test\nChấm điểm chạm mô phỏng")]
    ax.set_xlim(0,5);ax.set_ylim(0,1)
    for i,(n,title,desc) in enumerate(stages):
        x=i+.5;ax.text(x,.79,n,ha="center",fontsize=13,color="#28727a")
        ax.text(x,.57,title,ha="center",fontsize=12,fontweight="bold")
        ax.text(x,.31,desc,ha="center",va="center",fontsize=9)
        if i<4:ax.annotate("",xy=(i+1.14,.76),xytext=(i+.87,.76),arrowprops=dict(arrowstyle="->",color="#838c8c"))
    save(fig,"01-pipeline")

def main():
    FIG.mkdir(parents=True,exist_ok=True)
    reports={k:json.loads((OUT/k/"evaluation.json").read_text()) for k in LABEL}
    manifest=list(csv.DictReader((DEST/"manifest.csv").open(encoding="utf8")))
    n=Counter((r["split"],r["source"]) for r in manifest)
    with (ROOT/"runs/mixed18/results.csv").open() as f:history=list(csv.DictReader(f))
    epochs=[int(r["epoch"]) for r in history]
    pipeline()
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for col,title in [("train/seg_loss","Train"),("val/seg_loss","Validation")]:
        axes[0].plot(epochs,[float(row[col]) for row in history],label=title)
    for col,title in [("metrics/mAP50(M)","AP50"),("metrics/mAP50-95(M)","AP50–95")]:
        axes[1].plot(epochs,[float(row[col]) for row in history],label=title)
    for ax,title in zip(axes,["Hàm mất mát phân đoạn","Độ chính xác mặt nạ trên validation"]):
        ax.set_title(title);ax.set_xlabel("Epoch");ax.legend();ax.grid(alpha=.18)
    save(fig,"02-training")
    fig,axes=plt.subplots(1,2,figsize=(11,4.6))
    x=np.arange(3);groups=["overall","COCO","Oxford"]
    for j,k in enumerate(LABEL):
        v=[reports[k][g]["segm"]["AP"] for g in groups]
        axes[0].bar(x+(j-1)*.24,v,.23,color=COLORS[k],label=LABEL[k])
        curve=reports[k]["overall"]["segm"]["pr50"]
        axes[1].plot([float(t) for t in curve],list(curve.values()),label=LABEL[k],color=COLORS[k])
    axes[0].set_xticks(x,["Chung","COCO","Oxford (chó/mèo)"]);axes[0].set_ylabel("Mask AP50–95")
    axes[0].set_title("Chất lượng theo nguồn");axes[1].set_title("Precision–recall của mặt nạ tại IoU 0,50")
    axes[1].set_xlabel("Recall");axes[1].set_ylabel("Precision")
    for ax in axes:ax.legend(fontsize=8);ax.grid(axis="y",alpha=.18);ax.set_ylim(0,1.02)
    save(fig,"03-test")
    fig,ax=plt.subplots(figsize=(9,7))
    names=list(WORDS)
    y=np.arange(len(names))
    for j,k in enumerate(["base","tuned"]):
        ax.barh(y+(j-.5)*.35,[reports[k]["overall"]["segm"]["classes"][c] for c in names],
                .34,label=LABEL[k],color=COLORS[k])
    ax.set_yticks(y,[WORDS[c] for c in names]);ax.invert_yaxis();ax.set_xlabel("Mask AP50–95");ax.legend()
    ax.set_title("Kết quả theo từng lớp trên tập test");save(fig,"04-classes")
    fig,ax=plt.subplots(figsize=(9,4))
    per=Counter()
    for row in manifest:
        for line in (DEST/"labels"/row["split"]/(Path(row["filename"]).stem+".txt")).read_text().splitlines():
            per[row["split"],int(line.split()[0])]+=1
    bot=np.zeros(len(names))
    for split,color in zip(("train","val","test"),("#176d75","#a0c5af","#e2a14c")):
        count=np.array([per[split,i] for i in range(len(names))]);ax.bar(names,count,bottom=bot,label=split,color=color);bot+=count
    ax.tick_params(axis="x",rotation=50);ax.legend();ax.set_ylabel("Số mặt nạ");ax.set_title("Phân bố nhãn trong bộ đa nguồn");save(fig,"05-data")
    test=[r for r in manifest if r["split"]=="test"]
    scenes=[next(r for r in test if r["source"]=="COCO"),
            next(r for r in test if r["source"]=="Oxford-IIIT Pet")]
    fig,axes=plt.subplots(2,3,figsize=(10,6.7))
    for i,row in enumerate(scenes):
        path=DEST/"images/test"/row["filename"]
        axes[i,0].imshow(Image.open(path));axes[i,0].set_title(row["source"]+" · ảnh gốc")
        for j,(name,weights) in enumerate([("base",WEIGHTS),("tuned",ROOT/"runs/mixed18/weights/best.pt")],1):
            m=YOLO(str(weights))
            result=m.predict(str(path),imgsz=640,classes=[c for c,nm in m.names.items() if nm in WORDS],
                             conf=.25,device="cpu",verbose=False)[0]
            axes[i,j].imshow(result.plot(line_width=1,font_size=8)[:,:,::-1]);axes[i,j].set_title(LABEL[name])
    for ax in axes.ravel():ax.axis("off")
    save(fig,"06-examples")
    with (OUT/"test-scores.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f);w.writerow(["model","source","metric","AP50-95","AP50"])
        for k,rep in reports.items():
            for g in groups:
                for metric in ("bbox","segm"):
                    v=rep[g][metric];w.writerow([k,g,metric,v["AP"],v["AP50"]])
    def pic(name):
        return '<img src="data:image/png;base64,'+base64.b64encode((FIG/(name+".png")).read_bytes()).decode()+'">'
    def table(head,rows):
        return '<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in r)+'</tr>' for r in rows)+'</tbody></table>'
    rows=[]
    for k,r in reports.items():
        proxy=r["app_proxy"];tap=proxy["tap"];cov=proxy["coverage"];q=proxy["quality"]
        rows.append([LABEL[k],f'{r["overall"]["segm"]["AP"]:.3f}',f'{r["overall"]["segm"]["AP50"]:.3f}',f'{r["overall"]["bbox"]["AP"]:.3f}',
                     f'{tap["correct"]}/{tap["total"]}',f'{cov["playable"]}/{cov["images"]}',f'{q["present"]}/{q["suggested"]}'])
    best=max(LABEL,key=lambda k:reports[k]["overall"]["segm"]["AP"])
    conclusion=f'{LABEL[best]} đạt mask AP50–95 cao nhất trong ba mô hình trên bộ test này ({reports[best]["overall"]["segm"]["AP"]:.3f}).'
    doc='''<!doctype html><html lang="vi"><meta charset="utf-8"><title>Đánh giá Mixed18 · Tìm quanh em</title>
<style>body{max-width:1000px;margin:40px auto;padding:0 20px;color:#1d353d;font:16px/1.6 system-ui,sans-serif}h1,h2{color:#155462;line-height:1.2}h1{font-size:36px}h2{margin-top:36px}table{display:block;overflow:auto;border-collapse:collapse}td,th{padding:8px 12px;text-align:left;border-bottom:1px solid #cfd9d9}th{background:#edf4f3}img{display:block;width:100%;margin:15px 0}small{color:#567}a{color:#195e74}</style>
<h1>Đánh giá mô hình phân đoạn 18 lớp</h1><p>Tìm quanh em · COCO 2017 và Oxford-IIIT Pet</p>'''
    doc+='<p><strong>'+conclusion+'</strong></p>'+table(["Mô hình","Mask AP50–95","Mask AP50","Box AP50–95","Điểm đúng","Cảnh có vật để hỏi","Tên đề xuất có trong nhãn"],rows)
    doc+='<p>AP tính theo COCOeval với điểm dự đoán tối thiểu 0,001, tối đa 100 vật/ảnh; so khớp tên giữa đầu ra 80 và 18 lớp. Ảnh được suy luận ở kích thước 640. Kết quả Oxford chỉ xét chó và mèo vì bộ này chỉ chú thích thú cưng. Các ảnh COCO test lấy từ val2017, các ảnh Oxford test lấy từ danh sách test gốc. Cả ba mô hình đều bắt nguồn từ trọng số đã học COCO.</p>'
    doc+='<p>Ba cột cuối là phép kiểm tra mô phỏng với ngưỡng điểm 0,25 và diện tích tối thiểu 0,4% như ứng dụng. Chọn một điểm sâu trong vùng nhãn của mỗi vật đủ lớn, loại phần giao với lớp khác. Điểm được tính đúng khi chỉ một loại vật dự đoán phủ điểm và tên khớp nhãn. Cảnh có vật để hỏi nghĩa là còn ít nhất một ứng viên. Tên đề xuất được đối chiếu ở cấp ảnh, có thể bị ảnh hưởng bởi vật thiếu nhãn. Chưa đo thao tác của trẻ hoặc kết quả học tập.</p>'
    doc+='<h2>Dữ liệu và quy trình</h2>'+table(["Tập","Ảnh COCO","Ảnh Oxford","Tổng"],[[s,n[s,"COCO"],n[s,"Oxford-IIIT Pet"],n[s,"COCO"]+n[s,"Oxford-IIIT Pet"]] for s in ("train","val","test")])+pic("01-pipeline")+pic("05-data")
    doc+='<p>Chọn ảnh COCO theo vòng qua các lớp. Ảnh Oxford được lấy mẫu qua các giống, gộp thành chó/mèo, cắt quanh vùng thú cưng có thêm lề để hạn chế vật nền thiếu nhãn. Chỉ dùng tiền cảnh chắc chắn (giá trị 1 của trimap), bỏ vùng biên chưa chắc chắn. Loại một ảnh huấn luyện có nhãn không hợp lệ. Manifest giữ ID nguồn, kiểm tra mã SHA-256 của ảnh đã chuẩn bị giữa ba tập. Phép kiểm tra này phát hiện bản trùng byte; ảnh gần trùng có thể vẫn tồn tại.</p>'
    doc+='<h2>Huấn luyện và tăng cường dữ liệu</h2><p>YOLO26n-seg, AdamW, kích thước 448, batch 8, cố định 8 tầng đầu, seed 741, chọn best.pt bằng validation. Biến đổi trực tuyến chỉ áp dụng cho train: lật ngang 50%, xoay tối đa 6°, tịnh tiến 8%, thay đổi tỉ lệ ±22%, thay đổi HSV, mosaic xác suất 25% và tắt mosaic trong 4 epoch cuối. Số ảnh vật lý không tăng sau mỗi epoch. Kiểm tra args.yaml để xem toàn bộ tham số.</p>'+pic("02-training")
    doc+='<h2>Đánh giá trên test</h2>'+pic("03-test")+pic("04-classes")+'<p>AP chung trung bình qua các lớp và các ngưỡng IoU; AP Oxford chỉ trung bình trên hai lớp. Số ảnh và số vật của từng lớp khác nhau. Bộ test có chủ đích lấy nhiều lớp, chưa đại diện cho tần suất xuất hiện tại gia đình Việt Nam.</p>'
    doc+='<h2>Ví dụ dự đoán</h2>'+pic("06-examples")+'<p>Hiển thị ảnh đầu tiên trong manifest test của mỗi nguồn, dùng cùng ngưỡng 0,25 cho hai mô hình. Đây là minh họa định tính trên hai cảnh.</p>'
    doc+='<p>Nguồn: <a href="https://cocodataset.org/">COCO</a> · <a href="https://www.robots.ox.ac.uk/~vgg/data/pets/">Oxford-IIIT Pet</a> · <a href="https://docs.ultralytics.com/models/yolo26/">Ultralytics YOLO26</a>.</p></html>'
    (OUT/"bao-cao.html").write_text(doc,encoding="utf8")
    print(conclusion,rows)
if __name__=="__main__":main()

