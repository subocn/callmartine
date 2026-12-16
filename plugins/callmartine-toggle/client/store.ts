/**
 * Callmartine mode shared by every surface in this client bundle (composer
 * control, composer pill, settings screen), so flipping one updates the rest.
 */
type Listener = (enabled: boolean | null) => void;

let enabled: boolean | null = null;
const listeners = new Set<Listener>();

export function getEnabled(): boolean | null {
  return enabled;
}

export function publishEnabled(value: boolean | null): void {
  enabled = value;
  for (const listener of listeners) listener(value);
}

export function subscribeEnabled(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
