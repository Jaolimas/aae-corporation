/** Quantas fotos de material ainda faltam chegar. */
export const loading = { left: 0, total: 0, run: 0, listeners: new Set<() => void>() };
export const tick = (d: number) => { loading.left += d; if (d > 0) loading.total += d; loading.listeners.forEach((f) => f()); };
