/** Serializes board reads and coalesces queued requests, owned by design/TECHNICAL.md section 5. */
export function makeRefreshQueue(read: (id: string) => Promise<void>) {
  type Waiter = { resolve: () => void; reject: (reason: unknown) => void };
  type Task = { id: string; waiters: Waiter[] };
  let active = false;
  let queued: Task | null = null;
  let disposed = false;
  const perform = async (task: Task): Promise<void> => {
    try { await read(task.id); task.waiters.forEach(waiter => waiter.resolve()); }
    catch (reason) { task.waiters.forEach(waiter => waiter.reject(reason)); }
    finally {
      const next = queued; queued = null;
      if (next && !disposed) void perform(next);
      else { active = false; next?.waiters.forEach(waiter => waiter.resolve()); }
    }
  };
  return {
    refresh: (id: string): Promise<void> => new Promise((resolve, reject) => {
      if (!id || disposed) { resolve(); return; }
      const waiter = { resolve, reject };
      if (active) {
        if (queued) { queued.id = id; queued.waiters.push(waiter); }
        else queued = { id, waiters: [waiter] };
      } else { active = true; void perform({ id, waiters: [waiter] }); }
    }),
    dispose: () => { disposed = true; const next = queued; queued = null; next?.waiters.forEach(waiter => waiter.resolve()); },
  };
}
