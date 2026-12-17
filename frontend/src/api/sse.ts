export class InterruptedStream extends Error {}

export interface ServerEvent {
  event: string;
  data: unknown;
}

/** Separa los eventos completos y devuelve lo que aún está a medias. */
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

/** Falla si la respuesta termina sin un evento `done` o `error`. */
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
