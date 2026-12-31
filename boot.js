// The one piece of JavaScript left: a browser cannot start Python by itself.
// This loads MicroPython (a small Python that runs in web pages), hands it the
// .py files named in the <script> tag, and imports the main one.
import { loadMicroPython } from './vendor/micropython/micropython.mjs';

const tag = document.querySelector('script[data-main]');
const here = new URL('.', tag.src);

// Python's try/except cannot catch an error thrown by a plain JavaScript call,
// so the catching happens here: attempt(object, "method", ...) gives back
// [true, result] or [false, message].
globalThis.attempt = (target, method, ...args) => {
  try { return [true, target[method](...args)]; } catch (e) { return [false, String(e?.message || e)]; }
};

// Whole numbers above about 2 billion are cut short on their way into Python, so
// the clock is handed over in seconds rather than milliseconds.
globalThis.seconds = () => Date.now() / 1000;

try {
  const python = await loadMicroPython({
    heapsize: Number(tag.dataset.heap || 8) * 1024 * 1024,
    stdout: (line) => console.log(line),
    stderr: (line) => console.error(line),
  });
  for (const name of tag.dataset.py.split(' ')) {
    const res = await fetch(new URL(name, here));
    if (!res.ok) throw new Error(`${name}: ${res.status}`);
    python.FS.writeFile(name, await res.text());
  }
  await python.runPythonAsync(`import ${tag.dataset.main}`);
} catch (e) {
  console.error(e);
  const note = document.createElement('p');
  note.setAttribute('role', 'alert');
  note.textContent = 'This page could not start. Check your connection and reload.';
  document.body.prepend(note);
}
