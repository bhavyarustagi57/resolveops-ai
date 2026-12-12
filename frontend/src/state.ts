import type { RunEvent } from "./types";

export function appendEvent(events: RunEvent[], next: RunEvent): RunEvent[] {
  if (events.some((item) => item.sequence === next.sequence)) return events;
  return [...events, next].sort(
    (left, right) => left.sequence - right.sequence,
  );
}
