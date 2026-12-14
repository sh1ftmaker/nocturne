// Title screen: loading bar, 21+ acknowledgement and the Enter button.
export function createTitle(root) {
  const bar = root.querySelector('.bar i');
  const label = root.querySelector('.load-label');
  const age = root.querySelector('#age');
  const go = root.querySelector('#enter');
  const reset = root.querySelector('#reset');
  let loaded = false;
  const sync = () => { go.disabled = !(loaded && age.checked); };
  age.addEventListener('change', sync);

  // key art backdrop, if the art has been delivered
  const art = new Image();
  art.onload = () => {
    root.style.setProperty('--key-art', `url("${art.src}")`);
    root.classList.add('has-art');
  };
  art.src = new URL('../../../../assets/art/key_art.jpg', import.meta.url).href;

  return {
    progress(f, text) {
      bar.style.width = `${Math.round(Math.min(1, f) * 100)}%`;
      if (text) label.textContent = `${text}…`;
    },
    onGesture(fn) { age.addEventListener('change', fn, { once: true }); },
    ready(onEnter, onReset) {
      loaded = true;
      bar.style.width = '100%';
      label.textContent = 'Ready.';
      root.classList.add('ready');
      sync();
      go.addEventListener('click', () => { if (!go.disabled) onEnter(); });
      reset.addEventListener('click', onReset);
    },
    fail(text) { label.textContent = text; },
    hide() {
      root.classList.add('gone');
      setTimeout(() => { root.style.display = 'none'; }, 900);
    },
  };
}
