from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "dataset"
WEIGHTS = ROOT / "models" / "yolo26n-seg.pt"
WORDS = {
    "cup": "cái cốc", "bowl": "cái bát", "bottle": "cái chai", "spoon": "cái thìa",
    "fork": "cái nĩa", "book": "quyển sách", "chair": "cái ghế", "toothbrush": "bàn chải đánh răng",
    "apple": "quả táo", "banana": "quả chuối", "orange": "quả cam", "dog": "con chó",
    "cat": "con mèo", "bird": "con chim", "horse": "con ngựa", "sheep": "con cừu",
    "cow": "con bò", "elephant": "con voi",
}

