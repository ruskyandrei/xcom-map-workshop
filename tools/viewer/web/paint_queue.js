// Keep accepting pointer input during a mesh check. Only one operation is prepared at a
// time. Each one reads the previous accepted result and becomes an independent undo step.
// Start work off the pointer event. A rejected operation cannot discard a later one.
export function paintQueue(run, notify, report) {
  const waiting = [], readers = [];
  let running = null, save = null, failed = false;
  // File menu, Build and test commands need the whole stroke before taking a snapshot.
  // A failed check or cancellation must not start a build with the previous geometry.
  function wait() {
    return size() ? new Promise(resolve => readers.push(resolve)) : null;
  }
  function settle(ok) {
    for (const resolve of readers.splice(0)) resolve(ok);
    failed = false;
  }
  function advance() {
    if (running) return;
    if (!waiting.length) {
      const finish = !failed && save;
      settle(!failed);
      save = null;
      notify(0);
      if (finish) finish();
      return;
    }
    const job = running = waiting.shift();
    setTimeout(async () => {
      const valid = () => running === job;
      if (!valid()) return;
      try { await run(job, valid); }
      catch (e) { if (valid()) { failed = true; report(e); } }
      finally {
        if (valid()) { running = null; advance(); }
      }
    }, 0);
  }
  function cancel(all = true) {
    settle(false);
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
  return { push, cancel, wait, size, onSaved: fn => { save = fn; } };
}
