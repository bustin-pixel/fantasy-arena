// Which Home prop the pointer (or keyboard focus) is on. The invisible tap
// targets live in HomeScreen and the art in AppShell's hall, so this tiny
// store is how a hovered or pressed button lights up its piece of art.

import { useSyncExternalStore } from "react";
import type { HotKey } from "./layout";

let hot: HotKey | null = null;
const listeners = new Set<() => void>();

export function setGatehouseHot(next: HotKey | null): void {
  if (hot === next) return;
  hot = next;
  listeners.forEach((l) => l());
}

function subscribe(l: () => void) {
  listeners.add(l);
  return () => {
    listeners.delete(l);
  };
}

export function useGatehouseHot(): HotKey | null {
  return useSyncExternalStore(
    subscribe,
    () => hot,
    () => null
  );
}
