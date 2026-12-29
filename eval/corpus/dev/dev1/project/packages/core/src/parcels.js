/** A new list, heaviest first. Parcels without a weight go last. */
export function sortByWeight(parcels) {
  // `== null` is deliberate: it matches both null and undefined.
  const weight = (p) => (p.grams == null ? -1 : p.grams);
  return [...parcels].sort((a, b) => weight(b) - weight(a));
}
