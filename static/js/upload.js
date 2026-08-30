// ── Tab switching ──────────────────────────────────────────────────────────
function switchTab(tab) {
  document.getElementById('panel-upload').style.display = tab === 'upload' ? 'block' : 'none';
  document.getElementById('panel-url').style.display    = tab === 'url'    ? 'block' : 'none';
  document.getElementById('tab-upload').classList.toggle('active', tab === 'upload');
  document.getElementById('tab-url').classList.toggle('active',    tab === 'url');
}

// Auto-open URL tab if there was a URL error on page load
if (document.getElementById('panel-url').querySelector('.url-error-box') ||
    document.getElementById('image_url').value) {
  switchTab('url');
}

// ── URL input enable/disable submit ───────────────────────────────────────
function onUrlInput(el) {
  const btn = document.getElementById('submit-url-btn');
  btn.disabled = el.value.trim().length < 10;
}
// Init on load in case value is pre-filled
onUrlInput(document.getElementById('image_url'));

// ── URL form spinner ──────────────────────────────────────────────────────
document.getElementById('url-form').addEventListener('submit', function() {
  const btn = document.getElementById('submit-url-btn');
  btn.querySelector('.btn-text').style.display = 'none';
  btn.querySelector('.btn-spinner').style.display = 'flex';
  btn.disabled = true;
});

// ── Upload drag-and-drop ───────────────────────────────────────────────────
const dropZone   = document.getElementById('drop-zone');
const fileInput  = document.getElementById('file-input');
const previewBox = document.getElementById('preview-box');
const dropInner  = dropZone.querySelector('.drop-inner');
const previewImg = document.getElementById('preview-img');
const previewName= document.getElementById('preview-name');
const submitBtn  = document.getElementById('submit-upload-btn');
const uploadForm = document.getElementById('upload-form');

['dragenter','dragover'].forEach(evt =>
  dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.add('dragover'); })
);
['dragleave','drop'].forEach(evt =>
  dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.remove('dragover'); })
);
dropZone.addEventListener('drop', e => {
  const file = e.dataTransfer.files[0];
  if (file) setFile(file);
});
dropZone.addEventListener('click', e => {
  if (e.target.classList.contains('remove-btn') || e.target.closest('.remove-btn')) return;
  fileInput.click();
});
fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) setFile(fileInput.files[0]);
});

function setFile(file) {
  const allowed = ['image/jpeg','image/png','image/webp','image/bmp','image/tiff'];
  if (!allowed.includes(file.type)) {
    alert('Unsupported file type. Please upload a JPG, PNG, WebP, BMP, or TIFF image.');
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    alert('File too large. Maximum size is 10 MB.');
    return;
  }
  const dt = new DataTransfer();
  dt.items.add(file);
  fileInput.files = dt.files;
  const reader = new FileReader();
  reader.onload = e => {
    previewImg.src = e.target.result;
    previewName.textContent = file.name;
    dropInner.style.display = 'none';
    previewBox.style.display = 'flex';
    submitBtn.disabled = false;
  };
  reader.readAsDataURL(file);
}

function removeFile() {
  fileInput.value = '';
  previewImg.src = '';
  previewBox.style.display = 'none';
  dropInner.style.display = 'block';
  submitBtn.disabled = true;
}

uploadForm.addEventListener('submit', () => {
  submitBtn.querySelector('.btn-text').style.display = 'none';
  submitBtn.querySelector('.btn-spinner').style.display = 'flex';
  submitBtn.disabled = true;
});
