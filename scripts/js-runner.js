"use strict";
// This page must be embedded with sandbox="allow-scripts", without allow-same-origin.
window.addEventListener("message", function start(event) {
  if (event.source !== parent || event.data?.type !== "nova-js-run" || typeof event.data.code !== "string") return;
  window.removeEventListener("message", start);
  const send = (level, text) => parent.postMessage({type: "nova-js-output", level, text}, "*");
  const prefix = `
    const emit = self.postMessage.bind(self);
    const format = value => { try { return typeof value === "object" && value !== null ? JSON.stringify(value) : String(value); } catch { return "[unprintable]"; } };
    for (const level of ["log", "info", "warn", "error", "table"]) {
      console[level] = (...args) => emit({level, text: args.map(format).join(" ")});
    }
    (async () => {
      try {
        const result = await (async () => {
  `;
  const suffix = `
        })();
        if (result !== undefined) emit({level: "return", text: format(result)});
      } catch (error) { emit({level: "error", text: String(error)}); }
      finally { emit({level: "done", text: ""}); }
    })();
  `;
  let worker, url, timer;
  const finish = () => {
    clearTimeout(timer);
    if (worker) worker.terminate();
    if (url) URL.revokeObjectURL(url);
    send("done", "");
  };
  try {
    url = URL.createObjectURL(new Blob([prefix, event.data.code, "\n", suffix], {type: "text/javascript"}));
    worker = new Worker(url);
    worker.onmessage = ({data}) => {
      if (!data || typeof data.text !== "string") return;
      if (data.level === "done") return finish();
      if (["log", "info", "warn", "error", "table", "return"].includes(data.level)) send(data.level, data.text.slice(0, 16000));
    };
    worker.onerror = () => { send("error", "Error de sintaxis o ejecución JavaScript."); finish(); };
    timer = setTimeout(() => { send("error", "Tiempo límite de JavaScript agotado."); finish(); }, 5000);
  } catch (error) { send("error", String(error)); finish(); }
}, false);
