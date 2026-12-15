export function reduceOnlyTarget(quantity, target) {
  if (!Number.isFinite(quantity) || !Number.isFinite(target)) throw Error('invalid position quantity');
  if (quantity * target <= 0) return 0;
  return Math.sign(quantity) * Math.min(Math.abs(quantity), Math.abs(target));
}
