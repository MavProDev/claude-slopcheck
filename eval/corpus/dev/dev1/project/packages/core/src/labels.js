import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";

function render(label) {
  return `TO: ${label.name}\nFEE: ${label.feeCents}\n`;
}

/** Write one text file per label. */
export async function saveLabels(dir, labels) {
  await mkdir(dir, { recursive: true });
  labels.forEach(async (label) => {
    await writeFile(join(dir, `${label.name}.txt`), render(label));
  });
  return labels.length;
}
