const picker = $("file");
const grid = $("upload-grid");
const uploadStatus = $("upload-status");
let photoStore;
let photos = [];
let previewUrls = [];

function openPhotoStore() {
  if (!photoStore) {
    photoStore = new Promise((resolve, reject) => {
      const request = indexedDB.open("tim-quanh-em.photos", 1);
      request.onupgradeneeded = () => request.result.createObjectStore("photos", {keyPath: "id", autoIncrement: true});
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    }).catch(error => { photoStore = null; throw error; });
  }
  return photoStore;
}

async function photoTransaction(method, value) {
  const db = await openPhotoStore();
  return new Promise((resolve, reject) => {
    const tx = db.transaction("photos", method === "getAll" ? "readonly" : "readwrite");
    const store = tx.objectStore("photos");
    const request = method === "getAll" ? store.getAll() : store[method](value);
    tx.oncomplete = () => resolve(request.result);
    tx.onabort = () => reject(tx.error);
  });
}

function playPhoto(photo) {
  restartOnClose = false;
  resetRound();
  uploadedPlaylist = photos.slice();
  uploadedIndex = uploadedPlaylist.indexOf(photo) - 1;
  nextScene();
}

async function renderPhotos() {
  photos = (await photoTransaction("getAll")).reverse();
  previewUrls.forEach(url => URL.revokeObjectURL(url));
  previewUrls = [];
  grid.replaceChildren();
  for (const photo of photos) {
    const card = document.createElement("div");
    const play = document.createElement("button");
    const img = document.createElement("img");
    const label = document.createElement("span");
    img.src = URL.createObjectURL(photo.file);
    previewUrls.push(img.src);
    img.alt = "";
    img.loading = "lazy";
    label.textContent = photo.name;
    play.append(img, label);
    play.setAttribute("aria-label", "Chơi với ảnh " + photo.name);
    play.onclick = () => playPhoto(photo);
    const remove = document.createElement("button");
    remove.textContent = "Xóa";
    remove.setAttribute("aria-label", "Xóa ảnh " + photo.name);
    remove.onclick = async () => {
      if (!confirm("Xóa ảnh “" + photo.name + "” khỏi thư viện?")) return;
      try {
        await photoTransaction("delete", photo.id);
        await renderPhotos();
        uploadStatus.textContent = "Đã xóa ảnh.";
      } catch { uploadStatus.textContent = "Chưa xóa được ảnh. Hãy thử lại."; }
    };
    card.append(play, remove);
    grid.append(card);
  }
}

renderPhotos().catch(() => {
  uploadStatus.textContent = "Không mở được ảnh đã lưu trong trình duyệt này.";
});
$("choose-photos").onclick = () => picker.click();
picker.onchange = () => {
  const files = Array.from(picker.files);
  picker.value = "";
  addPhotos(files);
};
document.addEventListener("paste", event => {
  if ($("lobby").hidden || document.querySelector("dialog[open]") ||
      event.target.closest?.('input, textarea, [contenteditable="true"]')) return;
  const files = Array.from(event.clipboardData?.files || []).filter(file => file.type.startsWith("image/"));
  if (files.length) {
    event.preventDefault();
    addPhotos(files);
  }
});

async function addPhotos(files) {
  if (!files.length) return;
  $("choose-photos").disabled = true;
  const errors = [];
  let saved = 0;
  for (const [index, file] of files.entries()) {
    uploadStatus.textContent = "Đang thêm ảnh " + (index + 1) + "/" + files.length + "…";
    try {
      if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) throw Error("định dạng chưa hỗ trợ");
      if (file.size + 1024 >= 12 * 1024 * 1024) throw Error("ảnh cần nhỏ hơn 12 MB");
      const url = URL.createObjectURL(file);
      try {
        let img;
        try { img = await imageFrom(url); } catch { throw Error("không đọc được ảnh"); }
        if (img.naturalWidth * img.naturalHeight > 32000000) throw Error("ảnh vượt 32 megapixel");
      } finally { URL.revokeObjectURL(url); }
      await photoTransaction("add", {name: file.name, file});
      saved++;
    } catch (error) {
      errors.push(file.name + " (" + (error.name === "QuotaExceededError" ? "bộ nhớ đã đầy" : error.message || "không lưu được") + ")");
    }
  }
  try {
    await renderPhotos();
    uploadStatus.textContent = "Đã thêm " + saved + "/" + files.length + " ảnh." + (errors.length ? " Bỏ qua: " + errors.join(", ") : " Chạm vào một ảnh để chơi.");
  } catch { uploadStatus.textContent = "Không mở được thư viện ảnh trong trình duyệt này."; }
  finally { $("choose-photos").disabled = false; }
}
