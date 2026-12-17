import { describe, expect, it } from "vitest";

import { parseEvents } from "./sse";

describe("parseEvents", () => {
  it("devuelve los eventos completos y guarda el resto", () => {
    const { events, rest } = parseEvents('event: token\ndata: {"text":"Hola"}\n\nevent: do');

    expect(events).toEqual([{ event: "token", data: { text: "Hola" } }]);
    expect(rest).toBe("event: do");
  });

  it("une un evento que llega en dos partes", () => {
    const first = parseEvents('event: token\ndata: {"te');
    const second = parseEvents(first.rest + 'xt":"a"}\n\n');

    expect(first.events).toEqual([]);
    expect(second.events).toEqual([{ event: "token", data: { text: "a" } }]);
  });
});
