import { D } from './lib/base.js';
import './app.css';
import { mount } from 'svelte';
import App from './App.svelte';

// the game's own condensed font, served next to the app (ui/ comes from the client, see build_tooltip.py)
for (const [file, weight] of [['CubeOffcCond.ttf', '600'], ['CubeOffcCondLight.ttf', '400']]) {
  const f = new FontFace('WS Header', `url(${new URL(D + 'ui/fonts/' + file, document.baseURI).href})`, { weight });
  document.fonts.add(f);
  f.load().catch(() => {});
}

mount(App, { target: document.getElementById('app') });
