import { describe, expect, it } from "vitest";

import { InterruptedStream, parseEvents, readEvents } from "./sse";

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

describe("readEvents", () => {
  const read = (body: string) => readEvents(new Response(body), () => {});

  it("falla si la respuesta se corta a la mitad", async () => {
    await expect(read('event: token\ndata: {"text":"Ho"}\n\n')).rejects.toThrow(InterruptedStream);
  });

  it("termina bien cuando llega el evento final", async () => {
    await expect(read("event: done\ndata: {}\n\n")).resolves.toBeUndefined();
  });
});
