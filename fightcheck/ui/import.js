'use strict';
const rules = JSON.parse($('#rules').textContent);
const zone = $('#importer');
const statusLine = $('#scanStatus');
const privacy = 'Files stay on this device. No uploads or installation.';
const folderInput = $('#folderFiles');
const filesInput = $('#looseFiles');
const supportsFolders = 'webkitdirectory' in folderInput;
let current = null;

function ready(message, failed = false) {
  current?.worker?.terminate();
  current = null;
  zone.setAttribute('aria-busy', 'false');
  $('#openFolder').hidden = !supportsFolders;
  $('#openFiles').hidden = false;
  $('#cancelScan').hidden = true;
  $('#forget').hidden = !report;
  statusLine.textContent = message + (failed && report ? ' Previous review still shown.' : '');
  statusLine.classList.toggle('fail', failed);
}

async function collect(items, job) {
  const entries = [];
  let count = 0;
  async function visit(entry, prefix = '', depth = 0) {
    if (current !== job) return;
    if (++count > 12000 || depth > 40) throw Error('Folder tree too large. Select a smaller folder.');
    const path = prefix + entry.name;
    if (entry.isFile) {
      entries.push([path, await new Promise((resolve, reject) => entry.file(resolve, reject))]);
    } else if (entry.isDirectory) {
      // Chromium returns at most 100 entries per batch.
      const reader = entry.createReader();
      while (current === job) {
        const batch = await new Promise((resolve, reject) => reader.readEntries(resolve, reject));
        if (!batch.length) break;
        for (const child of batch) await visit(child, path + '/', depth + 1);
      }
    } else throw Error('Browser could not open this folder. Try Choose folder.');
  }
  for (const item of items) {
    if (!item) throw Error('Cannot read this drop. Try the file picker.');
    if (item instanceof File) entries.push([item.name, item]);
    else await visit(item);
  }
  return entries;
}

async function start(read) {
  if (current) return;
  const job = (current = {});
  zone.setAttribute('aria-busy', 'true');
  $('#openFolder').hidden = $('#openFiles').hidden = true;
  $('#forget').hidden = true;
  $('#cancelScan').hidden = false;
  statusLine.classList.remove('fail');
  statusLine.textContent = 'Reading local file list…';
  try {
    const entries = await read(job);
    if (current !== job) return;
    const url = URL.createObjectURL(new Blob([$('#scanner').textContent], { type: 'text/javascript' }));
    try {
      job.worker = new Worker(url);
    } finally {
      URL.revokeObjectURL(url);
    }
    job.worker.onmessage = ({ data }) => {
      if (current !== job) return;
      if (data.progress) {
        statusLine.textContent = data.progress;
        return;
      }
      if (data.error) {
        ready(data.error, true);
        return;
      }
      showReport(data.report);
      ready(
        'Scan complete · ' +
          entries.length +
          ' local ' +
          (entries.length === 1 ? 'file' : 'files') +
          ' · No uploads',
      );
    };
    job.worker.onerror = () => {
      if (current === job)
        ready('Local scanner could not run. Open the downloaded HTML in a modern browser.', true);
    };
    job.worker.postMessage({ entries, rules });
  } catch (error) {
    if (current === job) ready(error.message || 'Could not open this folder. Try the file picker.', true);
  }
}
$('#forget').onclick = () => {
  showReport(null);
  ready(privacy);
  $('#openFiles').focus();
};
$('#cancelScan').onclick = () => ready('Scan cancelled. ' + privacy);
$('#openFolder').onclick = () => folderInput.click();
$('#openFiles').onclick = () => filesInput.click();
for (const input of [folderInput, filesInput])
  input.onchange = () => {
    const entries = Array.from(input.files, (f) => [f.webkitRelativePath || f.name, f]);
    input.value = '';
    if (entries.length) start(() => entries);
    else ready('No files found. Choose a folder with a DEF or SFF.', true);
  };
function accepts(event) {
  return event.dataTransfer.types.includes('Files');
}
document.addEventListener('dragover', (event) => {
  if (!accepts(event)) return;
  event.preventDefault();
  if (!event.target.closest('#drop')) zone.classList.add('dragging');
});
document.addEventListener('dragleave', (event) => {
  if (!event.relatedTarget) zone.classList.remove('dragging');
});
document.addEventListener('drop', (event) => {
  zone.classList.remove('dragging');
  if (!accepts(event)) return;
  event.preventDefault();
  if (event.target.closest('#drop') && event.dataTransfer.files[0]?.type === 'image/png') return;
  // Grab handles synchronously, before the browser clears the drop event.
  const items = Array.from(event.dataTransfer.items)
    .filter((i) => i.kind === 'file')
    .map((i) => i.webkitGetAsEntry?.() || i.getAsFile());
  if (!items.length) items.push(...event.dataTransfer.files);
  if ($('#inspector').hidden) location.hash = 'inspect';
  zone.scrollIntoView({ block: 'nearest' });
  start((job) => collect(items, job));
});
ready(privacy);
