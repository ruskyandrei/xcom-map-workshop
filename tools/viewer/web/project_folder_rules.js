// A folder tick works on all matching items. Only visible rows count towards Select all shown and Shift+click.
export const folderLabel = folder => folder || 'Projects (root)';
export const inFolder = (project, folder) => (project.folder ?? '') === folder;
export function replacement(projects, folder, name, chosen) {
  const same = p => p && !p.error && inFolder(p, folder) && (p.name ?? '').trim().toLocaleLowerCase() === name.trim().toLocaleLowerCase();
  return same(chosen) ? chosen : projects.find(same) ?? null;
}

export function sections(folders, rows, folded, { search = false, filtered = false } = {}) {
  if (!folders.length || search) return [{ rows }];
  const byFolder = new Map([...folders, ''].map(f => [f, []]));
  for (const p of rows) byFolder.get(p.folder ?? '')?.push(p);
  return [...byFolder].filter(([folder, items]) => items.length || (!filtered && folder))
    .map(([folder, items]) => ({ folder, items, rows: folded.has(folder) ? [] : items }));
}
