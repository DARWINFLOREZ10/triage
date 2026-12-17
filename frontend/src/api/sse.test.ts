import { describe, expect, it } from "vitest";

import { InterruptedStream, parseEvents, readEvents } from "./sse";

describe("parseEvents", () => {
  it("returns the complete events and keeps the rest", () => {
    const { events, rest } = parseEvents('event: token\ndata: {"text":"Hello"}\n\nevent: do');

    expect(events).toEqual([{ event: "token", data: { text: "Hello" } }]);
    expect(rest).toBe("event: do");
  });

  it("joins an event that arrives in two parts", () => {
    const first = parseEvents('event: token\ndata: {"te');
    const second = parseEvents(first.rest + 'xt":"a"}\n\n');

    expect(first.events).toEqual([]);
    expect(second.events).toEqual([{ event: "token", data: { text: "a" } }]);
  });
});

describe("readEvents", () => {
  const read = (body: string) => readEvents(new Response(body), () => {});

  it("fails if the response is cut off halfway", async () => {
    await expect(read('event: token\ndata: {"text":"He"}\n\n')).rejects.toThrow(InterruptedStream);
  });

  it("ends cleanly when the final event arrives", async () => {
    await expect(read("event: done\ndata: {}\n\n")).resolves.toBeUndefined();
  });
});
