import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";

/** Write one text file per name. */
export async function saveLabels(dir, names) {
  if (new Set(names).size !== names.length) throw new RangeError("names must be unique");
  await mkdir(dir, { recursive: true });
  names.forEach(async (name) => {
    await writeFile(join(dir, `${name}.txt`), `TO: ${name}\n`);
  });
  return names.length;
}
