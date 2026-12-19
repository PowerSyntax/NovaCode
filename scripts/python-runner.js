"use strict";
const send = self.postMessage.bind(self);
self.onmessage = async ({data}) => {
  self.onmessage = null;
  try {
    const base = new URL("./vendor/pyodide/", self.location.href).href;
    importScripts(base + "pyodide.js");
    const python = await loadPyodide({indexURL: base});
    python.setStdout({batched: text => send({level:"log", text})});
    python.setStderr({batched: text => send({level:"error", text})});
    const result = await python.runPythonAsync(data.code);
    if (result && typeof result.destroy === "function") result.destroy();
  } catch (error) {
    send({level:"error", text:String(error)});
  } finally {
    send({level:"done", text:""});
  }
};
