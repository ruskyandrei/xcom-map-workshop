// Material and saved-look cards share one prepared picture per key. Each card owns its
// display canvas. The cache holds only weak references to cards awaiting a draw.
export function createSamplePictures({ width, height, prepare }) {
  const pictures = new Map(), waiting = new Set();
  const canvas = () => Object.assign(document.createElement('canvas'), { width, height });

  function copy(entry, target) {
    if (entry.available) target.getContext('2d').drawImage(entry.canvas, 0, 0);
    target.dataset.drawn = entry.canvas.dataset.drawn ?? '';
  }
  function publish(entry) {
    entry.available = true;
    for (const ref of entry.targets) {
      const target = ref.deref();
      if (target?.isConnected) copy(entry, target);
      else entry.targets.delete(ref);
    }
  }
  function picture(key, row, side, sample) {
    let entry = pictures.get(key);
    if (!entry) {
      entry = { key, row, side, canvas: canvas(), targets: new Set(), asked: false, job: null,
                image: null, available: false };
      pictures.set(key, entry);
      waiting.add(entry);
      if (sample) {
        const image = entry.image = new Image();
        image.onload = () => {
          if (entry.image !== image) return;
          entry.image = null;
          entry.canvas.getContext('2d').drawImage(image, 0, 0, width, height);
          publish(entry);
          if (!waiting.has(entry)) entry.targets.clear();
        };
        image.onerror = () => { entry.image = null; if (!waiting.has(entry)) entry.targets.clear(); };
        image.src = sample;
      }
    }
    const target = canvas();
    copy(entry, target);
    if (waiting.has(entry) || entry.image) entry.targets.add(new WeakRef(target));
    return target;
  }

  function finish(entry, keepSample = false) {
    waiting.delete(entry);
    if (entry.image && !keepSample) {
      entry.image.onload = entry.image.onerror = null;
      entry.image = null;
    }
    if (!entry.image) entry.targets.clear();
    entry.job?.dispose?.();
    entry.job = entry.row = null;
  }
  async function start(entry) {
    entry.asked = true;
    let job;
    try { job = await prepare(entry.row, entry.side); } catch { job = null; }
    if (!waiting.has(entry)) job?.dispose?.();
    else if (!job) finish(entry, true);
    else entry.job = job;
  }
  function drawFrame() {
    const entry = waiting.values().next().value;
    if (!entry) return;
    if (!entry.asked) { void start(entry); return; }
    if (!entry.job) return;
    // Only a small viewport asks us to try the same picture on a later frame.
    try {
      if (!entry.job.paint(entry.canvas)) return;
      entry.canvas.dataset.drawn = '1';
      publish(entry);
    } catch {
      finish(entry, true);
      return;
    }
    finish(entry);
  }
  function changed(id) {
    for (const [key, entry] of pictures) {
      if (id && !key.startsWith(`${id}|`)) continue;
      pictures.delete(key);
      finish(entry);
    }
  }
  return { picture, drawFrame, changed, get busy() { return waiting.size > 0; } };
}
