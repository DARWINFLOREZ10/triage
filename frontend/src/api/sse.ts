export class InterruptedStream extends Error {}

export interface ServerEvent {
  event: string;
  data: unknown;
}

/** Splits off the complete events and returns what is still unfinished. */
export function parseEvents(buffer: string): { events: ServerEvent[]; rest: string } {
  const blocks = buffer.split("\n\n");
  const rest = blocks.pop() ?? "";
  const events = blocks.flatMap((block) => {
    const event = /^event: (.+)$/m.exec(block)?.[1];
    const data = /^data: (.+)$/m.exec(block)?.[1];
    return event && data ? [{ event, data: JSON.parse(data) as unknown }] : [];
  });
  return { events, rest };
}

/** Throws if the response ends without a `done` or `error` event. */
export async function readEvents(response: Response, onEvent: (event: ServerEvent) => void) {
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  let finished = false;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    const parsed = parseEvents(buffer + value);
    buffer = parsed.rest;
    for (const event of parsed.events) {
      finished ||= event.event === "done" || event.event === "error";
      onEvent(event);
    }
  }
  if (!finished) throw new InterruptedStream();
}
