// Keep accepting pointer input during a mesh check. Only one operation is prepared at a
// time. Each one reads the previous accepted result and becomes an independent undo step.
// Start work off the pointer event. A rejected operation cannot discard a later one.
export function paintQueue(run, notify, report) {
  const waiting = [];
  let running = null, save = null;
  function advance() {
    if (running) return;
    if (!waiting.length) {
      const finish = save;
      save = null;
      notify(0);
      finish?.();
      return;
    }
    const job = running = waiting.shift();
    setTimeout(async () => {
      const valid = () => running === job;
      if (!valid()) return;
      try { await run(job, valid); }
      catch (e) { if (valid()) report(e); }
      finally {
        if (valid()) { running = null; advance(); }
      }
    }, 0);
  }
  function cancel(all = true) {
    save = null;
    if (!all && waiting.length) waiting.pop();
    else { waiting.length = 0; running = null; }
    notify(size());
  }
  const size = () => waiting.length + Number(Boolean(running));
  function push(job) {
    waiting.push(job);
    notify(size());
    advance();
  }
  return { push, cancel, size, onSaved: fn => { save = fn; } };
}
